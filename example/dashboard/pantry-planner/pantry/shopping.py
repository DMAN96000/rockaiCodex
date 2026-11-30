"""Build a shopping list from a week of planned recipes."""


def build_list(recipes):
    """Add up each ingredient by name and unit."""
    totals = {}
    for recipe in recipes:
        for item in recipe.ingredients:
            key = (item["name"], item["unit"])
            totals[key] = totals.get(key, 0) + item["qty"]
    return [{"name": name, "unit": unit, "qty": qty} for (name, unit), qty in sorted(totals.items())]
