#!/usr/bin/env python3
"""Safety stock, reorder point and order suggestions from a sales CSV. Standard library only."""
import argparse
import csv
import math
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta
from statistics import NormalDist


def parse_date(s):
    s = s.strip()
    for f in ("%Y-%m-%d", "%d.%m.%Y", "%Y/%m/%d", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(s, f).date()
        except ValueError:
            pass
    return datetime.fromisoformat(s).date()


def col(header, names):
    low = {h.strip().lower(): h for h in header}
    for n in names:
        if n in low:
            return low[n]
    raise ValueError(f"need one of these columns: {', '.join(names)}")


def num(v, default=0.0):
    v = (v or "").strip().replace(",", ".")
    return float(v) if v else default


def run(sales_path, items_path=None, days=90, service=95.0, lead=14.0, review=7.0):
    with open(sales_path, newline="", encoding="utf-8-sig") as fh:
        r = csv.DictReader(fh)
        dc, sc, qc = (col(r.fieldnames, n) for n in (("date", "order_date", "day"), ("sku", "product", "item"),
                                                    ("qty", "quantity", "units")))
        sales = [(parse_date(x[dc]), x[sc].strip(), num(x[qc])) for x in r if (x.get(dc) or "").strip()]
    items = {}
    if items_path:
        with open(items_path, newline="", encoding="utf-8-sig") as fh:
            items = {x["sku"].strip(): x for x in csv.DictReader(fh) if (x.get("sku") or "").strip()}
    if not sales:
        raise ValueError("no sales rows")
    end = max(s[0] for s in sales)
    start = end - timedelta(days=days - 1)
    zf = lambda s: NormalDist().inv_cdf(s / 100 if s > 1 else s)
    by = defaultdict(lambda: defaultdict(float))
    first = {}
    for dt, sku, q in sales:
        first[sku] = min(first.get(sku, dt), dt)
        if start <= dt <= end:
            by[sku][dt] += q
    out = []
    for sku in sorted(set(first) | set(items)):
        it = items.get(sku, {})
        begin = max(start, first.get(sku, start))
        n = (end - begin).days + 1
        series = [by[sku].get(begin + timedelta(days=i), 0.0) for i in range(n)]
        dmean = sum(series) / n
        sd = math.sqrt(sum((x - dmean) ** 2 for x in series) / (n - 1)) if n > 1 else 0.0
        L, sL = num(it.get("lead_time_days"), lead), num(it.get("lead_time_std"))
        z, rv = zf(num(it.get("service_level"), service)), num(it.get("review_period"), review)
        ss = z * math.sqrt(L * sd ** 2 + dmean ** 2 * sL ** 2)
        rop = dmean * L + ss
        on_hand, pos = num(it.get("on_hand")), num(it.get("on_hand")) + num(it.get("on_order"))
        order = 0
        if dmean <= 0:
            status = "NO_SALES"
        else:
            status = "STOCKOUT" if on_hand <= 0 else "ORDER" if pos <= rop else "OK"
            if pos <= rop:
                need = max(rop + dmean * rv - pos, num(it.get("moq")))
                pack = num(it.get("pack_size"), 1) or 1
                order = int(math.ceil(need / pack - 1e-9) * pack)
        out.append({"sku": sku, "avg_daily": round(dmean, 2), "safety_stock": math.ceil(ss - 1e-9),
                    "reorder_point": math.ceil(rop - 1e-9), "position": pos,
                    "days_of_cover": round(on_hand / dmean, 1) if dmean > 0 else None, "order": order, "status": status})
    rank = {"STOCKOUT": 0, "ORDER": 1, "OK": 2, "NO_SALES": 3}
    return sorted(out, key=lambda x: (rank[x["status"]], x["sku"]))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("sales")
    p.add_argument("--items")
    p.add_argument("--days", type=int, default=90)
    p.add_argument("--service", type=float, default=95)
    p.add_argument("--lead-time", type=float, default=14)
    p.add_argument("--review", type=float, default=7)
    a = p.parse_args(argv)
    try:
        rows = run(a.sales, a.items, a.days, a.service, a.lead_time, a.review)
    except (OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    cols = list(rows[0]) if rows else []
    cells = [["-" if r[c] is None else f"{r[c]:g}" if isinstance(r[c], float) else str(r[c]) for c in cols] for r in rows]
    w = [max(len(c), *(len(x[i]) for x in cells)) for i, c in enumerate(cols)]
    for line in [cols, ["-" * x for x in w]] + cells:
        print("  ".join(v.ljust(w[i]) if i == 0 else v.rjust(w[i]) for i, v in enumerate(line)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
