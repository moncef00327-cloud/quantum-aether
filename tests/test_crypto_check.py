"""Crypto check view (crypto-check branch, private copy): deterministic KB, address detection, routes, ProofLab 301."""
import os, tempfile, unittest
import crypto_check
from quantum_saas_app import create_app


class CryptoCheckKbTest(unittest.TestCase):
    def test_required_assets_present(self):
        syms = {a["symbol"] for a in crypto_check.kb()["assets"]}
        for s in ("BTC", "ETH", "SOL", "XRP", "ADA", "BNB", "DOGE", "TRX", "DOT", "AVAX", "LTC", "XLM", "ALGO", "QRL", "QANX"):
            self.assertIn(s, syms)

    def test_address_detection(self):
        cases = {"0x742d35Cc6634C0532925a3b844Bc454e4438f44e": "evm", "bc1qar0srrr7xfkvy5l643lydnw9re59gtzzwf5mdq": "btc_p2wpkh",
                 "1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa": "btc_p2pkh", "TLa2f6VPqDgRE67v1736s7bJ8Ray5wYjU7": "tron",
                 "rHb9CJAWyB4rj91VRWn96DkukG4bwdtyTh": "xrp", "7EcDhSYGxXyscszYEp35KHN8vvw3svAuLKTzXwCFLtV": "solana"}
        for addr, kind in cases.items():
            self.assertEqual(crypto_check.detect_address(addr), kind, addr)

    def test_results(self):
        self.assertEqual(crypto_check.analyze("BTC", "en")["level"], "high")
        self.assertEqual(crypto_check.analyze("QRL", "ar")["level"], "low")
        self.assertEqual(crypto_check.analyze("dilithium", "en")["kind"], "scheme")
        self.assertEqual(crypto_check.analyze("not-a-coin", "en")["kind"], "unknown")
        self.assertFalse(crypto_check.analyze("QAN", "en")["roadmap"]["verified"])


class CryptoCheckRoutesTest(unittest.TestCase):
    def setUp(self):
        self.client = create_app({"TESTING": True, "DATA_DIR": tempfile.mkdtemp()}).test_client()

    def test_page_and_api(self):
        r = self.client.get("/crypto-check?lang=ar&q=BTC")
        self.assertEqual(r.status_code, 200)
        html = r.get_data(as_text=True)
        self.assertIn('dir="rtl"', html)
        self.assertIn("تقييم تعليمي، وليس تدقيقاً أمنياً", html)
        self.assertEqual(self.client.get("/api/crypto-check?q=SOL").get_json()["result"]["asset"]["symbol"], "SOL")
        self.assertEqual(self.client.get("/api/crypto-check").status_code, 400)

    def test_sidebar_and_prooflab_redirect(self):
        html = self.client.get("/crypto-check?lang=en").get_data(as_text=True)
        self.assertIn("Crypto check", html)
        self.assertNotIn("ProofLab", html)
        r = self.client.get("/prooflab?lang=ar")
        self.assertEqual(r.status_code, 301)
        self.assertIn("/crypto-check?lang=ar", r.headers["Location"])


if __name__ == "__main__":
    unittest.main()
