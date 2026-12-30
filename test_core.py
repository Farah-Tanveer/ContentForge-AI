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
            b = Brief(mode="Auto", topic=f"{mode} about rain")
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
