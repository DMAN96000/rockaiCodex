"""Recipes and per-serving amounts."""


class Recipe:
    def __init__(self, title, servings, ingredients):
        self.title = title
        self.servings = servings
        self.ingredients = ingredients


def per_serving(recipe):
    """Ingredient amounts for one serving."""
    return [dict(item, qty=item["qty"] / recipe.servings) for item in recipe.ingredients]
