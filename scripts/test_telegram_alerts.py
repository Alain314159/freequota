import io
import json
import unittest

import telegram_alerts as tg

CH = [
    {"date": "2026-12-28", "service": "A", "service_id": "a",
     "summary": "cut", "source_url": "https://a.example/pricing"},
    {"date": "2026-12-29", "service": "B", "service_id": "b",
     "summary": "flag noise", "source_url": "https://b.example", "type": "flagged"},
]


class TelegramAlerts(unittest.TestCase):
    def test_only_verified_and_signed(self):
        import tempfile, pathlib
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "changes.json"
            p.write_text(json.dumps(CH))
            got = tg.load_changes(path=p)
        self.assertEqual([c["service"] for c in got], ["A"])
        msg = tg.format_message(got)
        self.assertIn("zorvanx", msg)
        self.assertIn("https://a.example/pricing", msg)
        self.assertNotIn("flag noise", msg)

    def test_silence_when_empty(self):
        self.assertIsNone(tg.format_message([]))

    def test_send_refused_without_env(self):
        self.assertEqual(tg.main(["--send", "--since", "2026-12-01"]), 2)

    def test_send_payload(self):
        seen = {}

        def opener(req, timeout=0):
            seen["url"] = req.full_url
            seen["body"] = json.loads(req.data)
            return io.BytesIO(json.dumps({"ok": True}).encode())

        self.assertTrue(tg.send_telegram("hi", "TOK", "@chan", opener))
        self.assertIn("/botTOK/sendMessage", seen["url"])
        self.assertEqual(seen["body"]["chat_id"], "@chan")


if __name__ == "__main__":
    unittest.main()
