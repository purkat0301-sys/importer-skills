#!/usr/bin/env python3
"""Landed cost, profit, break-even and target price. Standard library only.

No tax or duty rates are built in: every rate is an input.
"""
import argparse
import csv
import json
import sys
from decimal import Decimal, InvalidOperation

FIELDS = ["sku", "price", "cost", "fx", "freight", "qty", "duty", "import_vat", "vat_recoverable", "sales_vat",
          "fee", "payment_fee", "fixed_fee", "other", "ad", "loss", "target"]
DEFAULTS = {"fx": "1", "freight": "0", "qty": "1", "duty": "0", "import_vat": "0", "vat_recoverable": "no",
            "sales_vat": "0", "fee": "0", "payment_fee": "0", "fixed_fee": "0", "other": "0", "ad": "0", "loss": "0",
            "target": "25%"}


def d(text, name):
    s = str(text).strip().replace(",", ".") if text is not None else ""
    if s == "":
        s = DEFAULTS.get(name, "0")
    pct = s.endswith("%")
    try:
        v = Decimal(s.rstrip("%"))
    except InvalidOperation:
        raise ValueError(f"{name}: not a number: {text!r}") from None
    return v / 100 if pct else v


def calc(row):
    g = lambda k: d(row.get(k), k)
    qty = g("qty")
    if qty <= 0:
        raise ValueError("qty must be > 0")
    recoverable = str(row.get("vat_recoverable") or "no").strip().lower() in ("1", "yes", "true", "y")
    fx = g("fx")
    cif = g("cost") * fx + g("freight") * fx / qty
    duty = cif * g("duty")
    ivat = (cif + duty) * g("import_vat")
    landed = cif + duty + (0 if recoverable else ivat)
    unit = landed + g("other") + g("ad") + landed * g("loss")
    price, k, fr, fixed = g("price"), 1 / (1 + g("sales_vat")), g("fee") + g("payment_fee"), g("fixed_fee")
    profit = price * k - (price * fr + fixed) - unit
    margin = profit / price if price else Decimal(0)
    be = (unit + fixed) / (k - fr) if k - fr > 0 else None
    tden = (1 - g("target")) * k - fr
    tp = (unit + fixed) / tden if tden > 0 else None
    status = "LOSS" if profit < 0 else "LOW" if margin < Decimal("0.10") else "OK"
    r2 = lambda x: None if x is None else float(x.quantize(Decimal("0.01")))
    return {"sku": row.get("sku") or "item", "landed": r2(landed), "duty": r2(duty), "import_vat": r2(ivat),
            "unit_cost": r2(unit), "profit": r2(profit), "margin_pct": float((margin * 100).quantize(Decimal("0.1"))),
            "break_even_price": r2(be), "target_price": r2(tp), "status": status}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--csv", help="CSV with columns: " + ", ".join(FIELDS))
    p.add_argument("--json", action="store_true")
    for f in FIELDS[1:]:
        p.add_argument("--" + f.replace("_", "-"), dest=f)
    a = p.parse_args(argv)
    try:
        if a.csv:
            with open(a.csv, newline="", encoding="utf-8-sig") as fh:
                rows = [calc({k.strip().lower(): v for k, v in r.items() if k}) for r in csv.DictReader(fh)]
        else:
            if a.price is None or a.cost is None:
                p.error("--price and --cost are required without --csv")
            rows = [calc({f: getattr(a, f, None) for f in FIELDS})]
    except (OSError, ValueError, ZeroDivisionError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(rows, indent=1))
        return 0
    cols = ["sku", "landed", "unit_cost", "profit", "margin_pct", "break_even_price", "target_price", "status"]
    cells = [[("-" if r[c] is None else str(r[c])) for c in cols] for r in rows]
    w = [max(len(c), *(len(x[i]) for x in cells)) for i, c in enumerate(cols)]
    for line in [cols, ["-" * x for x in w]] + cells:
        print("  ".join(v.ljust(w[i]) if i == 0 else v.rjust(w[i]) for i, v in enumerate(line)))
    print("\nRates are inputs you supplied; check them against official sources. Not tax advice.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
