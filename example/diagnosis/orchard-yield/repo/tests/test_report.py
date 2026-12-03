import unittest

from orchard.report import yield_per_tree


class YieldTests(unittest.TestCase):
    def test_two_bearing_trees(self):
        trees = [{"tree": "A1", "block": "A", "planted_week": "0", "status": "bearing"},
                 {"tree": "A2", "block": "A", "planted_week": "0", "status": "bearing"}]
        harvest = [{"week": "12", "tree": "A1", "kg": "11"}, {"week": "12", "tree": "A2", "kg": "9"}]
        self.assertEqual(yield_per_tree(trees, harvest, 12), 10.0)

    def test_a_week_without_trees_is_zero(self):
        self.assertEqual(yield_per_tree([], [], 12), 0.0)


if __name__ == "__main__":
    unittest.main()
