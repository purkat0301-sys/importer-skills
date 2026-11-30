---
name: supplier-quote-compare
description: Compare supplier quotes for the same product on landed cost per unit, cash outlay, MOQ and pack-size overbuy, price breaks, lead time and quote expiry, and rank them for the quantity the user needs. Use when the user has two or more supplier or factory quotes and asks which one is cheaper, which to choose, whether a lower price with a higher MOQ is worth it, or which supplier can deliver in time.
license: MIT
compatibility: Needs Python 3.10+ to run scripts/compare_quotes.py (standard library only).
metadata:
  version: "0.1.0"
  disclaimer: decision aid, not procurement, tax or customs advice; no rates included
---

# Supplier quote comparison

> **Not tax, customs or procurement advice.** Duty and VAT rates differ by country, product code and date. This skill ships with no rates: take them from official sources (your customs authority's tariff, tax authority) or a licensed broker, and say so to the user. Quality, reliability and payment terms are not scored; remind the user to weigh them.

## When to use
- "Supplier A quotes 6.20 with MOQ 1000, supplier B 6.90 with MOQ 300. Which is better for 600 units?"
- "Which of these quotes arrives before the 15th?" / "Is the price break at 2000 units worth it?"

## Inputs to collect (ask for anything missing, never guess a rate)
1. The quantity the user actually needs, and optionally how many days until it must arrive.
2. Per quote: supplier, unit price and currency, FX rate to the selling currency (from the user or a cited source), MOQ, pack or carton size, price breaks (one row per minimum quantity), freight for the order or per unit, lead time in days, valid-until date.
3. Duty rate and import VAT rate **as given by the user** or an official tariff the user points to; whether import VAT is recoverable for them.
4. Other per-unit costs (inspection, packaging, sample fees spread per unit).

## Steps
1. Put the quotes in a CSV with the columns in `references/columns.md` (one row per price break; rows with the same `supplier` are breaks of one quote).
2. Run `python scripts/compare_quotes.py quotes.csv --need 600 --need-by-days 45 --today YYYY-MM-DD`.
3. Report the ranking and, for each quote: order quantity, landed cost per unit, total cash outlay, cost per needed unit, extra units and the cash tied up in them, lead time, and every flag (late, expired, overbuy).
4. Explain the winner in one or two sentences (for example "B costs more per unit but you do not have to buy 400 extra units"), state every rate and its source, and repeat the disclaimer in one sentence.

## Rules
- Do not fill in duty, VAT or FX rates from memory. If unknown, say where to look and calculate only with values the user confirms.
- The ranking counts every unit you must order as spent. If the user can sell the extra units soon, say that the per-unit landed cost (`landed_unit`) is the better guide and show both.
- Quotes that arrive late or have expired are ranked last, not removed; mention them.
- Never invent a quote, a supplier rating or a lead time.
- For deeper costing of the winner, use the `landed-cost` skill.
