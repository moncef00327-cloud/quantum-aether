"""Canonical protocol index: /agents, /protocols, and 301 aliases. Payment and MCP tools stay unchanged."""
import copy
import json
import tempfile
import unittest
from unittest.mock import Mock

import quantum_saas_app
from tests.test_app import RESULT


def _location_points_to(location: str, path: str) -> bool:
    loc = (location or "").split("?", 1)[0].rstrip("/")
    return loc.endswith(path.rstrip("/"))


class ProtocolIndexTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.scanner = Mock(return_value=copy.deepcopy(RESULT))
        self.app = quantum_saas_app.create_app(
            {
                "TESTING": True,
                "DATA_DIR": self.tmp.name,
                "PUBLIC_URL": "https://ather-quantum.com",
                "PAYPAL_CLIENT_ID": "",
                "PAYPAL_CLIENT_SECRET": "",
                "USDC_BASE_ADDR": "0x1111111111111111111111111111111111111111",
                "SCANS_PER_HOUR": 3,
                "GLOBAL_SCANS_PER_HOUR": 10,
            },
            scanner=self.scanner,
        )
        self.client = self.app.test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def _assert_alias(self, src, dest):
        r = self.client.get(src)
        self.assertEqual(r.status_code, 301, src)
        self.assertTrue(_location_points_to(r.headers.get("Location"), dest), (src, r.headers.get("Location"), dest))
        followed = self.client.get(src, follow_redirects=True)
        self.assertEqual(followed.status_code, 200, src)
        return r, followed

    def test_canonical_files_stay_200(self):
        for path in (
            "/.well-known/api-catalog",
            "/.well-known/x402",
            "/.well-known/ucp",
            "/.well-known/agent-card.json",
            "/.well-known/mcp.json",
            "/.well-known/jwks.json",
            "/.well-known/agents.json",
            "/llms.txt",
            "/openapi.yaml",
        ):
            r = self.client.get(path)
            self.assertEqual(r.status_code, 200, path)

        mcp = self.client.get("/.well-known/mcp.json")
        self.assertEqual(mcp.status_code, 200)
        self.assertEqual(mcp.json["websiteUrl"], "https://ather-quantum.com/agents")

        card = self.client.get("/.well-known/agent-card.json")
        self.assertIn("/agents", card.json.get("documentationUrl", ""))

    def test_duplicate_aliases_redirect_to_canonical(self):
        pairs = {
            "/.well-known/ai-catalog.json": "/.well-known/api-catalog",
            "/.well-known/x402.json": "/.well-known/x402",
            "/.well-known/ucp.json": "/.well-known/ucp",
            "/.well-known/agent.json": "/.well-known/agent-card.json",
            "/api/v1/ucp/catalog": "/agents",
            "/protocols": "/agents",
        }
        for src, dest in pairs.items():
            _, followed = self._assert_alias(src, dest)
            if dest != "/agents":
                canonical = self.client.get(dest)
                self.assertEqual(followed.get_data(), canonical.get_data(), src)

    def test_protocols_preserves_query_string(self):
        r = self.client.get("/protocols?lang=en")
        self.assertEqual(r.status_code, 301)
        loc = r.headers["Location"]
        self.assertTrue(_location_points_to(loc, "/agents"), loc)
        self.assertIn("lang=en", loc)

    def test_agents_page_lists_protocols_and_jwks(self):
        r = self.client.get("/agents")
        self.assertEqual(r.status_code, 200)
        html = r.get_data(as_text=True)
        self.assertIn("id=\"protocol-index\"", html)
        for needle in (
            "/.well-known/jwks.json",
            "/.well-known/mcp.json",
            "/.well-known/agent-card.json",
            "/.well-known/x402",
            "/.well-known/api-catalog",
            "/.well-known/ucp",
            "/acp/agents",
            "stable",
            "experimental",
        ):
            self.assertIn(needle, html)
        llms = self.client.get("/llms.txt").get_data(as_text=True)
        self.assertIn("/agents", llms)
        self.assertIn("Protocol index", llms)

    def test_x402_payment_gate_still_returns_402(self):
        r = self.client.get("/api/v1/x402/cbom?domain=example.com")
        self.assertEqual(r.status_code, 402)
        discovery = self.client.get("/.well-known/x402")
        self.assertEqual(discovery.status_code, 200)
        self.assertTrue(discovery.get_json().get("enabled"))

    def test_mcp_json_is_valid_and_oauth_endpoints_stay_absent(self):
        r = self.client.get("/.well-known/mcp.json")
        self.assertEqual(r.status_code, 200)
        json.loads(r.get_data(as_text=True))
        self.assertEqual(self.client.get("/.well-known/oauth-protected-resource").status_code, 404)
        self.assertEqual(self.client.get("/.well-known/openid-configuration").status_code, 404)


if __name__ == "__main__":
    unittest.main()
