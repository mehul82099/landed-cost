# landed-cost

What an online order really costs once every charge lands: the listed price, shipping, platform fees, cash-on-delivery charges and GST, turned into one delivered total and a cost per unit.

One Python file, no dependencies, no network, no state, and no clock reads.

## The problem

Razorpay's Fix My Itch list carries this one in **E-commerce**: "Why do hidden shipping fees inflate affordable product prices?", itch score 76.5. Checked on the live list on **2026-12-25** (`razorpay.com/m/fix-my-itch`, ALL PROBLEMS, E-commerce filter).

The list is curated by Razorpay from what people submitted. The score is theirs, not a demand survey, and this repo does not claim the problem is big or that anyone asked for this tool.

A Rs 499 listing is not a Rs 499 purchase. Add shipping, a percentage platform fee, a COD charge and GST and the same two units cost more than a Rs 545 listing from a brand site that shows the tax up front. This tool does that comparison from the numbers on the checkout page, and it says plainly how much of the total was never the price.

## What it does

| Command | What it does |
| --- | --- |
| `offer LABEL --price R [--qty N] [--shipping R] [--platform-fee R] [--platform-pct P] [--cod R] [--gst P]` | one offer, broken down |
| `compare FILE.csv` | a set of offers, cheapest per unit first |

CSV columns: `label` and `price` are required; `qty`, `shipping`, `platform_fee`, `platform_pct`, `cod` and `gst` are optional. A bad row stops the run and names the line number.

Nothing else: no prices fetched, no site scraping, no accounts, no orders.

## Quick start

```
$ python3 landed_cost.py offer "Marketplace A" --price 499 --qty 2 --shipping 79 --platform-pct 2.5 --gst 18
Marketplace A: Rs 499.00 listed x 2 units = Rs 998.00, then Rs 79.00 shipping, Rs 24.95 platform, Rs 0.00 cash on delivery, Rs 198.35 GST
  total Rs 1300.30, Rs 650.15 per unit, Rs 302.30 not the price (30.29%)  CHARGES OVER 20.00%
$ python3 landed_cost.py offer "Brand site" --price 545 --qty 2 --gst 18
Brand site: Rs 545.00 listed x 2 units = Rs 1090.00, then Rs 0.00 shipping, Rs 0.00 platform, Rs 0.00 cash on delivery, Rs 196.20 GST
  total Rs 1286.20, Rs 643.10 per unit, Rs 196.20 not the price (18.00%)
$ python3 landed_cost.py compare offers.csv
compare: 4 offers, cheapest per unit first
  Brand site: Rs 545.00 listed x 2 units = Rs 1090.00, then Rs 0.00 shipping, Rs 0.00 platform, Rs 0.00 cash on delivery, Rs 196.20 GST
    total Rs 1286.20, Rs 643.10 per unit, Rs 196.20 not the price (18.00%)
  Marketplace A: Rs 499.00 listed x 2 units = Rs 998.00, then Rs 79.00 shipping, Rs 24.95 platform, Rs 0.00 cash on delivery, Rs 198.35 GST
    total Rs 1300.30, Rs 650.15 per unit, Rs 302.30 not the price (30.29%)  CHARGES OVER 20.00%
  Marketplace B: Rs 529.00 listed x 2 units = Rs 1058.00, then Rs 0.00 shipping, Rs 20.00 platform, Rs 30.00 cash on delivery, Rs 199.44 GST
    total Rs 1307.44, Rs 653.72 per unit, Rs 249.44 not the price (23.57%)  CHARGES OVER 20.00%
  Quick commerce: Rs 560.00 listed x 2 units = Rs 1120.00, then Rs 25.00 shipping, Rs 0.00 platform, Rs 0.00 cash on delivery, Rs 206.10 GST
    total Rs 1351.10, Rs 675.55 per unit, Rs 231.10 not the price (20.63%)  CHARGES OVER 20.00%
4 offers: cheapest Rs 643.10 per unit (Brand site), dearest Rs 675.55 per unit (Quick commerce), Rs 32.45 apart
3 offers with charges over 20.00% of the listed price
```

## What the numbers mean

- **Goods** = listed price x units.
- **Platform** = the flat platform or handling fee plus the percentage fee on the goods value.
- **Taxable** = goods + shipping + platform + COD. **GST** is applied to that whole taxable amount, then **total** = taxable + GST.
- **Per unit** = total / units, rounded to the paisa. This is the number to compare, not the listing price.
- **"Not the price"** = total - goods, with its share of the goods value. `CHARGES OVER 20.00%` marks an offer where everything that was not the price is more than a fifth of it. 20% is this tool's line, not a rule from anywhere.

## Limits

- **The GST step is a simplification.** In Indian practice GST treatment differs by item, and shipping and platform fees can be taxed on their own basis. This tool applies one rate to the whole taxable amount, which is what a shopper estimating a total usually does. It is not a tax computation and it says so.
- It uses what you type. The fees are yours to read off the checkout page, and a fee that only appears on the last screen will not appear here.
- No discounts, coupons, bank offers, EMI interest, returns, weight-based shipping slabs or state-level tax differences.
- The percentage platform fee is charged on the goods value only, not on shipping or tax.
- No state: every run is a pure calculation, so nothing to lose and nothing to sync.
- Python 3.9 or newer. No third-party packages.

## Landscape, checked 2026-12-25

None of these were used, tested or compared in detail; they are what a search for this problem turns up, so that nobody mistakes this repo for the only option.

- **Landed-cost and profit calculators for sellers** in India: Seller Success Lab, Ecom Advisors, Jynzi, Limpo's guide, Dollar Math Trade. Most are aimed at a seller working out duty, freight and margin per SKU.
- **Courier and COD charge calculators** such as Natium's, which work out shipping and COD charges.

Those are built for the seller pricing a product. This repo is built for the buyer at the checkout, comparing offers that are already on screen, and it is much smaller: one file, no dependencies, no account.

## Tests

```
python -m unittest -v
```

18 tests, standard library only. They cover the single-offer breakdown, the default quantity, the flat platform fee, the COD charge, the percentage fee, the charges flag, money and percent formatting, bad and zero inputs, and the CSV path: ranking cheapest per unit first, the totals line, the singular wording for one offer, a missing column, a bad row naming its line, blank lines, a missing file and an empty file.

CI runs the same suite on ubuntu-24.04 and windows-latest with Python 3.9 and 3.13.

## License

MIT. Copyright (c) 2026 Mehul Jhabak.
