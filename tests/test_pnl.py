import unittest
from dataclasses import replace
from datetime import date
from decimal import Decimal as D

from demo.data import AS_OF, SAMPLE
from demo.pnl import grand_total, strategy_results


def by_name(results):
    return {r.strategy: r for r in results}


class StrategyResults(unittest.TestCase):
    def test_total_matches_hand_calculation(self):
        copper = by_name(strategy_results(SAMPLE, AS_OF))["Copper basis"]
        # -200*8900 + 120*9060 + 80 open * 9010 = 28,000
        self.assertEqual(copper.spot, D("28000.00"))
        self.assertEqual(copper.total, D("28000") - D("6200") - D("1840.50"))

    def test_records_after_the_reporting_date_do_not_count(self):
        copper = by_name(strategy_results(SAMPLE, date(2030, 3, 31)))["Copper basis"]
        # The later sale closes the position, so no price is needed.
        self.assertEqual(copper.spot, D("37000.00") - D("200"))

    def test_missing_price_is_unknown_not_zero(self):
        results = strategy_results(SAMPLE, AS_OF)
        self.assertIsNone(by_name(results)["Rubber spread"].total)
        total, left_out = grand_total(results)
        self.assertEqual(left_out, ["Rubber spread"])
        self.assertEqual(total, sum(r.total for r in results if r.total is not None))

    def test_matched_position_needs_no_price(self):
        copper = replace(SAMPLE, quotes=())
        result = by_name(strategy_results(copper, date(2030, 3, 31)))["Copper basis"]
        self.assertIsNotNone(result.total)

    def test_steps_add_up_to_the_total(self):
        for r in strategy_results(SAMPLE, AS_OF):
            if r.total is not None:
                *spot, futures, fees = r.steps
                self.assertEqual(sum(s.value for s in spot) + futures.value - fees.value, r.total)
                self.assertTrue(all(s.sources for s in r.steps))


class DepartmentAccess(unittest.TestCase):
    def test_other_departments_are_hidden(self):
        results = by_name(strategy_results(SAMPLE, AS_OF, {"Metals"}))
        self.assertNotIn("Rubber spread", results)
        self.assertEqual(results["Copper basis"], by_name(strategy_results(SAMPLE, AS_OF))["Copper basis"])

    def test_shared_strategy_shows_own_contracts_only(self):
        wheat = by_name(strategy_results(SAMPLE, AS_OF, {"Metals"}))["Wheat carry"]
        self.assertIsNone(wheat.total)
        self.assertIsNone(wheat.futures)
        sources = [s for step in wheat.steps for s in step.sources]
        self.assertNotIn("contracts.xlsx row 4", sources)  # the Grains purchase


if __name__ == "__main__":
    unittest.main()
