"""Crypto check view: KB, live on-chain verification (mocked), live coin lookup (mocked), routes, ProofLab 301."""
import os
import tempfile
import unittest
from unittest.mock import patch
import crypto_check
from quantum_saas_app import create_app


class CryptoCheckKbTest(unittest.TestCase):
    def test_required_assets_present(self):
        syms = {a["symbol"] for a in crypto_check.kb()["assets"]}
        for s in ("BTC", "ETH", "SOL", "XRP", "ADA", "BNB", "DOGE", "TRX", "DOT", "AVAX", "LTC", "XLM", "ALGO", "QRL", "QANX", "ORDI", "TON", "SUI", "PEPE", "CELL"):
            self.assertIn(s, syms)

    def test_address_detection(self):
        cases = {"0x742d35Cc6634C0532925a3b844Bc454e4438f44e": "evm", "bc1qar0srrr7xfkvy5l643lydnw9re59gtzzwf5mdq": "btc_p2wpkh",
                 "1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa": "btc_p2pkh", "TLa2f6VPqDgRE67v1736s7bJ8Ray5wYjU7": "tron",
                 "rHb9CJAWyB4rj91VRWn96DkukG4bwdtyTh": "xrp", "7EcDhSYGxXyscszYEp35KHN8vvw3svAuLKTzXwCFLtV": "solana"}
        for addr, kind in cases.items():
            self.assertEqual(crypto_check.detect_address(addr), kind, addr)

    def test_results(self):
        self.assertEqual(crypto_check.analyze("BTC", "en", live=False)["level"], "high")
        self.assertEqual(crypto_check.analyze("ORDI", "en", live=False)["asset"]["symbol"], "ORDI")
        self.assertEqual(crypto_check.analyze("QRL", "ar", live=False)["level"], "low")
        self.assertEqual(crypto_check.analyze("dilithium", "en", live=False)["kind"], "scheme")
        self.assertEqual(crypto_check.analyze("not-a-coin", "en", live=False)["kind"], "unknown")
        self.assertFalse(crypto_check.analyze("QAN", "en", live=False)["roadmap"]["verified"])

    def test_live_btc_exposed_and_unspent(self):
        crypto_check._LIVE_CACHE.clear()
        with patch.object(crypto_check, "_http_json", return_value={
            "chain_stats": {"tx_count": 3, "spent_txo_count": 1, "funded_txo_sum": 200000, "spent_txo_sum": 100000},
            "mempool_stats": {"tx_count": 0, "spent_txo_count": 0, "funded_txo_sum": 0, "spent_txo_sum": 0},
        }):
            res = crypto_check.analyze("bc1qar0srrr7xfkvy5l643lydnw9re59gtzzwf5mdq", "en", live=True)
            self.assertTrue(res["live_check"]["pubkey_exposed"])
            self.assertTrue(res["live_check"]["address_reused"])
            self.assertGreaterEqual(res["score"], 85)
            self.assertEqual(res["remediation"]["priority"], "critical")
            self.assertTrue(len(res["remediation"]["steps"]) >= 2)

        crypto_check._LIVE_CACHE.clear()
        with patch.object(crypto_check, "_http_json", return_value={
            "chain_stats": {"tx_count": 1, "spent_txo_count": 0, "funded_txo_sum": 50000, "spent_txo_sum": 0},
            "mempool_stats": {"tx_count": 0, "spent_txo_count": 0, "funded_txo_sum": 0, "spent_txo_sum": 0},
        }):
            res2 = crypto_check.analyze("bc1qar0srrr7xfkvy5l643lydnw9re59gtzzwf5mdq", "en", live=True)
            self.assertFalse(res2["live_check"]["pubkey_exposed"])
            self.assertFalse(res2["live_check"]["address_reused"])

    def test_live_evm_and_coingecko_fallback(self):
        crypto_check._LIVE_CACHE.clear()
        with patch.object(crypto_check, "_http_json", return_value=[
            {"id": 1, "result": "0x"},
            {"id": 2, "result": "0x5"},
            {"id": 3, "result": "0xde0b6b3a7640000"},
        ]):
            res = crypto_check.analyze("0x742d35Cc6634C0532925a3b844Bc454e4438f44e", "en", live=True)
            self.assertTrue(res["live_check"]["pubkey_exposed"])
            self.assertFalse(res["live_check"]["is_contract"])
            self.assertEqual(res["live_check"]["tx_count"], 5)

        crypto_check._LIVE_CACHE.clear()
        with patch.object(crypto_check, "_http_json", side_effect=[
            {"coins": [{"id": "pudgy-penguins", "name": "Pudgy Penguins", "symbol": "PENGU", "market_cap_rank": 90}]},
            {"id": "pudgy-penguins", "name": "Pudgy Penguins", "symbol": "pengu", "market_cap_rank": 90,
             "asset_platform_id": "solana", "platforms": {"solana": "2zMMhcVQEXDtdE6vsFS7S7D5oUodfJHE8vd1gnBouauv"}},
        ]):
            cg = crypto_check.analyze("PENGU", "en", live=True)
            self.assertEqual(cg["kind"], "asset")
            self.assertEqual(cg["asset"]["symbol"], "PENGU")
            self.assertEqual(cg["live_coin_lookup"]["platform"], "Solana (SPL)")


