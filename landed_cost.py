#!/usr/bin/env python3
"""landed-cost - what an online order really costs once every charge lands.

Give it a listed price and the charges that appear at checkout: shipping,
a platform fee, a percentage fee, cash on delivery, GST. It returns the
true delivered cost, the cost per unit, and how much of it was not the
price you were shown. Compare a whole set of offers from a CSV. No
dependencies, no network, no state, no clock reads.
"""

from __future__ import annotations

import argparse
import csv
import io
import os
import re
import sys

HIDDEN_WARN_PCT = 20.0  # share of the listed price that is not the price


class UserError(Exception):
    """Something the person running the tool can fix."""


NUMBER_RE = re.compile(r"^\d+(\.\d{1,4})?$")


def parse_money(text, what):
    if text is None or not NUMBER_RE.match(str(text).strip()):
        raise UserError("error: %s needs an amount like 499 or 499.50, got %r" % (what, text))
    whole, _, frac = str(text).strip().partition(".")
    return int(whole) * 100 + int((frac + "00")[:2])


def parse_pct(text, what):
    if text is None or not NUMBER_RE.match(str(text).strip()):
        raise UserError("error: %s needs a percentage like 2.5, got %r" % (what, text))
    whole, _, frac = str(text).strip().partition(".")
    return int(whole) * 100 + int((frac + "00")[:2])


def parse_qty(text, what):
    value = str(text).strip()
    if not re.match(r"^\d+$", value) or int(value) <= 0:
        raise UserError("error: %s needs a whole number of units, got %r" % (what, text))
    return int(value)


