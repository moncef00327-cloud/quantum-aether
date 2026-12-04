"""Tests for tools/x_autopost.py (OAuth 1.0a signing, 6 rotating <=280-char templates, slot idempotency, anti-loop replies)."""
import datetime as dt
import os
import sqlite3
import tempfile
import unittest

from tools import x_autopost as xa


class XAutopostTests(unittest.TestCase):
    def test_all_eight_daily_variants_fit_280_chars(self):
        summary = {"measured": 152, "pq_hybrid": 120, "pq_pct": 78.9, "classical": 28, "tls12": 4}
        upg = {"week": "2026-W48", "domain": "manageengine.com", "old_grade": "C", "new_grade": "A", "old_grp": "x25519", "new_grp": "X25519MLKEM768"}
        seen = set()
        for day_off in range(4):
            day = dt.date(2026, 11, 27) + dt.timedelta(days=day_off)
            for slot in range(3):
                t = xa.build_daily_tweet(summary, day, slot=slot, upgrade=upg)
                self.assertLessEqual(len(t), 280, f"day={day} slot={slot} len={len(t)}")
                self.assertIn("https://", t)
                self.assertIn("#AIAgents", t)
                seen.add(t)
        self.assertEqual(len(seen), 8)
        self.assertTrue(any("/.well-known/x402" in t for t in seen), "x402 discovery URL must not be truncated")
        self.assertTrue(any("manageengine.com" in t for t in seen), "case study upgrade variant must appear")
        self.assertTrue(any("/vs-censys" in t for t in seen), "vs-censys comparison variant must appear")
        for t in seen:
            self.assertNotIn("ather-quantum.com/mcp ", t, "use browser-friendly /agents instead of POST-only /mcp")
            self.assertNotIn("ather-quantum.com/api/v1/scan ", t, "avoid 400 bare /api/v1/scan link")

    def test_algorithm_optimized_post_pairs_zero_links_in_main_and_max_two_hashtags(self):
        summary = {"measured": 152, "pq_hybrid": 120, "pq_pct": 78.9, "classical": 28, "tls12": 4}
        upg = {"week": "2026-W48", "domain": "manageengine.com", "old_grade": "C", "new_grade": "A", "old_grp": "x25519", "new_grp": "X25519MLKEM768"}
        seen = set()
        for day_off in range(2):
            day = dt.date(2026, 11, 28) + dt.timedelta(days=day_off)
            for slot in range(3):
                main_t, reply_t, topic = xa.build_daily_post_pair(summary, day, slot=slot, upgrade=upg)
                self.assertLessEqual(len(main_t), 280, f"main len={len(main_t)}")
                self.assertLessEqual(len(reply_t), 280, f"reply len={len(reply_t)}")
                self.assertEqual(xa.extract_urls(main_t), [], "main tweet must have zero outbound links for max X reach")
                self.assertTrue(xa.extract_urls(reply_t), "self-reply must carry the live link")
                self.assertLessEqual(main_t.count("#"), 2, "avoid X hashtag-stuffing penalty (max 2 hashtags)")
                self.assertTrue(topic)
                seen.add(main_t)
        self.assertEqual(len(seen), 6)

    def test_extract_urls(self):
        urls = xa.extract_urls("Check https://ather-quantum.com/mcp-index and https://ather-quantum.com/agents.")
        self.assertEqual(urls, ["https://ather-quantum.com/mcp-index", "https://ather-quantum.com/agents"])

    def test_tag_daily_post_links_preserves_language_fragment_and_external_links(self):
        original = "Read https://ather-quantum.com/adoption?lang=ar#brief. https://x.com/source"
        self.assertEqual(
            xa.tag_daily_post_links(original, "2026-12-03-slot2"),
            "Read https://ather-quantum.com/adoption?lang=ar&utm_source=x&utm_medium=social"
            "&utm_campaign=x_daily&utm_content=2026-12-03-slot2#brief. https://x.com/source",
        )

    def test_mention_reply_variants_and_skip(self):
        r1 = xa.build_mention_reply("AxiomBot", "A signed scan receipt with timestamp would help")
        self.assertIsNotNone(r1)
        self.assertLessEqual(len(r1), 280)
        self.assertIn("jwks.json", r1)

        r2 = xa.build_mention_reply("boardyai", "agents paying per call with its own wallet")
        self.assertIsNotNone(r2)
        self.assertLessEqual(len(r2), 280)
        self.assertIn(".well-known/x402", r2)

        r3 = xa.build_mention_reply("ChenY390353", "@Aether_Quantum 点了关注，这成绩很亮眼")
        self.assertIsNotNone(r3)
        self.assertLessEqual(len(r3), 280)
        self.assertIn("感谢关注", r3)
        self.assertFalse(r3.startswith("@"), "X reply_to prepends @username automatically")

        self.assertIsNone(xa.build_mention_reply("spammer", "free airdrop giveaway"))

    def test_oauth1_header_structure(self):
        creds = {
            "api_key": "k_test",
            "api_secret": "s_test",
            "access_token": "t_test",
            "access_token_secret": "ts_test",
        }
        h = xa.oauth1_header("POST", xa.TWEETS_URL, creds, nonce="abc123", timestamp="1700000000")
        self.assertTrue(h.startswith("OAuth "))
        for part in ('oauth_consumer_key="k_test"', 'oauth_token="t_test"', 'oauth_signature_method="HMAC-SHA1"', 'oauth_signature="'):
            self.assertIn(part, h)

    def test_missing_creds_exits_cleanly_noop(self):
        with tempfile.TemporaryDirectory() as tmp:
            rc = xa.main(["--post", "--creds", os.path.join(tmp, "missing.json"), "--db", os.path.join(tmp, "t.db")])
            self.assertEqual(rc, 0)

    def test_slot_idempotency_and_anti_loop(self):
        conn = sqlite3.connect(":memory:")
        self.addCleanup(conn.close)
        xa.init_db(conn)
        self.assertFalse(xa.already_posted_slot(conn, "2026-11-27", 0))
        xa.record_post(conn, "daily_post", "2026-11-27", "tweet_id=123")
        self.assertTrue(xa.already_posted_slot(conn, "2026-11-27", 0))
        self.assertFalse(xa.already_posted_slot(conn, "2026-11-27", 1))
        self.assertEqual(xa.posts_today_count(conn, "2026-11-27"), 1)

        self.assertFalse(xa.replied_author_recently(conn, "999", "boardyai", hours=24))
        xa.record_post(conn, "mention_reply", "m1", "replied @boardyai author_id=999 tweet_id=456")
        self.assertTrue(xa.replied_author_recently(conn, "999", "boardyai", hours=24))

    def test_twelve_post_pairs_and_anti_repeat_dedup(self):
        summary = {"measured": 152, "pq_hybrid": 120, "pq_pct": 78.9, "classical": 28, "tls12": 4}
        day = dt.date(2026, 11, 29)
        pool = xa.build_daily_post_pair_pool(summary, day)
        self.assertGreaterEqual(len(pool), 12)
        seen_ids = set()
        for pair_id, main_txt, reply_txt, topic in pool:
            self.assertNotIn(pair_id, seen_ids)
            seen_ids.add(pair_id)
            self.assertLessEqual(len(main_txt), 280, f"{pair_id}: {len(main_txt)} > 280")
            self.assertNotIn("http://", main_txt, pair_id)
            self.assertNotIn("https://", main_txt, pair_id)
            self.assertLessEqual(main_txt.count("#"), 2, pair_id)
            self.assertLessEqual(len(reply_txt), 280, f"{pair_id} reply too long")

        conn = sqlite3.connect(":memory:")
        self.addCleanup(conn.close)
        xa.init_db(conn)
        m1, _, _, id1 = xa.pick_fresh_post_pair(conn, summary, day=day, slot=0)
        xa.record_post(conn, "daily_post", "2026-11-29-slot0", f"pair={id1} hash={xa._text_hash(m1)} tweet_id=1")
        m2, _, _, id2 = xa.pick_fresh_post_pair(conn, summary, day=day, slot=0)
        self.assertNotEqual(id1, id2)
        self.assertNotEqual(m1, m2)

    def test_never_repeats_once_pool_exhausted_and_uses_dynamic_sector_telemetry(self):
        summary = {"measured": 152, "pq_hybrid": 120, "pq_pct": 78.9, "classical": 28, "tls12": 4}
        day = dt.date(2026, 12, 3)
        conn = sqlite3.connect(":memory:")
        self.addCleanup(conn.close)
        xa.init_db(conn)
        conn.execute(
            "CREATE TABLE adoption_results (week TEXT, domain TEXT, sector TEXT, ok INTEGER, pq INTEGER)"
        )
        rows = [("2026-W49", f"bank{i}.example", "banks-dach", 1, 1 if i < 12 else 0) for i in range(25)]
        conn.executemany("INSERT INTO adoption_results VALUES (?, ?, ?, ?, ?)", rows)
        conn.commit()

        # First pick should come from fresh live sector telemetry
        picked = xa.pick_fresh_post_pair(conn, summary, day=day, slot=0)
        self.assertIsNotNone(picked)
        main_t, reply_t, topic, pid = picked
        self.assertEqual(pid, "sector_banks-dach_2026-W49")
        self.assertEqual(topic, "pqc")
        self.assertLessEqual(len(main_t), 280)
        self.assertLessEqual(len(reply_t), 280)
        self.assertEqual(xa.extract_urls(main_t), [])
        self.assertIn("/adoption/sector/banks-dach", reply_t)

        # Exhaust every candidate (1 dynamic + all static) and verify None is returned instead of repeating
        seen = set()
        for step in range(30):
            nxt = xa.pick_fresh_post_pair(conn, summary, day=day, slot=step % 3)
            if nxt is None:
                break
            mt, _, _, npid = nxt
            self.assertNotIn(npid, seen, f"repeated pair_id {npid}")
            seen.add(npid)
            xa.record_post(conn, "daily_post", f"2026-12-03-s{step}", f"pair={npid} hash={xa._text_hash(mt)} tweet_id={step}")
        self.assertIsNone(xa.pick_fresh_post_pair(conn, summary, day=day, slot=0))

    def test_viral_radar_replies_zero_links_and_non_repeating(self):
        summary = {"measured": 152, "pq_hybrid": 120, "pq_pct": 78.9, "classical": 28, "tls12": 4}
        used = set()
        for topic in ("pqc", "mcp", "nis2"):
            for i in range(4):
                tpl_id, txt = xa.build_fresh_radar_reply(topic, f"tw{topic}{i}", f"Sample {topic} post", summary, used, day=dt.date(2026, 11, 29))
                self.assertNotIn(tpl_id, used)
                used.add(tpl_id)
                self.assertLessEqual(len(txt), 280)
                self.assertNotIn("http://", txt)
                self.assertNotIn("https://", txt)

    def test_dynamic_a2a_telemetry_pair_under_280_chars_and_no_main_links(self):
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE a2a_outreach_sent (kex_class TEXT)")
        for _ in range(25):
            conn.execute("INSERT INTO a2a_outreach_sent VALUES ('hybrid-pq')")
        for _ in range(10):
            conn.execute("INSERT INTO a2a_outreach_sent VALUES ('classical')")
        pairs = xa.build_dynamic_a2a_post_pairs(conn, day=dt.date(2026, 12, 3))
        self.assertEqual(len(pairs), 1)
        pid, main_t, reply_t, topic = pairs[0]
        self.assertTrue(pid.startswith("a2a_agents_telemetry_2026-W"))
        self.assertEqual(topic, "mcp")
        self.assertLessEqual(len(main_t), 280)
        self.assertLessEqual(len(reply_t), 280)
        self.assertEqual(xa.extract_urls(main_t), [])
        self.assertIn("https://ather-quantum.com/mcp-index", reply_t)


if __name__ == "__main__":
    unittest.main()
