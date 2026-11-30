# Quote CSV columns

One row per price break. Rows with the same `supplier` belong to one quote; MOQ, pack, freight, rates, lead time and validity are read from that supplier's first row, and `unit_price` from the break the order quantity reaches.

| Column | Meaning | Default |
|---|---|---|
| `supplier` | supplier name | row number |
| `unit_price` | price per unit in the quote currency, for this break | required |
| `fx` | 1 unit of quote currency in your currency | 1 |
| `min_qty` | order quantity from which this `unit_price` applies | 0 |
| `moq` | minimum order quantity | 1 |
| `pack` | units per carton or pack; the order is rounded up to whole packs | 1 |
| `freight` | freight for the whole order, quote currency | 0 |
| `freight_per_unit` | freight per unit, quote currency (added to `freight`) | 0 |
| `duty` | duty rate on CIF, as the user gave it (for example `0.05` or a percentage) | 0 |
| `import_vat` | import VAT rate on CIF + duty, as the user gave it | 0 |
| `vat_recoverable` | `yes` if import VAT is reclaimed | no |
| `other` | other cost per unit, your currency | 0 |
| `lead_days` | days from order to arrival | empty |
| `valid_until` | quote expiry, YYYY-MM-DD | empty |
| `notes` | free text, ignored | |

## Formulas (per unit, your currency)

```
order_qty            = max(need, moq) rounded up to a multiple of pack
                       (raised to the lowest price break's min_qty if no break is reached)
freight              = freight x fx / order_qty + freight_per_unit x fx
cif                  = unit_price x fx + freight
duty                 = cif x duty
import_vat           = (cif + duty) x import_vat
landed_unit          = cif + duty + import_vat (left out when recoverable) + other
outlay               = landed_unit x order_qty
cost_per_needed_unit = outlay / need
extra_cash           = (order_qty - need) x landed_unit
```

Ranking: quotes that arrive on time and are still valid first, then by `cost_per_needed_unit`, then by `lead_days`.
