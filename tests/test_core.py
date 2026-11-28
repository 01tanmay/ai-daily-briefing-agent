import unittest
from briefing.core import Source, brief, dedupe, render_html, validate_grounding


def src(id, kind="email", title="Please review", body="", when="2026-11-28T09:00:00+05:30", thread_id=""):
    return Source(id, kind, title, body, when, "https://example.org/" + id, thread_id)


class BriefTests(unittest.TestCase):
    def test_threads_collapse_to_latest(self):
        data = [src("m1", thread_id="t", when="2026-11-27T09:00:00+05:30"), src("m2", thread_id="t")]
        self.assertEqual([s.id for s in dedupe(data)], ["m2"])

    def test_day_filters_events_and_keeps_relevant_email(self):
        data = [src("today", "event"), src("other", "event", when="2026-11-29T09:00:00+05:30"),
                src("important"), src("newsletter", title="Newsletter")]
        result = brief(data, "2026-11-28")
        self.assertEqual(len(result["meetings"]), 1)
        self.assertEqual(len(result["important_emails"]), 1)
        self.assertEqual(result["actions"][0]["source_ids"], ["important"])
        validate_grounding(result, data)

    def test_bad_citations_are_rejected(self):
        data = [src("a")]
        result = brief(data, "2026-11-28")
        result["actions"][0]["source_ids"] = ["nonexistent"]
        with self.assertRaises(ValueError):
            validate_grounding(result, data)

    def test_html_escapes_titles(self):
        data = [src("evil", "event", "<script>alert(1)</script>")]
        output = render_html(brief(data, "2026-11-28"))
        self.assertNotIn("<script>", output)
        self.assertIn("&lt;script&gt;", output)


if __name__ == "__main__":
    unittest.main()
