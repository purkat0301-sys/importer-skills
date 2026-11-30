#!/usr/bin/env python3
"""Compare supplier quotes for one product on landed cost, MOQ, pack size, price breaks and lead time.

Standard library only. No tax or duty rates are built in: every rate is an input.

For the quantity you need (--need), each quote is priced at the quantity you would actually
have to order (at least the MOQ, rounded up to whole packs), using the best price break that
quantity reaches. The ranking uses the cash you spend per unit you need, so a low unit price
with a large MOQ is not mistaken for a bargain. Quotes that cannot arrive in time
(--need-by-days) or have expired (--today) are flagged and ranked last.
"""
import argparse
import csv
import json
import sys
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_CEILING

FIELDS = ["supplier", "unit_price", "fx", "min_qty", "moq", "pack", "freight", "freight_per_unit", "duty",
          "import_vat", "vat_recoverable", "other", "lead_days", "valid_until", "notes"]
DEFAULTS = {"fx": "1", "min_qty": "0", "moq": "1", "pack": "1", "freight": "0", "freight_per_unit": "0",
            "duty": "0", "import_vat": "0", "other": "0"}
TWO = Decimal("0.01")


def d(text, name):
    s = str(text).strip().replace(",", ".") if text is not None else ""
    if s == "":
        s = DEFAULTS.get(name, "0")
    pct = s.endswith("%")
    try:
        v = Decimal(s.rstrip("%"))
    except InvalidOperation:
        raise ValueError(f"{name}: not a number: {text!r}") from None
    if v < 0:
        raise ValueError(f"{name}: must not be negative: {text!r}")
    return v / 100 if pct else v


def read_quotes(path):
    with open(path, newline="", encoding="utf-8-sig") as fh:
        return [{k.strip().lower(): (v or "").strip() for k, v in r.items() if k}
                for r in csv.DictReader(fh) if any((v or "").strip() for v in r.values())]


def group(rows):
    """Rows of the same supplier are price breaks (one row per min_qty)."""
    out = {}
    for i, r in enumerate(rows, start=2):
        name = r.get("supplier") or f"row {i}"
        out.setdefault(name, []).append(r)
    return out


def order_qty(need, moq, pack):
    q = max(need, moq)
    if pack > 1:
        q = (q / pack).to_integral_value(ROUND_CEILING) * pack
    return q


def evaluate(supplier, tiers, need, need_by=None, today=None):
    base = tiers[0]
    g = lambda k, row=base: d(row.get(k), k)
    moq, pack = g("moq"), g("pack")
    if pack <= 0:
        raise ValueError(f"{supplier}: pack must be > 0")
    qty = order_qty(need, moq, pack)
    # best tier the order quantity reaches; tiers may only change the unit price
    reached = [t for t in tiers if d(t.get("min_qty"), "min_qty") <= qty]
    if not reached:
        lowest = min(d(t.get("min_qty"), "min_qty") for t in tiers)
        qty = order_qty(lowest, moq, pack)
        reached = [t for t in tiers if d(t.get("min_qty"), "min_qty") <= qty]
    tier = max(reached, key=lambda t: d(t.get("min_qty"), "min_qty"))
    fx = g("fx")
    price = d(tier.get("unit_price"), "unit_price")
    if not str(tier.get("unit_price") or "").strip():
        raise ValueError(f"{supplier}: unit_price is empty")
    freight = g("freight") * fx / qty + g("freight_per_unit") * fx
    cif = price * fx + freight
    duty = cif * g("duty")
    ivat = (cif + duty) * g("import_vat")
    recoverable = str(base.get("vat_recoverable") or "no").strip().lower() in ("1", "yes", "true", "y")
    landed = cif + duty + (0 if recoverable else ivat) + g("other")
    outlay = landed * qty
    flags = []
    if qty > need:
        flags.append(f"orders {qty - need:f} extra units (MOQ {moq:f}, pack {pack:f})")
    lead = base.get("lead_days", "")
    late = False
    if need_by is not None and lead != "":
        if d(lead, "lead_days") > need_by:
            late = True
            flags.append(f"lead time {lead} days > need by {need_by:f} days")
    elif need_by is not None:
        flags.append("no lead time quoted")
    expired = False
    vu = base.get("valid_until", "")
    if today and vu:
        try:
            expired = date.fromisoformat(vu) < today
        except ValueError:
            raise ValueError(f"{supplier}: valid_until must be YYYY-MM-DD: {vu!r}") from None
        if expired:
            flags.append(f"quote expired on {vu}")
    return {
        "supplier": supplier,
        "order_qty": int(qty) if qty == qty.to_integral_value() else float(qty),
        "unit_price": float(price),
        "landed_unit": float(landed.quantize(TWO)),
        "outlay": float(outlay.quantize(TWO)),
        "cost_per_needed_unit": float((outlay / need).quantize(TWO)),
        "extra_units": float(qty - need) if qty != qty.to_integral_value() else int(qty - need),
        "extra_cash": float(((qty - need) * landed).quantize(TWO)),
        "lead_days": int(d(lead, "lead_days")) if lead != "" else None,
        "on_time": not late,
        "expired": expired,
        "flags": flags,
        "_key": (late or expired, outlay / need, d(lead, "lead_days") if lead != "" else Decimal(10 ** 6)),
    }


def compare(rows, need, need_by=None, today=None):
    need = Decimal(str(need))
    if need <= 0:
        raise ValueError("need must be > 0")
    nb = Decimal(str(need_by)) if need_by is not None else None
    res = [evaluate(s, t, need, nb, today) for s, t in group(rows).items()]
    res.sort(key=lambda r: r["_key"])
    for rank, r in enumerate(res, 1):
        r.pop("_key")
        r["rank"] = rank
    return res


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("csv", help="quotes CSV with columns: " + ", ".join(FIELDS))
    p.add_argument("--need", required=True, help="units you need")
    p.add_argument("--need-by-days", type=int, help="days until the goods must arrive")
    p.add_argument("--today", help="YYYY-MM-DD; flags quotes whose valid_until is earlier")
    p.add_argument("--json", action="store_true")
    a = p.parse_args(argv)
    try:
        today = date.fromisoformat(a.today) if a.today else None
        res = compare(read_quotes(a.csv), d(a.need, "need"), a.need_by_days, today)
    except (OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(res, indent=1))
        return 0
    cols = ["rank", "supplier", "order_qty", "landed_unit", "outlay", "cost_per_needed_unit", "lead_days"]
    cells = [[("-" if r[c] is None else str(r[c])) for c in cols] for r in res]
    w = [max(len(c), *(len(x[i]) for x in cells)) for i, c in enumerate(cols)]
    for line in [cols, ["-" * x for x in w]] + cells:
        print("  ".join(v.ljust(w[i]) if i < 2 else v.rjust(w[i]) for i, v in enumerate(line)))
    for r in res:
        for f in r["flags"]:
            print(f"! {r['supplier']}: {f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
