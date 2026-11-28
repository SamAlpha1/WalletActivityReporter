import unittest

from wallet_report import format_native_balance


class BalanceFormattingTests(unittest.TestCase):

    def test_parse_quantity_rejects_malformed_values(self):
        for value in ("1", "0x", "0x00", "-0x1", None, 1):
            with self.subTest(value=value), self.assertRaises(ValueError):
                import wallet_report
                wallet_report.parse_quantity(value, "quantity")

    def test_bytecode_length_validates_hex(self):
        import wallet_report
        self.assertEqual(wallet_report.bytecode_length("0x60016000"), 4)
        self.assertEqual(wallet_report.bytecode_length("0x"), 0)
        for value in ("6001", "0x0", "0xzz"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                wallet_report.bytecode_length(value)

    def test_rpc_rejects_invalid_envelope(self):
        import json
        from unittest.mock import MagicMock, patch
        import wallet_report
        response = MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps(
            {"jsonrpc": "1.0", "id": 1, "result": "0x1"}
        ).encode()
        with patch.object(wallet_report.request, "urlopen", return_value=response):
            with self.assertRaisesRegex(RuntimeError, "envelope"):
                wallet_report.rpc_call("https://rpc.invalid", "eth_chainId", [], 2)

    def test_rpc_rejects_oversized_response(self):
        from unittest.mock import MagicMock, patch
        import wallet_report
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b"x" * (wallet_report.MAX_RESPONSE_BYTES + 1)
        with patch.object(wallet_report.request, "urlopen", return_value=response):
            with self.assertRaisesRegex(RuntimeError, "1 MiB safety limit"):
                wallet_report.rpc_call("https://rpc.invalid", "eth_chainId", [], 2)

    def test_rpc_reports_invalid_json_or_encoding(self):
        from unittest.mock import MagicMock, patch
        import wallet_report
        for raw in (b"not-json", b"\\xff"):
            response = MagicMock()
            response.__enter__.return_value.read.return_value = raw
            with patch.object(wallet_report.request, "urlopen", return_value=response):
                with self.subTest(raw=raw), self.assertRaisesRegex(RuntimeError, "invalid JSON"):
                    wallet_report.rpc_call("https://rpc.invalid", "eth_chainId", [], 2)

    def test_rpc_rejects_unsafe_url_and_timeout(self):
        import wallet_report
        for url in (
            "file:///tmp/rpc",
            "https://user:secret@rpc.invalid",
            "https://rpc.invalid:0",
            "https://rpc.invalid:65536",
            "https://rpc.invalid:not-a-port",
            "https://rpc.invalid/path#fragment",
            "https://bad host.invalid",
            "https://rpc.invalid/path with space",
            "https://rpc.invalid/?token=bad value",
        ):
            with self.subTest(url=url), self.assertRaisesRegex(ValueError, "RPC URL"):
                wallet_report.rpc_call(url, "eth_chainId", [], 2)
        for timeout in (0, -1, float("nan"), float("inf"), True):
            with self.subTest(timeout=timeout), self.assertRaisesRegex(ValueError, "timeout"):
                wallet_report.rpc_call("https://rpc.invalid", "eth_chainId", [], timeout)


    def test_rpc_error_omits_untrusted_data_and_bounds_message(self):
        import json
        from unittest.mock import MagicMock, patch
        import wallet_report

        secret_payload = "PRIVATE_RPC_DIAGNOSTIC_" + ("x" * 2000)
        response = MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps({
            "jsonrpc": "2.0",
            "id": 1,
            "error": {"code": -32000, "message": "  " + ("failure " * 100), "data": secret_payload},
        }).encode()
        with patch.object(wallet_report.request, "urlopen", return_value=response):
            with self.assertRaises(RuntimeError) as caught:
                wallet_report.rpc_call("https://rpc.invalid", "eth_chainId", [], 2)

        message = str(caught.exception)
        self.assertIn("JSON-RPC error -32000:", message)
        self.assertNotIn(secret_payload, message)
        self.assertLessEqual(len(message.split(": ", 1)[1]), 512)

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
