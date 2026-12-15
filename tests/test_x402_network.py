"""x402 payment network selection: mainnet by default, Base Sepolia only off the production domain."""
import importlib
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import x402_pay  # noqa: E402


class NetworkSettingsTest(unittest.TestCase):
    def test_default_is_base_mainnet(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("QS_X402_NETWORK", None)
            name, network, asset, token = x402_pay.network_settings()
        self.assertEqual(name, "base")
        self.assertEqual(network, "eip155:8453")
        self.assertEqual(asset, "0x833589fcd6edb6e08f4c7c32d4f71b54bda02913")
        self.assertEqual(token, "USD Coin")

    def test_module_defaults_unchanged(self):
        # The test process does not set QS_X402_NETWORK, so production values must be in effect.
        self.assertEqual(x402_pay.NETWORK, "eip155:8453")
        self.assertEqual(x402_pay.ASSET, "0x833589fcd6edb6e08f4c7c32d4f71b54bda02913")
        self.assertEqual(x402_pay.FACILITATOR, "https://facilitator.payai.network")

    def test_base_sepolia(self):
        name, network, asset, token = x402_pay.network_settings(" Base-Sepolia ")
        self.assertEqual(name, "base-sepolia")
        self.assertEqual(network, "eip155:84532")
        self.assertEqual(asset, "0x036cbd53842c5426634e7929541ec2318f3dcf7e")
        self.assertEqual(token, "USDC")

    def test_unknown_network_rejected(self):
        with self.assertRaises(RuntimeError):
            x402_pay.network_settings("ethereum")

    def test_env_switch_reloads_module(self):
        env = {"QS_X402_NETWORK": "base-sepolia", "QS_X402_FACILITATOR": "https://x402.org/facilitator/"}
        try:
            with mock.patch.dict(os.environ, env):
                mod = importlib.reload(x402_pay)
                self.assertEqual(mod.NETWORK, "eip155:84532")
                self.assertEqual(mod.FACILITATOR, "https://x402.org/facilitator")
                with self.assertRaises(RuntimeError):
                    mod.assert_safe_for("https://ather-quantum.com")
                with self.assertRaises(RuntimeError):
                    mod.assert_safe_for("https://www.ather-quantum.com/")
                mod.assert_safe_for("http://localhost:8000")
                mod.assert_safe_for("")
        finally:
            importlib.reload(x402_pay)
        self.assertEqual(x402_pay.NETWORK, "eip155:8453")

    def test_mainnet_allowed_on_production(self):
        x402_pay.assert_safe_for("https://ather-quantum.com")


if __name__ == "__main__":
    unittest.main()
