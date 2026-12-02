"""Unit tests for the compliant LinkedIn DACH MSP Radar (tools/linkedin_radar.py)."""
from pathlib import Path
import tempfile
import unittest

from tools import linkedin_radar as lr


def _scan(
    *,
    domain="example.at",
    grade="B",
    version="TLSv1.3",
    group="x25519",
    pq=False,
    pq_not_pref=False,
    pq_sup="X25519MLKEM768",
    verified=True,
    chain_valid=True,
    hostname_match=True,
    days_left=60,
):
    return {
        "domain": domain,
        "grade": grade,
        "key_exchange": {
            "version": version,
            "group": group,
            "pq": pq,
            "hrr": False,
            "pq_supported_not_preferred": pq_not_pref,
            "pq_supported_group": pq_sup if pq_not_pref else None,
        },
        "certificate": {
            "verified": verified,
            "chain_valid": chain_valid,
            "hostname_match": hostname_match,
            "days_left": days_left,
            "negotiated_version": version,
        },
    }


class LinkedInRadarTests(unittest.TestCase):
    def test_search_links_target_past_month_posts(self):
        links = lr.build_search_links()
        self.assertGreaterEqual(len(links), 6)
        urls = [x["url"] for x in links]
        self.assertTrue(all("linkedin.com/search/results/content/?" in u for u in urls))
        self.assertTrue(all("past-month" in u and "date_posted" in u for u in urls))

    def test_parse_target_lines_supports_domains_urls_and_pipe_metadata(self):
        lines = [
            "# comment",
            "",
            "https://www.alpen-it.at/impressum",
            "alpen-it.at",  # duplicate ignored
            "muster-it.de | https://www.linkedin.com/posts/muster_nis2-activity-123 | Max (München)",
            "not a valid host",
        ]
        parsed = lr.parse_target_lines(lines)
        self.assertEqual([t["domain"] for t in parsed], ["alpen-it.at", "muster-it.de"])
        self.assertEqual(parsed[1]["post_url"], "https://www.linkedin.com/posts/muster_nis2-activity-123")
        self.assertIn("München", parsed[1]["note"])

    def test_classify_all_five_buckets_and_enforce_dm_only_for_failures(self):
        # 1) Hybrid wrong order (priority 1, exact Boardy wording, public comment)
        c1 = lr.classify_and_draft("pref.at", _scan(domain="pref.at", pq=False, pq_not_pref=True, group="X25519"))
        self.assertEqual((c1["bucket"], c1["priority"], c1["channel"]), ("HYBRID_WRONG_ORDER", 1, "PUBLIC_COMMENT"))
        self.assertIn("X25519MLKEM768 wird unterstützt, aber X25519 steht in der Präferenzliste davor", c1["draft_de"])
        self.assertIn("290 €", c1["follow_up_de"])
        self.assertIn("49 Hostnamen", c1["follow_up_de"])
        self.assertIn("5 Werktagen", c1["follow_up_de"])

        # 2) Cert / handshake fail -> DM_ONLY (NEVER public comment)
        c2 = lr.classify_and_draft("broken.at", _scan(domain="broken.at", grade="F", verified=False, days_left=-5))
        self.assertEqual((c2["bucket"], c2["priority"], c2["channel"]), ("CERT_OR_HANDSHAKE_FAIL", 2, "DM_ONLY"))
        self.assertIn("bewusst nicht öffentlich", c2["draft_de"])
        self.assertIn("Zertifikat abgelaufen", c2["draft_de"])

        c2_err = lr.classify_and_draft("down.at", scan=None, error="TLS handshake timed out")
        self.assertEqual((c2_err["bucket"], c2_err["channel"]), ("CERT_OR_HANDSHAKE_FAIL", "DM_ONLY"))

        # 3) Classical TLS 1.2 -> public comment
        c3 = lr.classify_and_draft("old.de", _scan(domain="old.de", grade="B", version="TLSv1.2", group="secp256r1"))
        self.assertEqual((c3["bucket"], c3["priority"], c3["channel"]), ("CLASSICAL_TLS12", 3, "PUBLIC_COMMENT"))
        self.assertIn("TLS 1.2", c3["draft_de"])
        self.assertIn("secp256r1", c3["draft_de"])

        # 4) Classical TLS 1.3 -> public comment
        c4 = lr.classify_and_draft("cls.ch", _scan(domain="cls.ch", grade="B", version="TLSv1.3", group="X25519"))
        self.assertEqual((c4["bucket"], c4["priority"], c4["channel"]), ("CLASSICAL_TLS13", 4, "PUBLIC_COMMENT"))
        self.assertIn("TLS 1.3 mit klassischem Schlüsselaustausch (X25519)", c4["draft_de"])

        # 5) Already PQ -> SKIP
        c5 = lr.classify_and_draft("pq.at", _scan(domain="pq.at", grade="A", version="TLSv1.3", group="X25519MLKEM768", pq=True))
        self.assertEqual((c5["bucket"], c5["priority"], c5["channel"]), ("PQ_OK", 5, "SKIP"))

    def test_ddg_parser_and_clean_stop_on_bot_challenge(self):
        sample_html = (
            '<div class="result results_links">'
            '<a class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fwww.linkedin.com%2Fposts%2Fanna_nisg2026-activity-999">'
            'Anna Muster | NISG 2026 für KMU in Wien</a>'
            '<a class="result__snippet">Mehr auf alpen-it.at und linkedin.com/posts/x</a>'
            '</div>'
        )
        parsed = lr.parse_ddg_linkedin_results(sample_html)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["post_url"], "https://www.linkedin.com/posts/anna_nisg2026-activity-999")
        self.assertEqual(parsed[0]["domains"], ["alpen-it.at"])

        # Must stop cleanly on anti-bot / 202 challenge without retrying or bypassing
        calls = []

        def fake_challenge(url):
            calls.append(url)
            return 202, "<html>anomaly-modal: Unfortunately, bots use DuckDuckGo too.</html>"

        disc = lr.discover_public_linkedin_posts(queries=["q1", "q2", "q3"], fetcher=fake_challenge)
        self.assertEqual(len(calls), 1)
        self.assertEqual(disc["posts"], [])
        self.assertIn("without bypass", disc["blocked_reason"])

    def test_scan_targets_sorts_by_priority_and_renders_markdown_and_mark_sent(self):
        fixtures = {
            "pq.at": _scan(domain="pq.at", grade="A", group="X25519MLKEM768", pq=True),
            "cls.de": _scan(domain="cls.de", grade="B", version="TLSv1.3", group="X25519"),
            "pref.at": _scan(domain="pref.at", grade="B", pq_not_pref=True, group="X25519"),
            "bad.at": _scan(domain="bad.at", grade="F", verified=False, chain_valid=False),
        }
        targets = [
            {"domain": d, "post_url": f"https://www.linkedin.com/posts/{d}", "note": "Wien", "source": "manual"}
            for d in ("pq.at", "cls.de", "pref.at", "bad.at")
        ]
        results = lr.scan_targets(targets, scanner=lambda d: fixtures[d], workers=2)
        self.assertEqual([r["domain"] for r in results], ["pref.at", "bad.at", "cls.de", "pq.at"])

        md = lr.render_markdown_brief(results, generated_utc="2026-12-02 15:40 UTC")
        self.assertIn("NUR DM (nicht öffentlich!)", md)
        self.assertIn("X25519MLKEM768 wird unterstützt", md)
        self.assertIn("einmalig einen kostenlosen White-Label-Bericht", md)

        with tempfile.TemporaryDirectory() as tmp:
            state_path = str(Path(tmp) / "state.json")
            self.assertEqual(lr.main(["--mark-sent", "pref.at", "--state", state_path]), 0)
            st = lr.load_state(state_path)
            self.assertIn("pref.at", st["sent"])


if __name__ == "__main__":
    unittest.main()
