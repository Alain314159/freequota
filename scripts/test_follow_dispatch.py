#!/usr/bin/env python3
"""Unit tests for follow_dispatch.message headers per outbox payload."""
import io
import json
import pathlib
import sys
import unittest
import urllib.error
from unittest import mock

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

    def test_all_outboxes_drained(self):
        self.assertEqual(fd.OUTBOXES, ("/api/follow/outbox",
                                       "/api/newsletter/outbox",
                                       "/api/notify/outbox",
                                       "/api/service-claim/outbox",
                                       "/api/account/outbox"))

    def test_notify_confirm_uses_own_subject_body(self):
        # Notify payloads carry subject/body and service_id (not the
        # follow-confirmation "service" key), so they must not be
        # rewritten as follow mail.
        msg = fd.message({
            "kind": "confirm", "to": "a@b.co", "service_id": "clerk",
            "topic": "card_unknown",
            "subject": "Confirm: notify me about Clerk on FreeQuota",
            "body": "click to confirm",
            "unsubscribe_url": "https://w/api/notify/unsubscribe?token=x",
            "list_unsubscribe_post": True})
        self.assertIn("Subject: Confirm: notify me about Clerk", msg)
        self.assertIn("List-Unsubscribe-Post: List-Unsubscribe=One-Click",
                      msg)


class CallRetry401(unittest.TestCase):
    """Secret rotation propagates gradually: 401s right after a
    rotation are retried, other errors are not."""

    def _http_error(self, code):
        return urllib.error.HTTPError("https://w", code, "x", {}, None)

    def test_401_retried_until_success(self):
        ok = mock.MagicMock()
        ok.__enter__.return_value = io.BytesIO(
            json.dumps({"outbox": []}).encode())
        sleeps = []
        with mock.patch.object(fd.urllib.request, "urlopen",
                               side_effect=[self._http_error(401),
                                            self._http_error(401), ok]):
            out = fd.call("GET", "/api/newsletter/outbox", "s",
                          delays=(1, 2, 3), sleep=sleeps.append)
        self.assertEqual(out, {"outbox": []})
        self.assertEqual(sleeps, [1, 2])

    def test_401_gives_up_after_delays(self):
        with mock.patch.object(fd.urllib.request, "urlopen",
                               side_effect=self._http_error(401)):
            with self.assertRaises(urllib.error.HTTPError):
                fd.call("GET", "/api/service-claim/outbox", "s",
                        delays=(0,), sleep=lambda _: None)

    def test_other_4xx_not_retried(self):
        with mock.patch.object(fd.urllib.request, "urlopen",
                               side_effect=self._http_error(404)) as m:
            with self.assertRaises(urllib.error.HTTPError):
                fd.call("GET", "/api/follow/outbox", "s",
                        delays=(0, 0), sleep=lambda _: None)
        self.assertEqual(m.call_count, 1)

    def test_connection_reset_retried(self):
        ok = mock.MagicMock()
        ok.__enter__.return_value = io.BytesIO(
            json.dumps({"outbox": []}).encode())
        with mock.patch.object(
                fd.urllib.request, "urlopen",
                side_effect=[ConnectionResetError("closed"), ok]):
            out = fd.call("GET", "/api/newsletter/outbox", "s",
                          delays=(0,), sleep=lambda _: None)
        self.assertEqual(out, {"outbox": []})


if __name__ == "__main__":
    unittest.main()
