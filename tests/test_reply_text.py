"""A correct reply with text around it is read; one that leaves any doubt about which text was meant is refused as before."""
import unittest

from rockflow.core import Stop
from rockflow.model import model_object, unwrapped

GOOD = '{"verdict": "pass", "note": "a } and a ``` inside"}'


class Around(unittest.TestCase):
    def read(self, reply, strict=False):
        found = unwrapped(reply, strict=strict)
        return None if found is None else model_object(found)

    def test_plain_text_a_fence_and_finished_reasoning_are_set_aside(self):
        for reply in ("Here is the plan:\n" + GOOD, GOOD + "\nLet me know.", f"Sure.\n```json\n{GOOD}\n```\nDone.",
                      f"<think>First {{\"verdict\": \"block\"}} came up.</think>\n{GOOD}", f"<reasoning>x</reasoning>Here:\n{GOOD}"):
            with self.subTest(reply):
                self.assertEqual(self.read(reply)["verdict"], "pass")

    def test_any_doubt_about_which_text_was_meant_is_no_reply(self):
        for reply in (GOOD + "\n" + GOOD, GOOD + '\n{"verdict": "blo', f"[{GOOD}]", f"<think>{GOOD}</think>", f"<think>{GOOD}",
                      f"{GOOD}<think>but", "It said '" + GOOD + "'", "> " + GOOD, "`" + GOOD + "`", "x" * 401 + GOOD, GOOD + "x" * 401,
                      f"```json\n{GOOD}\n", f"```\nother\n```\n```json\n{GOOD}\n```", "No object here", "", '{"verdict": "pass"',
                      "<think>a</think><think>b</think>" + GOOD):
            with self.subTest(reply):
                self.assertIsNone(self.read(reply))
        with self.assertRaisesRegex(Stop, "duplicate"):
            self.read('Here: {"verdict": "pass", "verdict": "block"}')

    def test_a_block_that_opens_inside_another_is_never_taken_for_finished(self):
        for strict in (True, False):
            self.assertIsNone(unwrapped('<think>outer <think>inner</think>{"verdict": "pass"}', strict=strict))

    def test_a_review_may_only_have_finished_reasoning_in_front(self):
        for reply in (f"<think>ok</think>\n{GOOD}", f"<think>ok</think>\n```json\n{GOOD}\n```"):
            self.assertEqual(self.read(reply, strict=True)["verdict"], "pass")
        for reply in ("One concern remains.\n" + GOOD, GOOD + "\nBut check the limit.", f"<think>ok</think>But look:\n{GOOD}"):
            with self.subTest(reply), self.assertRaises(Stop):
                model_object(unwrapped(reply, strict=True) or reply)


if __name__ == "__main__":
    unittest.main()
