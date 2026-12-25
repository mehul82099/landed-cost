import io
import os
import shutil
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

import landed_cost as lc


class Case(unittest.TestCase):
    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            try:
                code = lc.main(list(args))
            except SystemExit as exc:
                code = exc.code if isinstance(exc.code, int) else 2
        return code, out.getvalue(), err.getvalue()


class TestOffer(Case):
    def test_plain_offer(self):
        code, out, err = self.run_cli("offer", "Brand site", "--price", "545", "--qty", "2", "--gst", "18")
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertEqual(
            out,
            "Brand site: Rs 545.00 listed x 2 units = Rs 1090.00, then Rs 0.00 shipping, Rs 0.00 platform, "
            "Rs 0.00 cash on delivery, Rs 196.20 GST\n"
            "  total Rs 1286.20, Rs 643.10 per unit, Rs 196.20 not the price (18.00%)\n",
        )

    def test_charges_flag(self):
        _, out, _ = self.run_cli("offer", "Marketplace A", "--price", "499", "--qty", "2",
                                 "--shipping", "79", "--platform-pct", "2.5", "--gst", "18")
        self.assertIn("total Rs 1300.30, Rs 650.15 per unit, Rs 302.30 not the price (30.29%)  CHARGES OVER 20.00%", out)

    def test_single_unit_default(self):
        _, out, _ = self.run_cli("offer", "One", "--price", "100")
        self.assertIn("1 unit", out)
        self.assertIn("Rs 100.00 per unit", out)

    def test_platform_flat_fee(self):
        _, out, _ = self.run_cli("offer", "B", "--price", "1000", "--platform-fee", "50")
        self.assertIn("Rs 50.00 platform", out)

    def test_cod_charge(self):
        _, out, _ = self.run_cli("offer", "B", "--price", "1000", "--cod", "30")
        self.assertIn("Rs 30.00 cash on delivery", out)

    def test_blank_label(self):
        code, _, err = self.run_cli("offer", "  ", "--price", "10")
        self.assertEqual(code, 2)
        self.assertIn("needs a label", err)

    def test_bad_price(self):
        code, _, err = self.run_cli("offer", "X", "--price", "4,99")
        self.assertEqual(code, 2)
        self.assertIn("--price needs an amount", err)

    def test_zero_quantity(self):
        code, _, err = self.run_cli("offer", "X", "--price", "10", "--qty", "0")
        self.assertEqual(code, 2)
        self.assertIn("whole number of units", err)

    def test_bad_gst(self):
        code, _, err = self.run_cli("offer", "X", "--price", "10", "--gst", "eighteen")
        self.assertEqual(code, 2)
        self.assertIn("--gst needs a percentage", err)

    def test_money_and_pct_format(self):
        self.assertEqual(lc.money(5), "Rs 0.05")
        self.assertEqual(lc.pct_text(250), "2.50%")


class TestCompare(Case):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.path = os.path.join(self.dir, "offers.csv")

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def write(self, text):
        with io.open(self.path, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)

    def sample(self):
        self.write(
            "label,price,qty,shipping,platform_fee,platform_pct,cod,gst\n"
            "Marketplace A,499,2,79,0,2.5,0,18\n"
            "Marketplace B,529,2,0,20,0,30,18\n"
            "Brand site,545,2,0,0,0,0,18\n"
            "Quick commerce,560,2,25,0,0,0,18\n"
        )

    def test_ranked_cheapest_first(self):
        self.sample()
        code, out, err = self.run_cli("compare", self.path)
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        lines = out.strip().splitlines()
        self.assertEqual(lines[0], "compare: 4 offers, cheapest per unit first")
        self.assertIn("Brand site", lines[1])
        self.assertIn("Quick commerce", lines[7])

    def test_totals_line(self):
        self.sample()
        _, out, _ = self.run_cli("compare", self.path)
        self.assertIn("4 offers: cheapest Rs 643.10 per unit (Brand site), dearest Rs 675.55 per unit (Quick commerce), Rs 32.45 apart", out)
        self.assertIn("3 offers with charges over 20.00% of the listed price", out)

    def test_single_offer_plural(self):
        self.write("label,price\nOnly,100\n")
        _, out, _ = self.run_cli("compare", self.path)
        self.assertIn("compare: 1 offer, cheapest per unit first", out)
        self.assertIn("1 offer: cheapest Rs 100.00 per unit (Only), dearest Rs 100.00 per unit (Only), Rs 0.00 apart", out)

    def test_missing_price_column(self):
        self.write("label,qty\nX,2\n")
        code, _, err = self.run_cli("compare", self.path)
        self.assertEqual(code, 2)
        self.assertIn("needs a 'price' column", err)

    def test_bad_row_names_line(self):
        self.write("label,price\nX,abc\n")
        code, _, err = self.run_cli("compare", self.path)
        self.assertEqual(code, 2)
        self.assertIn("line 2", err)

    def test_blank_lines_skipped(self):
        self.write("label,price\nX,100\n\nY,200\n")
        _, out, _ = self.run_cli("compare", self.path)
        self.assertIn("2 offers", out)

    def test_missing_file(self):
        code, _, err = self.run_cli("compare", os.path.join(self.dir, "nope.csv"))
        self.assertEqual(code, 2)
        self.assertIn("no file", err)

    def test_no_offers(self):
        self.write("label,price\n")
        code, _, err = self.run_cli("compare", self.path)
        self.assertEqual(code, 2)
        self.assertIn("has no offers", err)


if __name__ == "__main__":
    unittest.main()
