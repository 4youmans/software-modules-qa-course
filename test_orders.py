import unittest

from orders import CATALOG, quote


class QuoteTests(unittest.TestCase):
    def test_catalog_prices(self):
        for item, price in [("notebook", 120), ("pen", 250), ("folder", 390)]:
            with self.subTest(item=item):
                result = quote(item, 1)
                self.assertEqual(result.unit_price, price)
                self.assertEqual(result.total, price)

    def test_discount_boundary(self):
        for quantity, discount, total in [(4, 0, 480), (5, 60, 540), (20, 240, 2160)]:
            with self.subTest(quantity=quantity):
                result = quote("notebook", quantity)
                self.assertEqual((result.discount, result.total), (discount, total))

    def test_invalid_quantity(self):
        for quantity in [0, -1, 21, 1.5, "2", None, True]:
            with self.subTest(quantity=quantity):
                with self.assertRaises(ValueError):
                    quote("notebook", quantity)

    def test_unknown_item(self):
        with self.assertRaises(ValueError):
            quote("unknown", 1)

    def test_all_catalog_totals(self):
        for item, (_, price) in CATALOG.items():
            for quantity in range(1, 21):
                with self.subTest(item=item, quantity=quantity):
                    subtotal = price * quantity
                    expected = subtotal - (subtotal // 10 if quantity >= 5 else 0)
                    self.assertEqual(quote(item, quantity).total, expected)


if __name__ == "__main__":
    unittest.main()
