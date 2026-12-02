"""Scripted model replies for the dashboard demo and tests. A test double, never a production adapter.

Each scenario is keyed by the operator's exact request. Every reply still goes through the
engine's validation, real Git edits, real unittest checks and a separate review call, so the
dashboard is exercised end to end with fictional content. See README.md for the scenarios.
"""
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import re
import time

from example.conversations.scripted import PLANS, answer_for, selection_account
from rockflow.core import Stop

HERE = Path(__file__).resolve().parent
EXPERIMENT = "Run Experiment 1 on a week of saved plans before changing how amounts are stored."
SCALE = ("Add scale_recipe() in a new pantry/scaling.py that returns a scaled copy, "
         "and use it wherever amounts are shown or added up.")
# The option the scaling scenario implements, proposed with its targets and checks. Others stay for discussion.
PANTRY_PLANS = dict(PLANS, **{SCALE: (
    "implement_change", [("pantry/scaling.py", "create", "scale_recipe() returns a scaled copy of a recipe."),
                         ("tests/test_scaling.py", "create", "Tests of scaling up, down and the unchanged original.")],
    [("Scaling up and down returns new amounts and leaves the stored recipe unchanged.", True)]),
    EXPERIMENT: ("prepare_evaluation", [], [])})
ASK = "How could I scale a recipe to a different number of servings? Give me three options."
EXPLAIN = "How could I scale a recipe to a different number of servings? Explain the options only. Don't change anything."
REVIEW = "Is storing one servings number per recipe a sound way to scale recipes? Review the approach."
REPEATS = "Don't plan the same dinner twice in one week."
CRASH = "The planner crashes when a recipe has no servings value. Fix it."
MOCKUPS = "Create three HTML mockups of the recipe card that show prep time. Don't change the app yet."
EXPORT = "Export the shopping list as a PDF."
REFACTOR = "Move catalogue search into its own module. No behavior changes."
CHANGES = {"repeats": REPEATS, "crash": CRASH, "mockups": MOCKUPS, "export": EXPORT, "refactor": REFACTOR}
LOG = []  # (role, model name or None) for tests

SCALING = '''"""Scale a recipe to a different number of servings."""
from fractions import Fraction

from .recipes import Recipe


def scale_recipe(recipe, servings):
    """Return a copy of recipe with every amount scaled to the new servings."""
    if servings <= 0:
        raise ValueError("servings must be positive")
    factor = Fraction(servings, recipe.servings or 1)
    ingredients = [dict(item, qty=float(Fraction(item["qty"]).limit_denominator(64) * factor))
                   for item in recipe.ingredients]
    return Recipe(recipe.title, servings, ingredients)
'''
SCALING_TESTS = '''import unittest

from pantry.recipes import Recipe
from pantry.scaling import scale_recipe


def stew(servings=4):
    return Recipe("Lemon chickpea stew", servings, [{"name": "chickpeas", "qty": 2, "unit": "can"},
                                                    {"name": "lemon", "qty": 1, "unit": "each"}])


class ScaleRecipeTest(unittest.TestCase):
    def test_scales_up(self):
        self.assertEqual(scale_recipe(stew(4), 8).ingredients[0]["qty"], 4)

    def test_scales_down(self):
        self.assertEqual(scale_recipe(stew(4), 2).ingredients[1]["qty"], 0.5)

    def test_original_is_untouched(self):
        recipe = stew(4)
        scale_recipe(recipe, 8)
        self.assertEqual(recipe.ingredients[0]["qty"], 2)

    def test_rejects_zero_servings(self):
        with self.assertRaises(ValueError):
            scale_recipe(stew(4), 0)

    @unittest.skip("Unicode fractions such as 1/2 written as a single character are not parsed yet")
    def test_unicode_fraction_amounts(self):
        pass
'''
PLANNER_OLD = '''def plan_week(recipes, days=7, rng=None):
    """Pick a dinner for each day."""
    rng = rng or random.Random()
    return [rng.choice(recipes) for _ in range(days)]'''