class CryptoCheckRoutesTest(unittest.TestCase):
    def test_share_preview_uses_coin_and_product_cards(self):
        body = self.client.get("/crypto-check?lang=en&q=ALGO").get_data(as_text=True)
        self.assertIn("/og/product/crypto.png?coin=ALGO", body)
        monitoring = self.client.get("/monitoring?lang=ar").get_data(as_text=True)
        self.assertIn("/og/product/monitoring.png", monitoring)
        import og_image
        if og_image.available():
            images = []
            for path in ("/og/product/crypto.png?coin=ALGO", "/og/product/crypto.png?coin=BTC",
                         "/og/product/monitoring.png"):
                with self.client.get(path) as response:
                    self.assertEqual(response.mimetype, "image/png")
                    images.append(response.get_data())
            self.assertEqual(len(set(images)), 3)

    def setUp(self):
        self.client = create_app({"TESTING": True, "DATA_DIR": tempfile.mkdtemp()}).test_client()

    def test_page_and_api(self):
        r = self.client.get("/crypto-check?lang=ar&q=BTC")
        self.assertEqual(r.status_code, 200)
        html = r.get_data(as_text=True)
        self.assertIn('dir="rtl"', html)
        self.assertIn("فحص حيّ للتعرّض الكمومي وجاهزية التشفير", html)
        self.assertEqual(self.client.get("/api/crypto-check?q=SOL").get_json()["result"]["asset"]["symbol"], "SOL")
        self.assertEqual(self.client.get("/api/crypto-check?q=ORDI").get_json()["result"]["asset"]["symbol"], "ORDI")
        self.assertEqual(self.client.get("/api/crypto-check").status_code, 400)
        self.assertEqual(self.client.post("/api/crypto-check/audit", json={}).status_code, 400)

    def test_portfolio_audit_route_and_api(self):
        crypto_check._LIVE_CACHE.clear()
        with patch.object(crypto_check, "_http_json", side_effect=[
            {"chain_stats": {"tx_count": 2, "spent_txo_count": 1, "funded_txo_sum": 150000000, "spent_txo_sum": 50000000},
             "mempool_stats": {"tx_count": 0, "spent_txo_count": 0, "funded_txo_sum": 0, "spent_txo_sum": 0}},
            [{"id": 1, "result": "0x"}, {"id": 2, "result": "0x0"}, {"id": 3, "result": "0xde0b6b3a7640000"}],
        ]):
            r = self.client.post("/api/crypto-check/audit", json={
                "addresses": ["bc1qar0srrr7xfkvy5l643lydnw9re59gtzzwf5mdq", "0x742d35Cc6634C0532925a3b844Bc454e4438f44e"],
                "lang": "en",
            })
            self.assertEqual(r.status_code, 200)
            doc = r.get_json()
            self.assertEqual(doc["count"], 2)
            self.assertEqual(doc["exposed_count"], 1)
            self.assertEqual(doc["shielded_count"], 1)
            self.assertAlmostEqual(doc["totals_by_unit"]["BTC"]["exposed"], 1.0)
            self.assertAlmostEqual(doc["totals_by_unit"]["ETH"]["shielded"], 1.0)

    def test_sidebar_and_prooflab_redirect(self):
        html = self.client.get("/crypto-check?lang=en").get_data(as_text=True)
        self.assertIn("Crypto check", html)
        self.assertNotIn("ProofLab", html)
        r = self.client.get("/prooflab?lang=ar")
        self.assertEqual(r.status_code, 301)
        self.assertIn("/crypto-check?lang=ar", r.headers["Location"])


if __name__ == "__main__":
    unittest.main()
