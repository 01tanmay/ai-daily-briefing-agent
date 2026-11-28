import unittest
from unittest.mock import MagicMock
from briefing.core import Source, brief, render_html
from briefing.insights import enrich
from briefing.delivery import deliver

class ProductTests(unittest.TestCase):
    def test_grounded_mentions(self):
        s=Source("e","email","Invoice approval required","Please confirm. INR 1,200 due tomorrow.","2026-11-28T08:00:00+05:30","https://example.org")
        result=enrich(brief([s],"2026-11-28"),[s],{"priority_keywords":["invoice"]})
        self.assertEqual(result["obligations"][0]["amount_mentions"],["INR 1,200"])
        self.assertEqual(result["obligations"][0]["date_mentions"],["due tomorrow"])
        self.assertTrue(result["actions"][0]["preferred"])
        self.assertIn("INR 1,200",render_html(result))
    def test_send_self_only(self):
        g=MagicMock()
        u=g.users.return_value
        u.getProfile.return_value.execute.return_value={"emailAddress":"test@example.org"}
        u.messages.return_value.list.return_value.execute.return_value={}
        self.assertEqual(deliver(g,{"date":"2026-11-28","meetings":[],"actions":[]},"<p>Test</p>"),"sent")
        import base64
        from email import message_from_bytes
        raw=u.messages.return_value.send.call_args.kwargs["body"]["raw"]
        self.assertEqual(message_from_bytes(base64.urlsafe_b64decode(raw))["To"],"test@example.org")
    def test_duplicate_skips(self):
        g=MagicMock()
        u=g.users.return_value
        u.getProfile.return_value.execute.return_value={"emailAddress":"test@example.org"}
        u.messages.return_value.list.return_value.execute.return_value={"messages":[{"id":"existing"}]}
        self.assertEqual(deliver(g,{"date":"2026-11-28"},""),"already_sent")
        u.messages.return_value.send.assert_not_called()
    def test_related_meeting(self):
        event=Source("m","event","Architecture platform review","","2026-11-28T10:00:00+05:30","https://example.org")
        email=Source("e","email","Architecture platform notes","","2026-11-28T08:00:00+05:30","https://example.org")
        result=enrich(brief([event,email],"2026-11-28"),[event,email],{})
        self.assertEqual(result["meeting_context"][0]["related"][0]["source_id"],"e")
