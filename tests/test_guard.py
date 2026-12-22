import unittest
from decimal import Decimal as D

from demo.__main__ import assistant_check
from demo.guard import Evidence, allow_lookup, unsupported


def evidence(*results, text=""):
    e = Evidence()
    e.add_text(text)
    e.add_result(results)
    return e


class Lookups(unittest.TestCase):
    def test_only_ids_from_the_conversation_are_allowed(self):
        e = evidence(text="What about CU-1002?")
        self.assertIsNone(allow_lookup("CU-1002", e))
        self.assertIn("CU-1020", allow_lookup("CU-1020", e))

    def test_ids_from_earlier_results_are_allowed(self):
        self.assertIsNone(allow_lookup("WH-2001", evidence({"contracts": ["WH-2001"]})))


class Answers(unittest.TestCase):
    def test_exact_and_rounded_figures_pass(self):
        e = evidence({"total": D("1234567.89")})
        for text in ("1,234,567.89", "1,234,568", "1,234.6k", "1.23 million"):
            self.assertEqual(unsupported(f"The total is {text}.", e), [], text)

    def test_wrong_rounding_is_reported(self):
        e = evidence({"total": D("1234567.89")})
        self.assertEqual(unsupported("The total is 1.24 million.", e), ["1.24 million"])

    def test_figures_the_model_added_up_itself_are_reported(self):
        e = evidence({"a": D(100), "b": D(250)})
        self.assertEqual(unsupported("100 and 250 make 350.", e), ["350"])

    def test_a_loss_may_be_written_without_its_sign(self):
        self.assertEqual(unsupported("A loss of 6,200.", evidence({"futures": D(-6200)})), [])

    def test_unknown_ids_are_reported(self):
        self.assertEqual(unsupported("See CU-9999.", evidence(text="CU-1001")), ["CU-9999"])

    def test_demo_catches_the_swapped_digits(self):
        check = assistant_check()
        self.assertIsNotNone(check["refusal"])
        self.assertEqual(check["problems"], ["1,078,200"])


if __name__ == "__main__":
    unittest.main()
