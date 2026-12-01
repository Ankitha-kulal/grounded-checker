import unittest

from grounded import check


GENERAL_RULE = "Items can be returned within 30 days."
SALE_RULE = "Sale items cannot be returned."
REFUND_RULE = "Customers receive a refund for eligible returns."
POLICY = " ".join((GENERAL_RULE, SALE_RULE, REFUND_RULE))
MONTH_CLAIM = "You have a month to return items."


class GroundedTests(unittest.TestCase):
    def test_example_cases(self):
        cases = (
            ("For eligible returns, customers get a refund.", "supported", ()),
            ("Refunds arrive within five days.", "unsupported", ()),
            (
                "Customers receive a refund or store credit for eligible returns.",
                "partial",
                ("store", "credit"),
            ),
        )
        for answer, verdict, extras in cases:
            with self.subTest(verdict=verdict):
                result, = check(POLICY, answer)
                self.assertEqual(result.claim, answer)
                self.assertEqual(result.verdict, verdict)
                self.assertEqual(result.extra_words, extras)
                if verdict != "unsupported":
                    self.assertEqual(result.evidence, REFUND_RULE)

    def test_negation_checks_policy_sentence_beyond_closest_match(self):
        answer = "Sale items can be returned within 30 days."
        closest_only, = check(GENERAL_RULE, answer)
        self.assertEqual(closest_only.verdict, "supported")
        result, = check(POLICY, answer)
        self.assertEqual(result.verdict, "unsupported")
        self.assertEqual(result.evidence, SALE_RULE)
        self.assertIn("Negation", result.reason)

    def test_changed_day_count_and_equivalent_number_words(self):
        for day_count, expected in (
            ("60", "unsupported"),
            ("sixty", "unsupported"),
            ("thirty", "supported"),
        ):
            with self.subTest(day_count=day_count):
                answer = f"Items can be returned within {day_count} days."
                result, = check(GENERAL_RULE, answer)
                self.assertEqual(result.verdict, expected)
                if expected == "unsupported":
                    self.assertIn("Numbers", result.reason)

    def test_general_return_claim_does_not_trigger_sale_item_negation(self):
        result, = check(POLICY, MONTH_CLAIM)
        self.assertIsNone(result.reason)
        self.assertEqual(result.evidence, GENERAL_RULE)

    def test_shipping_claim_is_unsupported_without_a_number_mismatch(self):
        result, = check(POLICY, "We pay for return shipping.")
        self.assertEqual(result.verdict, "unsupported")
        self.assertIn("content words", result.reason)

    @unittest.expectedFailure
    def test_month_paraphrase_is_supported(self):
        # The checker cannot relate "a month" to the policy's "30 days".
        result, = check(POLICY, MONTH_CLAIM)
        self.assertEqual(result.verdict, "supported")


if __name__ == "__main__":
    unittest.main()
