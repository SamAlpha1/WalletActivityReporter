import unittest

from wallet_report import format_native_balance


class BalanceFormattingTests(unittest.TestCase):
    def test_exact_whole_token_balance(self):
        self.assertEqual(format_native_balance(10**18), "1")

    def test_preserves_smallest_units(self):
        self.assertEqual(format_native_balance(1), "0.000000000000000001")

    def test_preserves_large_integer_precision(self):
        value = 123456789012345678901234567890
        self.assertEqual(
            format_native_balance(value),
            "123456789012.34567890123456789",
        )


if __name__ == "__main__":
    unittest.main()
