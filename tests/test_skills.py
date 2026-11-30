import importlib.util
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SK = ROOT / "skills"
EX = ROOT / "examples"
SKILLS = ["landed-cost", "reorder-point", "invoice-check", "month-end-checklist", "supplier-quote-compare"]


def load(skill, script):
    spec = importlib.util.spec_from_file_location(script, SK / skill / "scripts" / f"{script}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.mark.parametrize("skill", SKILLS)
def test_skill_frontmatter_and_disclaimer(skill):
    text = (SK / skill / "SKILL.md").read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    assert m, "frontmatter missing"
    fm = m.group(1)
    assert re.search(rf"^name: {skill}$", fm, re.M)
    desc = re.search(r"^description: (.+)$", fm, re.M).group(1)
    assert len(desc) <= 1024 and "Use when" in desc
    assert "Not tax" in text and "official sources" in text
    assert len(text.splitlines()) < 500


@pytest.mark.parametrize("skill", SKILLS)
def test_no_hard_coded_tax_rates(skill):
    for f in (SK / skill).rglob("*"):
        if f.is_file() and f.suffix in (".md", ".py", ".txt", ".csv"):
            t = f.read_text(encoding="utf-8")
            assert not re.search(r"(VAT|duty|GST|sales tax)[\s_-]*(rate)?\s*(of|=|:)?\s*\d+(\.\d+)?\s*%", t, re.I), f


def test_landed_cost_matches_reference_numbers():
    lc = load("landed-cost", "landed_cost")
    r = lc.calc({"sku": "EB-01", "price": "24.99", "cost": "62", "fx": "0.14", "freight": "4200", "qty": "500",
                 "duty": "5%", "import_vat": "12%", "fee": "12%", "payment_fee": "2%", "fixed_fee": "0.30",
                 "other": "0.40", "ad": "1.50", "loss": "2%", "target": "25%"})
    # same numbers as the landed-cost CLI example (github.com/purkat0301-sys/landed-cost)
    assert (r["landed"], r["unit_cost"], r["profit"], r["margin_pct"]) == (11.59, 13.72, 7.47, 29.9)
    assert (r["break_even_price"], r["target_price"], r["status"]) == (16.31, 22.99, "OK")
    q = lc.calc({"price": "25", "cost": "9", "freight": "300", "qty": "200", "duty": "10%", "import_vat": "12%", "fee": "15%"})
    assert (q["landed"], q["profit"], q["break_even_price"], q["target_price"]) == (12.94, 8.31, 15.22, 21.56)
    rec = lc.calc({"price": "25", "cost": "9", "import_vat": "12%", "vat_recoverable": "yes"})
    assert rec["landed"] == 9.0 and rec["import_vat"] == 1.08
    with pytest.raises(ValueError):
        lc.calc({"price": "x", "cost": "1"})
    assert lc.main(["--csv", str(EX / "landed_items.csv")]) == 0


def test_reorder_matches_reorder_point_cli():
    ro = load("reorder-point", "reorder")
    rows = {r["sku"]: r for r in ro.run(EX / "sales.csv", EX / "stock.csv")}
    # same results as `reorder-point plan examples/sales.csv --items examples/items.csv`
    assert rows["MUG-BLK"]["reorder_point"] == 174 and rows["MUG-BLK"]["order"] == 120
    assert rows["CAP-01"]["status"] == "STOCKOUT" and rows["CAP-01"]["order"] == 56
    assert rows["TEE-M"]["safety_stock"] == 51 and rows["SCARF-01"]["status"] == "NO_SALES"
    assert [r["sku"] for r in ro.run(EX / "sales.csv", EX / "stock.csv")][:2] == ["CAP-01", "MUG-BLK"]


def test_invoice_check_findings():
    ic = load("invoice-check", "check_invoice")
    lines = ic.read_lines(EX / "lines.csv")
    res = ic.check(lines, 55, 6.60, 64.60, 0.12, ic.read_lines(EX / "register.csv"), "Quick Print Ltd", "BT-0042",
                   None, ic.read_lines(EX / "po.csv"))
    assert not res["ok"] and len(res["issues"]) == 3
    assert any("61.60" in i for i in res["issues"]) and any("duplicate" in i for i in res["issues"])
    assert any("Stickers" in i and "0.025" in i for i in res["issues"])
    good = ic.check(lines, 55, 6.60, 61.60)
    assert good["ok"] and good["passed"] == ["line maths", "lines = subtotal", "subtotal + VAT = total"]
    bad_line = ic.check([{"description": "X", "qty": "3", "unit_price": "2", "amount": "7"}], 7, 0, 7)
    assert "3 x 2 = 6.00" in bad_line["issues"][0]
    near = ic.check(lines, 55, 6.60, 61.60, register=[{"supplier": "Quick Print Ltd", "invoice_no": "BT-0050",
                                                       "date": "2026-11-12", "total": "61.60"}],
                    supplier="quick print ltd", number="BT-0051", date="2026-11-10")
    assert "possible duplicate" in near["issues"][0]


def test_invoice_check_reads_extractor_json(tmp_path):
    ic = load("invoice-check", "check_invoice")
    j = tmp_path / "inv.json"
    j.write_text('{"seller": "Northwind", "invoice_no": "INV-1", "subtotal": 57.0, "vat": 6.84, "total": 63.84, '
                 '"lines": [{"description": "Paper", "qty": 10.0, "unit_price": 4.5, "amount": 45.0}, '
                 '{"description": "Shipping", "qty": 1.0, "unit_price": 12.0, "amount": 12.0}]}')
    assert ic.main(["--json", str(j)]) == 0


@pytest.mark.skipif(shutil.which("agent-skill-lint") is None, reason="agent-skill-lint not installed")
def test_agent_skill_lint_strict():
    out = subprocess.run(["agent-skill-lint", str(SK), "--strict"], capture_output=True, text=True)
    assert out.returncode == 0, out.stdout + out.stderr


def test_supplier_quote_compare_ranking_and_flags():
    qc = load("supplier-quote-compare", "compare_quotes")
    from datetime import date
    res = qc.compare(qc.read_quotes(EX / "quotes.csv"), 600, need_by=45, today=date(2026, 11, 30))
    by = {r["supplier"]: r for r in res}
    # Alpha: MOQ 1000 in packs of 50 -> 1000 units; 2000-unit break not reached
    a = by["Alpha Factory"]
    assert a["order_qty"] == 1000 and a["unit_price"] == 6.2 and a["extra_units"] == 400
    # hand calculation: cif = 6.20*0.14 + 2800*0.14/1000 = 0.868 + 0.392 = 1.26
    # duty 5% = 0.063; VAT 12% of 1.323 = 0.15876; + other 0.10 -> 1.58176
    assert a["landed_unit"] == 1.58 and a["outlay"] == 1581.76 and a["cost_per_needed_unit"] == 2.64
    assert a["extra_cash"] == 632.70
    b = by["Beta Trading"]
    assert b["order_qty"] == 600 and b["extra_units"] == 0 and b["rank"] == 1
    g = by["Gamma Supply"]
    assert not g["on_time"] and g["expired"] and g["rank"] == 3
    assert any("expired" in f for f in g["flags"]) and any("lead time 60" in f for f in g["flags"])


def test_supplier_quote_compare_price_break_pack_and_errors(tmp_path):
    qc = load("supplier-quote-compare", "compare_quotes")
    rows = qc.read_quotes(EX / "quotes.csv")
    res = {r["supplier"]: r for r in qc.compare(rows, 1990)}
    assert res["Alpha Factory"]["order_qty"] == 2000 and res["Alpha Factory"]["unit_price"] == 5.8  # pack rounding reaches the break
    assert res["Beta Trading"]["order_qty"] == 2000  # 1990 rounded up to packs of 20
    only_break = [{"supplier": "X", "unit_price": "1", "min_qty": "500"}]
    assert qc.compare(only_break, 100)[0]["order_qty"] == 500
    with pytest.raises(ValueError):
        qc.compare([{"supplier": "X", "unit_price": "1", "pack": "0"}], 10)
    with pytest.raises(ValueError):
        qc.compare([{"supplier": "X", "unit_price": "-1"}], 10)
    with pytest.raises(ValueError):
        qc.compare([{"supplier": "X", "unit_price": ""}], 10)
    with pytest.raises(ValueError):
        qc.compare(only_break, 0)
    assert qc.main([str(EX / "quotes.csv"), "--need", "600", "--need-by-days", "45", "--today", "2026-11-30"]) == 0
    assert qc.main([str(EX / "quotes.csv"), "--need", "abc"]) == 2
