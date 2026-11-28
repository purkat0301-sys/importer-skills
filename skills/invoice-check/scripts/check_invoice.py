#!/usr/bin/env python3
"""Check an invoice: line maths, totals, optional VAT rate, duplicates, purchase order. Standard library only."""
import argparse
import csv
import json
import sys
from datetime import datetime

TOL = 0.011


def f(v):
    if v is None or str(v).strip() == "":
        return None
    s = str(v).strip().replace(" ", "")
    if s.endswith("%"):
        return float(s[:-1].replace(",", ".")) / 100
    if "," in s and "." in s:
        s = s.replace(",", "")
    return float(s.replace(",", "."))


def read_lines(path):
    with open(path, newline="", encoding="utf-8-sig") as fh:
        return [{k.strip().lower(): v for k, v in r.items() if k} for r in csv.DictReader(fh)]


def check(lines, subtotal=None, vat=None, total=None, vat_rate=None, register=None, supplier=None, number=None,
          date=None, po=None):
    issues, passed = [], []
    s = 0.0
    for i, ln in enumerate(lines, 1):
        q, p, a = f(ln.get("qty")), f(ln.get("unit_price")), f(ln.get("amount"))
        if a is None and q is not None and p is not None:
            a = q * p
        if q is not None and p is not None and a is not None and abs(q * p - a) > TOL:
            issues.append(f"line {i} ({ln.get('description', '').strip()}): {q:g} x {p:g} = {q * p:.2f}, invoice says {a:.2f}")
        s += a or 0
    if lines and not any(x.startswith("line ") for x in issues):
        passed.append("line maths")
    if subtotal is not None and lines:
        if abs(s - subtotal) > TOL:
            issues.append(f"lines add up to {s:.2f}, subtotal says {subtotal:.2f}")
        else:
            passed.append("lines = subtotal")
    if subtotal is not None and vat is not None and total is not None:
        if abs(subtotal + vat - total) > TOL:
            issues.append(f"subtotal {subtotal:.2f} + VAT {vat:.2f} = {subtotal + vat:.2f}, total says {total:.2f}")
        else:
            passed.append("subtotal + VAT = total")
    if vat_rate is not None and subtotal is not None and vat is not None:
        exp = subtotal * vat_rate
        if abs(exp - vat) > max(TOL, 0.005 * abs(exp)):
            issues.append(f"VAT {vat:.2f} is not {vat_rate:.2%} of {subtotal:.2f} ({exp:.2f}); rate was supplied by the user")
        else:
            passed.append(f"VAT = {vat_rate:.2%} of subtotal")
    if register is not None and supplier:
        sup = supplier.strip().lower()
        dt = datetime.fromisoformat(date).date() if date else None
        dup = False
        for r in register:
            if (r.get("supplier") or "").strip().lower() != sup:
                continue
            if number and (r.get("invoice_no") or "").strip().lower() == number.strip().lower():
                issues.append(f"duplicate: {supplier} {number} is already in the register ({r.get('date')}, {r.get('total')})")
                dup = True
            elif total is not None and f(r.get("total")) is not None and abs(f(r["total"]) - total) <= TOL and dt and r.get("date"):
                gap = abs((datetime.fromisoformat(r["date"].strip()).date() - dt).days)
                if gap <= 7:
                    issues.append(f"possible duplicate: {supplier} {r.get('invoice_no')} has the same total {total:.2f}, {gap} days apart")
                    dup = True
        if not dup:
            passed.append("no duplicate in register")
    if po is not None:
        pol = {(r.get("description") or "").strip().lower(): r for r in po}
        before = len(issues)
        for ln in lines:
            key = (ln.get("description") or "").strip().lower()
            o = pol.get(key)
            if not o:
                issues.append(f"not on PO: {ln.get('description')}")
                continue
            if (f(ln.get("qty")) or 0) > (f(o.get("qty")) or 0) + 1e-9:
                issues.append(f"{ln.get('description')}: qty {f(ln.get('qty')):g} above PO {f(o.get('qty')):g}")
            if (f(ln.get("unit_price")) or 0) > (f(o.get("unit_price")) or 0) + 1e-6:
                issues.append(f"{ln.get('description')}: unit price {f(ln.get('unit_price')):g} above PO {f(o.get('unit_price')):g}")
        if len(issues) == before:
            passed.append("matches PO")
    return {"ok": not issues, "issues": issues, "passed": [p for p in passed if p], "lines_total": round(s, 2)}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--lines", help="CSV: description, qty, unit_price, amount")
    p.add_argument("--json", dest="json_in", help="invoice JSON from invoice-pdf-extractor / pdf-tables-mcp")
    p.add_argument("--subtotal"), p.add_argument("--vat"), p.add_argument("--total")
    p.add_argument("--vat-rate", help="only if the user supplied it, e.g. 12%%")
    p.add_argument("--register", help="CSV: supplier, invoice_no, date, total")
    p.add_argument("--supplier"), p.add_argument("--number"), p.add_argument("--date", help="YYYY-MM-DD")
    p.add_argument("--po", help="purchase order CSV with the same columns as --lines")
    p.add_argument("--out-json", action="store_true", help="print the result as JSON")
    a = p.parse_args(argv)
    try:
        lines, sub, vat, tot = [], f(a.subtotal), f(a.vat), f(a.total)
        sup, num, dt = a.supplier, a.number, a.date
        if a.json_in:
            doc = json.load(open(a.json_in, encoding="utf-8"))
            lines = doc.get("lines") or []
            sub = sub if sub is not None else doc.get("subtotal")
            vat = vat if vat is not None else doc.get("vat")
            tot = tot if tot is not None else doc.get("total")
            sup, num, dt = sup or doc.get("seller"), num or doc.get("invoice_no"), dt or doc.get("invoice_date")
        elif a.lines:
            lines = read_lines(a.lines)
        res = check(lines, sub, vat, tot, f(a.vat_rate), read_lines(a.register) if a.register else None, sup, num, dt,
                    read_lines(a.po) if a.po else None)
    except (OSError, ValueError, KeyError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if a.out_json:
        print(json.dumps(res, indent=1))
    else:
        for x in res["passed"]:
            print(f"ok    {x}")
        for x in res["issues"]:
            print(f"ISSUE {x}")
        print(f"\n{'no issues found' if res['ok'] else str(len(res['issues'])) + ' issue(s)'}; "
              "the user decides whether to pay. Not accounting advice.")
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
