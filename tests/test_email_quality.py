import unittest
from briefing.core import Source, brief
from briefing.decision import decide
from briefing.insights import enrich
from briefing.email_render import render_email

class EmailQualityTests(unittest.TestCase):
    def test_render(self):
        s=Source("e","email","Invoice <script>","Invoice approval required","2026-11-28T08:00:00+05:30","https://example.org")
        result=brief([s],"2026-11-28")
        html=render_email(result)
        self.assertIn("max-width:640px",html)
        self.assertIn("Invoice &lt;script&gt;",html)
        self.assertNotIn("<script>",html)
        self.assertNotIn("<details>",html)
    def test_preference_surfaces_without_task(self):
        s=Source("e","email","AI course update","","2026-11-28T08:00:00+05:30","https://example.org")
        result=brief([s],"2026-11-28")
        result["updates"]=[{"source_id":"e","title":s.title,"url":s.url,"status":"informational"}]
        enrich(result,[s],{"priority_keywords":["course"]})
        self.assertEqual(len(result["review"]),1)
        self.assertEqual(result["actions"],[])
    def test_missed_explicit_subject_becomes_review(self):
        s=Source("e","email","Invoice approval required","","2026-11-28T08:00:00+05:30","https://example.org")
        item=dict(status="informational",priority="low",summary="Invoice",suggested_action="",evidence="")
        self.assertEqual(decide(s,item)["status"],"uncertain")
    def test_promotion_not_in_email(self):
        result=brief([],"2026-11-28")
        result["updates"]=[{"status":"promotional","title":"Flash sale"}]
        self.assertNotIn("Flash sale",render_email(result))
