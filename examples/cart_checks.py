import unittest

from candidate import (
    calculate_total,
    apply_discount,
    remove_item
)


class CartTests(unittest.TestCase):

    def test_empty_cart(self):
        self.assertEqual(calculate_total([]), 0)

    def test_single_item(self):
        self.assertEqual(calculate_total([25]), 25)

    def test_multiple_items(self):
        self.assertEqual(
            calculate_total([10, 20, 30]),
            60
        )

    def test_zero_price(self):
        self.assertEqual(calculate_total([0]), 0)

    def test_discount(self):
        self.assertEqual(apply_discount(100, 20), 80)

    def test_remove_item(self):
        self.assertEqual(
            remove_item([1, 2, 3], 2),
            [1, 3]
        )


if __name__ == "__main__":
    unittest.main(
        argv=["cart_checks"],
        verbosity=2
    )
