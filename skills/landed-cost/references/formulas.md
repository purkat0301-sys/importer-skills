# Formulas

All money in the selling currency. Rates as decimals (12% = 0.12).

| Step | Formula |
|---|---|
| product | purchase_price x fx |
| freight per unit | freight_total x fx / quantity |
| CIF value | product + freight per unit |
| duty | CIF x duty_rate |
| import VAT | (CIF + duty) x import_vat_rate |
| landed cost | CIF + duty + import VAT (leave import VAT out if it is recoverable) |
| unit cost | landed + other_cost + ad_cost + landed x loss_rate |
| net revenue | price / (1 + sales_vat_rate) |
| fees | price x (fee_rate + payment_rate) + fixed_fee |
| profit | net revenue - fees - unit cost |
| margin | profit / price |
| break-even price | (unit cost + fixed_fee) / (1 / (1 + sales_vat) - fee_rate - payment_rate) |
| target price | (unit cost + fixed_fee) / ((1 - target) / (1 + sales_vat) - fee_rate - payment_rate) |

Some countries charge duty on FOB or add insurance to CIF. Adjust the inputs if so and tell the user.

## CSV columns for `scripts/landed_cost.py --csv`

`sku, price, cost, fx, freight, qty, duty, import_vat, vat_recoverable, sales_vat, fee, payment_fee, fixed_fee, other, ad, loss, target`

Only `sku`, `price` and `cost` are required; rates accept `12%` or `0.12`.
