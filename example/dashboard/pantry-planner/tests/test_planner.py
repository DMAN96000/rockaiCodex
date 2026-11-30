import random
import unittest

from pantry.planner import plan_week


class PlanWeekTest(unittest.TestCase):
    def test_returns_one_dinner_per_day(self):
        recipes = [f"Dinner {n}" for n in range(10)]
        self.assertEqual(len(plan_week(recipes, rng=random.Random(1))), 7)
