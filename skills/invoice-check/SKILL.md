---
name: invoice-check
description: Check supplier invoices before paying them - line maths, subtotal, VAT, total, duplicates and price changes against a previous invoice or purchase order. Use when the user asks to check, verify or approve an invoice, find duplicate invoices, or compare an invoice with a purchase order.
license: MIT
compatibility: Needs Python 3.10+ to run scripts/check_invoice.py (standard library only).
metadata:
  version: "0.1.0"
  disclaimer: not tax or accounting advice; no VAT rates included
---

# Invoice check

> **Not tax, customs or accounting advice.** Duty, VAT and other rates differ by country, product code and date. This skill ships with no rates: always take them from official sources (your customs authority's tariff, tax authority) or a licensed broker or accountant, and say so to the user.

## Inputs
- The invoice as a lines CSV (`description, qty, unit_price, amount`) plus header values (subtotal, VAT amount, total), or as JSON from the `pdf-tables-mcp` / `invoice-pdf-extractor` tools.
- Optional: an invoice register CSV (`supplier, invoice_no, date, total`) to find duplicates.
- Optional: the purchase order lines CSV with the same columns to compare quantities and prices.
- The VAT rate only if the user gives it; otherwise check that subtotal + VAT = total and leave the rate itself to the user.

## Steps
1. Run `python scripts/check_invoice.py --lines lines.csv --subtotal 57 --vat 6.84 --total 63.84`
   (add `--json invoice.json` instead of `--lines`, `--register register.csv --supplier X --number Y`, `--po po.csv`, `--vat-rate <RATE>` only when the user supplied the rate).
2. Report every finding with the numbers that disagree. If there are none, say which checks passed.
3. Never mark an invoice as approved yourself; give the user the findings and let them decide.

## What the script checks
- qty x unit price = amount on each line (1 cent tolerance)
- sum of lines = subtotal; subtotal + VAT = total
- VAT amount = subtotal x the rate, only when a rate was supplied
- same supplier + invoice number already in the register, or same supplier + total within 7 days
- against a PO: lines not on the PO, quantity above the PO, unit price above the PO
