import unittest

from pantry.recipes import Recipe, per_serving
from pantry.shopping import build_list


def stew(servings=4):
    return Recipe("Lemon chickpea stew", servings, [{"name": "chickpeas", "qty": 2, "unit": "can"},
                                                    {"name": "lemon", "qty": 1, "unit": "each"}])


class RecipeTest(unittest.TestCase):
    def test_per_serving_divides_by_servings(self):
        self.assertEqual(per_serving(stew(4))[0]["qty"], 0.5)

    def test_shopping_list_adds_matching_ingredients(self):
        self.assertEqual(build_list([stew(), stew()])[0], {"name": "chickpeas", "unit": "can", "qty": 4})

    @unittest.skip("Unicode fractions such as 1/2 written as a single character are not parsed yet")
    def test_unicode_fraction_amounts(self):
        pass