def money(paise):
    return "Rs %d.%02d" % (paise // 100, paise % 100)


def plural(count, word, many=None):
    return "%d %s" % (count, word if count == 1 else (many or word + "s"))


def pct_text(hundredths):
    return "%d.%02d%%" % (hundredths // 100, hundredths % 100)


def total_paise(offer):
    """Every charge on one offer, in paise."""
    goods = offer["price"] * offer["qty"]
    shipping = offer["shipping"]
    platform = offer["platform_fee"] + goods * offer["platform_pct"] // 10000
    cod = offer["cod"]
    taxable = goods + shipping + platform + cod
    gst = taxable * offer["gst_pct"] // 10000
    return {
        "goods": goods,
        "shipping": shipping,
        "platform": platform,
        "cod": cod,
        "gst": gst,
        "total": taxable + gst,
    }


def hidden_share(offer):
    parts = total_paise(offer)
    goods = parts["goods"]
    if goods == 0:
        return 0
    return (parts["total"] - goods) * 10000 // goods


def per_unit(offer):
    parts = total_paise(offer)
    return (parts["total"] + offer["qty"] // 2) // offer["qty"]


def flags_for(offer):
    flags = []
    if hidden_share(offer) > int(HIDDEN_WARN_PCT * 100):
        flags.append("CHARGES OVER %s" % pct_text(int(HIDDEN_WARN_PCT * 100)))
    return flags


def offer_line(offer, indent="  "):
    parts = total_paise(offer)
    lines = [
        "%s%s: %s listed x %s = %s, then %s shipping, %s platform, %s cash on delivery, %s GST"
        % (
            indent,
            offer["label"],
            money(offer["price"]),
            plural(offer["qty"], "unit"),
            money(parts["goods"]),
            money(parts["shipping"]),
            money(parts["platform"]),
            money(parts["cod"]),
            money(parts["gst"]),
        ),
        "%s  total %s, %s per unit, %s not the price (%s)%s"
        % (
            indent,
            money(parts["total"]),
            money(per_unit(offer)),
            money(parts["total"] - parts["goods"]),
            pct_text(hidden_share(offer)),
            ("  " + " ".join(flags_for(offer))) if flags_for(offer) else "",
        ),
    ]
    return lines


def cmd_offer(args):
    label = (args.label or "").strip()
    if not label:
        raise UserError("error: an offer needs a label")
    offer = {
        "label": label,
        "price": parse_money(args.price, "--price"),
        "qty": parse_qty(args.qty, "--qty") if args.qty is not None else 1,
        "shipping": parse_money(args.shipping, "--shipping") if args.shipping is not None else 0,
        "platform_fee": parse_money(args.platform_fee, "--platform-fee") if args.platform_fee is not None else 0,
        "platform_pct": parse_pct(args.platform_pct, "--platform-pct") if args.platform_pct is not None else 0,
        "cod": parse_money(args.cod, "--cod") if args.cod is not None else 0,
        "gst_pct": parse_pct(args.gst, "--gst") if args.gst is not None else 0,
    }
    return offer_line(offer, indent="")


COLUMNS = ("label", "price", "qty", "shipping", "platform_fee", "platform_pct", "cod", "gst")


def read_offers(path):
    if not os.path.exists(path):
        raise UserError("error: no file %r" % path)
    with io.open(path, "r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise UserError("error: %s is empty" % path)
        names = [name.strip().lower() for name in reader.fieldnames]
        for required in ("label", "price"):
            if required not in names:
                raise UserError("error: %s needs a %r column" % (path, required))
        offers = []
        for number, raw in enumerate(reader, start=2):
            record = {}
            for key, value in raw.items():
                if key is None:
                    continue
                record[key.strip().lower()] = (value or "").strip()
            if not any(record.values()):
                continue
            try:
                label = record.get("label", "")
                if not label:
                    raise UserError("label is empty")
                offers.append(
                    {
                        "label": label,
                        "price": parse_money(record.get("price"), "price"),
                        "qty": parse_qty(record.get("qty"), "qty") if record.get("qty") else 1,
                        "shipping": parse_money(record.get("shipping"), "shipping") if record.get("shipping") else 0,
                        "platform_fee": parse_money(record.get("platform_fee"), "platform_fee") if record.get("platform_fee") else 0,
                        "platform_pct": parse_pct(record.get("platform_pct"), "platform_pct") if record.get("platform_pct") else 0,
                        "cod": parse_money(record.get("cod"), "cod") if record.get("cod") else 0,
                        "gst_pct": parse_pct(record.get("gst"), "gst") if record.get("gst") else 0,
                    }
                )
            except UserError as exc:
                raise UserError("%s line %d: %s" % (path, number, str(exc)[len("error: "):]))
    return offers


def cmd_compare(args):
    offers = read_offers(args.file)
    if not offers:
        raise UserError("error: %s has no offers" % args.file)
    ranked = sorted(offers, key=lambda offer: (per_unit(offer), offer["label"]))
    lines = ["compare: %s, cheapest per unit first" % plural(len(ranked), "offer")]
    cheapest = per_unit(ranked[0])
    for offer in ranked:
        lines.extend(offer_line(offer))
    extra = per_unit(ranked[-1]) - cheapest
    lines.append(
        "%s: cheapest %s per unit (%s), dearest %s per unit (%s), %s apart"
        % (
            plural(len(ranked), "offer"),
            money(cheapest),
            ranked[0]["label"],
            money(per_unit(ranked[-1])),
            ranked[-1]["label"],
            money(extra),
        )
    )
    hidden = len([offer for offer in ranked if flags_for(offer)])
    lines.append(
        "%s with charges over %s of the listed price"
        % (plural(hidden, "offer"), pct_text(int(HIDDEN_WARN_PCT * 100)))
    )
    return lines


def build_parser():
    parser = argparse.ArgumentParser(
        prog="landed-cost",
        description="What an online order really costs once every charge lands.",
    )
    sub = parser.add_subparsers(dest="command")

    offer = sub.add_parser("offer", help="one offer, with every charge on it")
    offer.add_argument("label")
    offer.add_argument("--price", required=True, help="listed price per unit, in rupees")
    offer.add_argument("--qty", help="number of units (default 1)")
    offer.add_argument("--shipping")
    offer.add_argument("--platform-fee", dest="platform_fee", help="flat platform or handling fee")
    offer.add_argument("--platform-pct", dest="platform_pct", help="percentage fee on the goods value")
    offer.add_argument("--cod", help="cash on delivery charge")
    offer.add_argument("--gst", help="GST percent on the goods and charges")
    offer.set_defaults(func=cmd_offer)

    compare = sub.add_parser("compare", help="a CSV of offers: label, price, qty, shipping, platform_fee, platform_pct, cod, gst")
    compare.add_argument("file")
    compare.set_defaults(func=cmd_compare)
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "command", None):
        parser.print_help(sys.stderr)
        return 2
    try:
        for line in args.func(args):
            print(line)
    except UserError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except OSError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
