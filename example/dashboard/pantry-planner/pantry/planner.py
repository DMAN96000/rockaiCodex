"""Plan a week of dinners."""
import random


def plan_week(recipes, days=7, rng=None):
    """Pick a dinner for each day."""
    rng = rng or random.Random()
    return [rng.choice(recipes) for _ in range(days)]