PLANNER_NEW = '''class NotEnoughRecipes(ValueError):
    """Raised when there are fewer recipes than days to plan."""


def plan_week(recipes, days=7, rng=None):
    """Pick a different dinner for each day."""
    rng = rng or random.Random()
    pool = list(recipes)
    if len(pool) < days:
        raise NotEnoughRecipes(f"need {days} recipes, have {len(pool)}")
    rng.shuffle(pool)
    return pool[:days]'''
REPEAT_TESTS = '''import random
import unittest

from pantry.planner import plan_week


class NoRepeatsTest(unittest.TestCase):
    def test_no_dinner_repeats_in_a_week(self):
        recipes = [f"Dinner {n}" for n in range(7)]
        self.assertEqual(len(set(plan_week(recipes, rng=random.Random(4)))), 7)
'''
DIVIDE = '''    return [dict(item, qty=item["qty"] / recipe.servings) for item in recipe.ingredients]'''
SERVINGS_TESTS = '''import unittest

from pantry.recipes import Recipe, per_serving


def recipe(servings):
    return Recipe("Rice", servings, [{"name": "rice", "qty": 300, "unit": "g"}])


class ServingsTest(unittest.TestCase):
    def test_missing_servings_does_not_crash(self):
        per_serving(recipe(None))
'''
CARDS = '''"""Recipe card rows for the weekly plan page."""
from html import escape


def card_row(recipe, prep_minutes=None):
    """The compact row from mockup B: title, servings and a prep-time pill when it is known."""
    pill = f'<span class="prep">{int(prep_minutes)} min</span>' if prep_minutes else ""
    return (f'<div class="row"><b>{escape(recipe.title)}</b>'
            f'<span>Serves {recipe.servings} · {len(recipe.ingredients)} ingredients</span>{pill}</div>')
'''
CARD_TESTS = '''import unittest

from pantry.cards import card_row
from pantry.recipes import Recipe

STEW = Recipe("Lemon chickpea stew", 4, [{"name": "chickpeas", "qty": 2, "unit": "can"}])


class CardRowTest(unittest.TestCase):
    def test_row_shows_prep_time(self):
        self.assertIn("15 min", card_row(STEW, prep_minutes=15))

    def test_row_without_prep_time_has_no_pill(self):
        self.assertNotIn("prep", card_row(STEW))
'''
SEARCH = '''"""Catalogue search: title and author matching."""


def search_titles(books, text):
    needle = text.strip().lower()
    return [book for book in books if needle in book.title.lower()]


def search_authors(books, text):
    needle = text.strip().lower()
    return [book for book in books if any(needle in author.lower() for author in book.authors)]
'''
CATALOGUE_OLD = SEARCH.split("\n\n\n", 1)[1].rstrip("\n")
NOTES = {
    "scaling": "The change does what was asked: recipes scale by servings and the original is left untouched. "
               "Two things to know. Amounts are scaled exactly, so 1.5 eggs stays 1.5 rather than an amount you "
               "can buy. And one test is skipped because single-character fractions are not parsed yet.",
    "repeats": "Each recipe now appears at most once in a week, and leftovers stay allowed as you said. One behavior "
               "change to know: with fewer recipes than days, planning now raises NotEnoughRecipes instead of "
               "repeating a dinner.",
    "crash": "All earlier findings are resolved: zero is handled, and the tests assert the returned ingredients "
             "for a missing and a zero servings value.",
    "mockups": "Three self-contained mockups and no application change. The review read the HTML; it cannot "
               "render it, so how each layout looks is for you to judge.",
    "cards": "The row follows mockup B, and a recipe without a prep time shows no empty pill.",
    "refactor": "The functions moved unchanged and catalogue.py imports them, so existing imports keep working. "
                "No behavior differences found.",
}


def read(*paths):
    return {"inspect": {"reads": [{"path": path} for path in paths]}}


def create(path, content):
    return {"path": path, "old": "", "new": content}


