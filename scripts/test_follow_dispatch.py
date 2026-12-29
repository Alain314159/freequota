#!/usr/bin/env python3
"""Unit tests for follow_dispatch.message headers per outbox payload."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import follow_dispatch as fd


class MessageHeaders(unittest.TestCase):
    def test_newsletter_issue_one_click_unsubscribe(self):
        msg = fd.message({
            "kind": "issue", "to": "a@b.co", "subject": "Weekly",
            "body": "changes", "unsubscribe_url": "https://w/unsub?d=1.x",
            "list_unsubscribe_post": True})
        self.assertIn("List-Unsubscribe: <https://w/unsub?d=1.x>", msg)
        self.assertIn("List-Unsubscribe-Post: List-Unsubscribe=One-Click", msg)
        self.assertIn("Subject: Weekly", msg)

    def test_claim_mail_has_no_unsubscribe_header(self):
        msg = fd.message({
            "kind": "confirm", "to": "owner@clerk.com",
            "subject": "Confirm your claim", "body": "click",
            "confirm_url": "https://w/confirm"})
        self.assertNotIn("List-Unsubscribe", msg)
        self.assertIn("Subject: Confirm your claim", msg)

    def test_follow_confirm_keeps_existing_copy_and_headers(self):
        msg = fd.message({
            "kind": "confirm", "service": "Clerk", "to": "a@b.co",
            "confirm_url": "https://w/c", "unsubscribe_url": "https://w/u"})
        self.assertIn("Subject: Confirm: follow Clerk on FreeQuota", msg)
        self.assertIn("List-Unsubscribe: <https://w/u>", msg)
        self.assertIn("List-Unsubscribe-Post: List-Unsubscribe=One-Click", msg)

    def test_all_three_outboxes_drained(self):
        self.assertEqual(fd.OUTBOXES, ("/api/follow/outbox",
                                       "/api/newsletter/outbox",
                                       "/api/service-claim/outbox"))


if __name__ == "__main__":
    unittest.main()
