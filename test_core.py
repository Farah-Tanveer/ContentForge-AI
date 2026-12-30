import unittest
from forge import Brief, workflow, review, count


class Tests(unittest.TestCase):
    def test_count(self):
        self.assertEqual(count("# Title\n> Clip notes\nIt's eye-opening [1] 00:22"), 2)
        for target in ["2","1-2","3±1"]:
            self.assertFalse(review(Brief(length=target), "two words")["warnings"])

    def test_pause(self):
        b = Brief(mode="Auto", length="3-1", required="go", banned="GO")
        self.assertEqual(len(workflow().invoke({"brief": b})["questions"]), 4)

    def test_route(self):
        for mode in ["Blog","Script","Article"]:
            b = Brief(mode="Auto", topic=f"{mode} about rain", audience="Students", length="150")
            self.assertEqual(workflow().invoke({"brief": b})["brief"].mode, mode)

    def test_preserve(self):
        b = Brief(topic="Rain", operation="Format", body="  unchanged\n")
        self.assertEqual(workflow(self.fail).invoke({"brief": b})["body"], b.body)

    def test_revision_gates(self):
        for op in ("Resize", "Feedback", "Research"):
            b = Brief(topic="Example", operation=op, body="Some text")
            self.assertTrue(workflow(self.fail).invoke({"brief": b})["questions"])
            b.provider, b.consent = "Azure", True
            self.assertTrue(workflow(self.fail).invoke({"brief": b})["questions"])
            b.length, b.instructions, b.references = "2", "Clarify", "Source"
            result = workflow(lambda brief: "Updated passage").invoke({"brief": b})
            self.assertEqual(result["body"], "Updated passage")

    def test_script_clarifications(self):
        brief = Brief(topic="Rain", instructions="Use bold headings. Avoid bold text.")
        result = workflow(self.fail).invoke({"brief":brief})
        self.assertEqual(len(result["questions"]),3)

    def test_academic_and_video_boundaries(self):
        for brief in [Brief(topic="Study findings",mode="Academic writing"),
                      Brief(topic="Waves",mode="Blog",references="https://youtu.be/example")]:
            self.assertTrue(workflow(self.fail).invoke({"brief":brief})["questions"])

    def test_narration(self):
        body = "# Opening\n> Source [2]\n" + "wave " * 100
        self.assertEqual(count(body),100)
        brief = Brief(topic="Waves", audience="Viewers", length="100")
        result = workflow(lambda _: body).invoke({"brief":brief})
        self.assertFalse(result["report"]["warnings"])

    def test_combined(self):
        from forge import plan
        from unittest.mock import Mock
        b = Brief(topic="Tides",operation="Grammar",extra_edits=["Resize","Grammar"],
                  provider="Azure",consent=True,length="2",body="Original long passage")
        self.assertEqual(plan(b),["Resize","Grammar"])
        model = Mock(return_value="Edited passage")
        result = workflow(model).invoke({"brief":b})
        model.assert_called_once()
        self.assertEqual(result["report"],dict(words=2,warnings=[]))
        b.operation="Format"
        self.assertEqual(plan(b),["Format"])
        self.assertEqual(workflow(self.fail).invoke({"brief":b})["body"],b.body)

    def test_content_modes(self):
        for mode, heading in [("Blog","Reader question"),("Article","Lead"),
                              ("SEO article","Search intent"),("Short video script","Hook"),
                              ("Academic writing","Literature synthesis")]:
            b = Brief(topic="Rain",mode=mode,audience="Viewers",length="200")
            result = workflow().invoke({"brief":b})
            self.assertIn("# "+heading, result["body"])
        for topic,heading in [("Rain proposal","Proposed methods"),("Rain manuscript","Results")]:
            b = Brief(topic=topic,mode="Academic writing",references="Study notes")
            self.assertIn("# "+heading, workflow().invoke({"brief":b})["body"])