def scenario(ctx):
    prior = (ctx.get("prior_analysis") or {}).get("selected_recommendation", "")
    if prior:
        return "scaling" if "scale_recipe" in prior else None
    change = ctx.get("prior_change") or {}
    if change:
        return "cards" if change.get("request") == MOCKUPS else None
    request = ctx.get("request", "").strip().lower()
    return next((key for key, text in CHANGES.items() if text.lower() == request), None)


class PantryModel:
    """Scripted roles for the fictional pantry-planner and reading-room projects."""
    label = "scripted dashboard demo (test double)"
    # The fictional identifiers this scripted "runner" serves, and what it declares for named models.
    SERVED = ("birch-std-r4", "birch-xl-r4", "birch-mini-r3", "birch-std-r5")
    CAPABILITIES = {"api_types": ["dialogue-v1", "dialogue-v2"], "max_output_tokens": [1, 64000], "timeout": [1, 900]}

    def __init__(self, options=None, entry=None):
        self.entry = entry
        if entry:
            self.label = f"{entry['name']} (scripted test double)"
        self.last_call = None

    def capabilities(self):
        return {key: list(value) for key, value in self.CAPABILITIES.items()}

    def for_model(self, entry):
        return PantryModel(None, dict(entry))

    def complete(self, role, system, ctx):
        # Optional pause per call (ROCKFLOW_DEMO_DELAY seconds) so the live status can be watched.
        time.sleep(min(float(os.environ.get("ROCKFLOW_DEMO_DELAY") or 0), 10))
        LOG.append((role, self.entry["name"] if self.entry else None))
        self.last_call = {"role": role, "category": "ok", "elapsed_seconds": 0.01}
        if self.entry:
            self.last_call.update(model_label=self.entry["deployment"], api_type=self.entry["api_type"])
            for option in ("max_output_tokens", "timeout"):
                if option in self.entry:
                    self.last_call[option] = self.entry[option]
        if ctx.get("connection_test"):
            return self._connection_test(ctx)
        reply = getattr(self, "_" + role)(ctx)
        return answer_for(reply, system, PANTRY_PLANS) if role == "analysis" else reply

    def _connection_test(self, ctx):
        """The Settings model test: a served identifier echoes the value; any other is refused, as a runner would."""
        if self.entry["deployment"] not in self.SERVED:
            self.last_call["category"] = "model_unavailable"
            raise Stop(f"The scripted runner does not serve model identifier {self.entry['deployment']}",
                       category="model_unavailable")
        self.last_call["provider_model"] = self.entry["deployment"] + "-2026-11"
        return {"reply": ctx["reply_with"]}

    # ------------------------------------------------------------------ routing and questions
    @staticmethod
    def _intake(ctx):
        message = ctx["message"].strip()
        lowered = message.lower()
        number = re.search(r"\b(?:recommendation|option)\s*#?\s*(\d)\b", lowered)
        if number and ctx["recommendation_count"]:
            return {"action": "followup", "target": ctx["selected_name"], "recommendation": int(number.group(1))}
        if lowered.startswith("continue with") and ctx.get("previous_change"):
            return {"action": "revise", "target": ctx["selected_name"]}
        if any(lowered == text.lower() for text in CHANGES.values()):
            return {"action": "change", "target": ctx["selected_name"]}
        if message == REVIEW:
            return {"action": "analysis", "guidance": ["methodology-review"]}
        return {"action": "analysis"}

    @staticmethod
    def _analysis(ctx):
        common = dict(tradeoffs=[], open_questions=[], verification="Read the cited files.")
        if ctx.get("candidate_patch_paths") and not ctx.get("patch_requires_read"):
            paths = ctx["candidate_patch_paths"]
            return dict(common, summary=f"The reviewed candidate changes {len(paths)} file(s): {', '.join(paths)}.",
                        findings=[{"claim": f"The candidate diff changes {paths[0]}.", "evidence": [paths[0]],
                                   "qualification": "Read from the candidate diff. No tests ran for this answer."}],
                        recommendation="Open Changes in the details panel for the full diff.")
        paths = ctx["repository"]["paths"]
        pantry = "pantry/recipes.py" in paths
        if not ctx["observations"]:
            return read("pantry/recipes.py", "pantry/shopping.py") if pantry and ctx["request"] in (ASK, EXPLAIN, REVIEW) else read("README.md")
        if pantry and ctx["request"] == REVIEW:
            return dict(
                summary="Scaling from one servings number is sound for amounts that divide. The main weakness is that "
                        "nothing shows whether scaled amounts reach the shopping list.",
                findings=[
                    {"claim": "Observed: A recipe stores one servings number beside its ingredient amounts.",
                     "evidence": ["pantry/recipes.py"], "qualification": "Read in the Recipe class.", "basis": "observed"},
                    {"claim": "Inferred: The shopping list would use unscaled amounts, because it reads stored recipes.",
                     "evidence": ["pantry/shopping.py"], "qualification": "Does not hold if scaling replaces the stored recipe.",
                     "basis": "inferred"},
                    {"claim": "Assumed: Every household cooks a recipe for the servings it stores.",
                     "evidence": ["pantry/recipes.py"], "qualification": "If not, every amount is off by the same factor.",
                     "basis": "assumed"}],
                # A guided review records the findings behind each option, in option order.
                support=[[2, 3], [1, 2], []],
                recommendation=EXPERIMENT,
                alternatives=[SCALE,
                              "Clarify whether a scaled recipe should be saved or only shown."],
                tradeoffs=["It delays any change until the plans are compared.",
                           "It touches more files but gives the app one way to scale.",
                           "It needs a decision from whoever plans the week."],
                open_questions=["Experiment 1: Does scaling change what the shopping list needs? Compare stored and "
                                "scaled amounts on the same week of saved plans.",
                                "Obtain a month of saved plans: they are not in the repository.",
                                "Should scaled amounts be rounded to practical measures?"],
                verification="Run Experiment 1 first.")
        if ctx.get("follow_up"):
            return dict(common, summary="A plan for what the earlier answer proposed. Nothing was run and no file changed.",
                        findings=[{"claim": "Observed: The project README describes a fictional demo project.",
                                   "evidence": ["README.md"], "qualification": "Scripted reply, not an analysis."}],
                        recommendation="Agree which week of saved plans to compare before anything else.")
        if pantry and ctx["request"] in (ASK, EXPLAIN):
            return dict(
                summary="A recipe stores one servings number and a list of ingredient amounts. Scaling means "
                        "multiplying every amount by new servings over old servings. The real choice is where "
                        "that happens and what the rest of the app sees.",
                findings=[
                    {"claim": "Ingredient amounts are plain numbers stored next to a servings value.",
                     "evidence": ["pantry/recipes.py"], "qualification": "Read from the Recipe class; no tests ran."},
                    {"claim": "The shopping list reads amounts straight from stored recipes.",
                     "evidence": ["pantry/shopping.py"], "qualification": "Observed in build_list()."},
                    {"claim": "Nothing rounds amounts to practical measures.", "evidence": ["pantry/recipes.py"],
                     "qualification": "Absence of rounding code. The product intent is not recorded."}],
                recommendation="Scale only when showing a recipe, leaving stored recipes alone.",
                alternatives=[SCALE,
                              "Store a scale factor on each day of the plan and apply it when the shopping "
                              "list is built."],
                tradeoffs=["Option 1 is smallest, but the shopping list will not see scaled amounts.",
                           "Option 2 touches more files but gives the app one way to scale.",
                           "Option 3 keeps recipes untouched but spreads the factor across the plan."],
                open_questions=["Should scaled amounts be rounded to practical measures, such as 1.5 eggs?"],
                verification="Tests that scale up, scale down and leave the original recipe unchanged.")
        return dict(common, summary="This is the scripted demo model. It answers only the scenarios listed in "
                                    "example/dashboard/README.md, so it has no real answer to this question.",
                    findings=[{"claim": "The project README describes a fictional demo project.",
                               "evidence": ["README.md"], "qualification": "Scripted reply, not an analysis."}],
                    recommendation="Use one of the scripted requests from the demo README.")

    # ------------------------------------------------------------------ changes
    def _plan(self, ctx):
        key = scenario(ctx)
        if key == "export":
            retry = (datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat(timespec="seconds")
            self.last_call = {"role": "plan", "category": "rate_limit", "retry_at": retry}
            raise Stop("Provider rate limit (scripted)", category="rate_limit")
        reads = {"scaling": ["pantry/recipes.py"], "repeats": ["pantry/planner.py"], "crash": ["pantry/recipes.py"],
                 "mockups": ["README.md"], "cards": ["pantry/recipes.py"],
                 "refactor": ["reading_room/catalogue.py"]}.get(key, ["README.md"])
        if not ctx["observations"]:
            return read(*reads)
        if key is None:
            return {"no_change": "The scripted demo model implements only the scenarios in example/dashboard/README.md."}
        if key == "repeats" and not ctx["answers"]:
            return {"question": "Should leftovers count as a repeat? For example, if Monday is chili, "
                                "can Tuesday be chili burritos?"}
        plans = {
            "scaling": ("Add scale_recipe() returning a scaled copy of a recipe.",
                        ["Add scale_recipe() in pantry/scaling.py.", "Test scaling up, down and the original."],
                        ["pantry/scaling.py", "tests/test_scaling.py"]),
            "repeats": ("Pick recipes without replacement so each appears at most once a week.",
                        ["Shuffle the recipes instead of choosing each day.", "Refuse a week with too few recipes.",
                         "Test that a week has no repeated dinner."], ["pantry/planner.py", "tests/test_no_repeats.py"]),
            "crash": ("Use the whole recipe when servings is missing.",
                      ["Guard the per-serving division.", "Add a regression test."],
                      ["pantry/recipes.py", "tests/test_servings.py"]),
            "mockups": ("Add three standalone HTML mockups of the recipe card.",
                        ["Write three self-contained layouts with fictional sample data.", "Leave application code alone."],
                        ["design/recipe-card/a-classic.html", "design/recipe-card/b-compact.html",
                         "design/recipe-card/c-detail.html"]),
            "cards": ("Render recipe cards as compact rows with a prep-time pill, following mockup B.",
                      ["Add card_row().", "Test a row with and without a prep time."],
                      ["pantry/cards.py", "tests/test_cards.py"]),
            "refactor": ("Move the search functions into reading_room/search.py unchanged.",
                         ["Create search.py with the two functions.", "Import them from catalogue.py."],
                         ["reading_room/search.py", "reading_room/catalogue.py"]),
        }
        summary, steps, paths = plans[key]
        return {"summary": summary, "steps": steps, "paths": paths, "checks": []}

    @staticmethod
    def _implement(ctx):
        key = scenario(ctx)
        reads = {"crash": ["pantry/recipes.py", "tests/test_servings.py"], "repeats": ["pantry/planner.py"],
                 "refactor": ["reading_room/catalogue.py"]}.get(key, ["pantry/recipes.py" if key != "mockups" else "README.md"])
        if not ctx["observations"]:
            return read(*reads)
        texts = {item["path"]: item.get("text") for page in ctx["observations"] for item in page["reads"]}
        if key == "scaling":
            return {"summary": "Add scale_recipe and its tests",
                    "edits": [create("pantry/scaling.py", SCALING), create("tests/test_scaling.py", SCALING_TESTS)]}
        if key == "repeats":
            return {"summary": "Pick distinct dinners for the week",
                    "edits": [{"path": "pantry/planner.py", "old": PLANNER_OLD, "new": PLANNER_NEW},
                              create("tests/test_no_repeats.py", REPEAT_TESTS)]}
        if key == "mockups":
            return {"summary": "Add three recipe card mockups", "edits": [
                create(f"design/recipe-card/{name}", (HERE / "mockups" / name).read_text(encoding="utf-8"))
                for name in ("a-classic.html", "b-compact.html", "c-detail.html")]}
        if key == "cards":
            return {"summary": "Render recipe cards as compact rows",
                    "edits": [create("pantry/cards.py", CARDS), create("tests/test_cards.py", CARD_TESTS)]}
        if key == "refactor":
            return {"summary": "Move search into reading_room/search.py", "edits": [
                create("reading_room/search.py", SEARCH),
                {"path": "reading_room/catalogue.py", "old": CATALOGUE_OLD,
                 "new": "from .search import search_authors, search_titles  # noqa: F401"}]}
        if key == "crash":
            recipes, tests = texts.get("pantry/recipes.py") or "", texts.get("tests/test_servings.py")
            if "servings is None" not in recipes and "if not recipe.servings" not in recipes:
                return {"summary": "Return the whole recipe when servings is None", "edits": [
                    {"path": "pantry/recipes.py", "old": DIVIDE,
                     "new": "    if recipe.servings is None:\n        return [dict(item) for item in recipe.ingredients]\n" + DIVIDE},
                    create("tests/test_servings.py", SERVINGS_TESTS)]}
            if "servings is None" in recipes:
                return {"summary": "Treat zero like a missing servings value", "edits": [
                    {"path": "pantry/recipes.py", "old": "if recipe.servings is None:", "new": "if not recipe.servings:"},
                    {"path": "tests/test_servings.py", "old": "        per_serving(recipe(None))\n",
                     "new": "        per_serving(recipe(None))\n\n    def test_zero_servings_does_not_crash(self):\n"
                            "        per_serving(recipe(0))\n"}]}
            if tests and "assertEqual" not in tests:
                return {"summary": "Assert the returned ingredients for missing and zero servings", "edits": [
                    {"path": "tests/test_servings.py",
                     "old": "    def test_missing_servings_does_not_crash(self):\n        per_serving(recipe(None))\n",
                     "new": "    def test_missing_servings_uses_whole_recipe(self):\n"
                            "        self.assertEqual(per_serving(recipe(None)), recipe(None).ingredients)\n"},
                    {"path": "tests/test_servings.py",
                     "old": "    def test_zero_servings_does_not_crash(self):\n        per_serving(recipe(0))\n",
                     "new": "    def test_zero_servings_uses_whole_recipe(self):\n"
                            "        self.assertEqual(per_serving(recipe(0)), recipe(0).ingredients)\n"}]}
        return {"summary": "No scripted edit for this request", "edits": []}

    @staticmethod
    def _review(ctx):
        key, diff, prior = scenario(ctx), ctx["diff"], ctx.get("blocking_findings") or []
        reply = {"verdict": "pass", "summary": NOTES.get(key, "The change matches the request and its tests."),
                 "findings": []}
        if key == "crash" and "+    if recipe.servings is None:" in diff:
            reply = {"verdict": "block", "summary": "The fix handles a missing value but not zero, and the test would not notice.",
                     "findings": [
                         {"path": "pantry/recipes.py", "issue": "per_serving() still divides by servings when it is 0, "
                                                                "so a recipe saved with servings 0 raises ZeroDivisionError."},
                         {"path": "tests/test_servings.py", "issue": "The new test only passes None. It would still pass "
                                                                     "if the zero case crashed."}]}
        elif key == "crash" and "assertEqual" not in diff:
            reply = {"verdict": "block", "summary": "Zero is handled now, but the new tests only check that nothing is raised.",
                     "findings": [{"path": "tests/test_servings.py",
                                   "issue": "The new tests assert no exception is raised but not what is returned, "
                                            "so returning an empty list would pass."}]}
        if prior:
            reply["assessments"] = [{"id": item["id"], "resolved": True,
                                     "evidence": "The current candidate's diff addresses this finding."} for item in prior]
        if ctx.get("test_comparisons"):
            reply["test_assessments"] = [dict(row, relation="desired_behavior",
                                              evidence="The assertion checks the requested behavior.")
                                         for row in ctx["test_comparisons"]]
        reply.update(selection_account(ctx))
        return reply

    @staticmethod
    def _weekly(ctx):
        return {"summary": "The scripted demo has no weekly review.", "findings": []}
