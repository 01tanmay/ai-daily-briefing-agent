import unittest
from unittest.mock import patch
from briefing.core import Source, brief
from briefing.privacy import sensitive
from briefing.ollama_provider import ollama_brief
from briefing.insights import enrich
from briefing.email_render import render_email

def email(id,title,body=""):
    return Source(id,"email",title,body,"2026-11-28T08:00:00+05:30","https://example.org")

class PrivacyAndReviewTests(unittest.TestCase):
    @patch("briefing.ollama_provider.classify")
    def test_otp_never_reaches_model(self, classify):
        s=email("e","Your OTP","123456")
        result=ollama_brief([s],"2026-11-28")
        classify.assert_not_called()
        self.assertNotIn("123456",str(result))
        self.assertTrue(sensitive(s))
    def test_alerts_and_routine_balance(self):
        sources=[email("a","Security alert"),email("b","Your project will be paused"),email("c","Funds/Securities Balance")]
        result=brief(sources,"2026-11-28")
        result["review"]=[{"source_id":"c","title":sources[2].title,"url":sources[2].url,"summary":"Balance"}]
        enrich(result,sources,{})
        self.assertEqual({x["source_id"] for x in result["review"]},{"a","b"})
        self.assertTrue(all(x["priority"]=="high" for x in result["review"]))
        self.assertIn("official app or website",render_email(result))
