"""Settings without Streamlit: appearance, projects, models and how every write is made.

Fictional projects and models only. The dashboard fixture's model is a scripted test double; Git,
checks and records are real. Project edits that affect conversations are in test_project_identity.
"""
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

from example.dashboard import fixture, scripted
from rockflow import capacity, configure
from rockflow.core import Settings, Stop, load, save
from rockflow.dashboard import theme, view as V
from rockflow.git import GitRepo
from rockflow.workspace import AUTOMATIC, RUNNER, Workspace

ROOT = Path(__file__).resolve().parents[1]
DASHBOARD = ROOT / "rockflow" / "dashboard"


def git_repo(path, files, branch="main"):
    for name, text in files.items():
        (path / name).parent.mkdir(parents=True, exist_ok=True)
        (path / name).write_text(text, encoding="utf-8")
    repo = GitRepo(path)
    repo.init(branch)
    repo.git("config", "user.name", "Fictional")
    repo.git("config", "user.email", "fictional@example.invalid")
    repo.git("add", ".")
    repo.git("commit", "-m", "Fictional start")
    return repo


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.home = fixture.create(self.root / "demo")
        self.ws = Workspace(self.home)
        scripted.LOG.clear()

    def seed_tracker(self, files=None):
        """A fourth fictional application with a unittest suite."""
        app = self.root / "seed-tracker"
        app.mkdir()
        files = files or {"README.md": "A fictional seed tracker.\n", "seeds/__init__.py": "",
                          "seeds/store.py": "def count(rows):\n    return len(rows)\n",
                          "tests/__init__.py": "",
                          "tests/test_store.py": "import unittest\nfrom seeds.store import count\n\n\n"
                                                 "class Count(unittest.TestCase):\n    def test_count(self):\n"
                                                 "        self.assertEqual(count([1, 2]), 2)\n"}
        return git_repo(app, files)

    def form(self, **values):
        return dict({"repo": str(self.root / "seed-tracker"), "name": "Seed tracker", "base": "", "read": "",
                     "write": "", "checks": "detect", "connection": "project:pantry-planner", "python": ""}, **values)

    def backups(self, name):
        folder = self.home / "backups"
        return sorted(p for p in folder.iterdir() if p.name.startswith(name + ".")) if folder.is_dir() else []


class AppearanceTests(Base):
    def test_the_default_is_the_native_theme_and_every_preset_and_accent_loads(self):
        native = theme.palette()
        self.assertEqual((native["paper"], native["topbar"], native["accent"]), ("#0b2a45", "#071e33", "#ffb083"))
        self.assertEqual((native["paper"], native["paper2"], native["ink"], native["rule"], native["accent"]),
                         (theme.THEME["backgroundColor"], theme.THEME["secondaryBackgroundColor"],
                          theme.THEME["textColor"], theme.THEME["borderColor"], theme.THEME["primaryColor"]))
        self.assertEqual([p["label"] for p in theme.PRESETS.values()][:5], ["RockFlow", "Light", "Dark", "Grey", "Red background"])
        self.assertGreaterEqual(sum(not p["dark"] for p in theme.PRESETS.values()), 10)
        self.assertGreaterEqual(sum(p["dark"] for p in theme.PRESETS.values()), 10)
        self.assertGreaterEqual(len(theme.ACCENTS), 16)
        for choices in (theme.PRESETS, theme.ACCENTS):
            self.assertEqual(len({c["label"] for c in choices.values()}), len(choices))
        used = set()
        for sheet in ("style.css", "appearance.css"):
            used |= set(re.findall(r"var\(--rf-([a-z0-9-]+)", (DASHBOARD / sheet).read_text(encoding="utf-8")))
        for preset in theme.PRESETS:
            for accent in theme.ACCENTS:
                block = theme.css_variables(preset, accent)
                defined = set(re.findall(r"--rf-([a-z0-9-]+):", block))
                self.assertLessEqual(used, defined, (preset, accent))

    def test_colors_are_defined_once_and_settings_need_no_streamlit(self):
        for sheet in ("style.css", "appearance.css"):
            text = (DASHBOARD / sheet).read_text(encoding="utf-8")
            self.assertEqual(re.findall(r"#[0-9a-fA-F]{3,8}\b", text), [], sheet)  # Colors live in theme.py.
            self.assertNotIn("st-emotion-cache", text)  # No generated class names.
        code = ("import sys, rockflow.configure, rockflow.dashboard.theme;"
                "sys.exit(1 if 'streamlit' in sys.modules else 0)")
        result = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_text_controls_and_focus_stay_readable_in_every_preset(self):
        own = ["#000000", "#ffffff", "#808080", "#767676", "#ff0000", "#00ff00", "#0000ff", "#ffff00", "#7f3f00", "#3a7d44"]
        for preset in list(theme.PRESETS) + own:  # Also colors a person picks, whatever they are.
            for accent in list(theme.ACCENTS) + own:
                with self.subTest(preset=preset, accent=accent):
                    colors = theme.palette(preset, accent)
                    for background in ("paper", "paper2", "surface"):
                        self.assertGreaterEqual(theme.contrast(colors["ink"], colors[background]), 7)
                        self.assertGreaterEqual(theme.contrast(colors["ink2"], colors[background]), 4.5)
                    self.assertGreaterEqual(theme.contrast(colors["ink"], colors["topbar"]), 7)
                    self.assertGreaterEqual(theme.contrast(colors["ink3"], colors["topbar"]), 4.5)
                    self.assertGreaterEqual(theme.contrast(colors["ink2"], colors["accent_wash"]), 4.5)  # Answers, own messages.
                    self.assertGreaterEqual(theme.contrast(colors["on_accent"], colors["accent"]), 4.5)
                    self.assertGreaterEqual(theme.contrast(colors["accent"], colors["paper"]), 4.5)  # Links, focus.
                    self.assertGreaterEqual(theme.contrast(colors["accent"], colors["surface"]), 4.5)
                    for status in ("ok", "warn", "stop"):
                        self.assertGreaterEqual(theme.contrast(colors[status], colors["surface"]), 4.5)
                    for background in ("paper", "paper2", "surface"):  # Muted labels and helper text too.
                        self.assertGreaterEqual(theme.contrast(colors["ink3"], colors[background]), 4.5)
                    self.assertGreater(theme.contrast(colors["ink2"], colors["paper"]),
                                       theme.contrast(colors["ink3"], colors["paper"]))  # Still the quieter tone.

    def test_a_color_of_ones_own_is_saved_and_anything_else_is_refused(self):
        configure.save_appearance(self.home, "#123456", "#ABCDEF")
        self.assertEqual(configure.appearance(self.home), {"preset": "#123456", "accent": "#abcdef", "error": None})
        self.assertEqual(theme.palette("#123456", "#abcdef")["paper"], "#123456")  # Used as picked when it can be read.
        for wrong in ("#12345", "123456", "#12345g", "#1234567", "#123456; }", "", None, 3):
            for choice in ((wrong, "teal"), ("light", wrong)):
                with self.subTest(choice=choice), self.assertRaises(configure.Invalid):
                    configure.save_appearance(self.home, *choice)
        self.assertEqual(configure.appearance(self.home)["preset"], "#123456")

    def test_a_text_color_of_ones_own_reaches_every_shade_of_text_and_stays_readable(self):
        soft = "#b4bec8"
        self.assertEqual(theme.palette("rockflow", "apricot", soft)["ink"], soft)  # A soft gray is used as picked.
        self.assertLess(theme.contrast(soft, theme.PRESETS["rockflow"]["paper"]),
                        theme.contrast(theme.PRESETS["rockflow"]["ink"], theme.PRESETS["rockflow"]["paper"]))
        for preset in list(theme.PRESETS) + ["#000000", "#ffffff", "#808080", "#ff0000", "#3a7d44"]:
            plain = theme.palette(preset, "teal")
            self.assertEqual(theme.palette(preset, "teal", None), plain)
            for picked in (soft, "#000000", "#ffffff", "#808080", "#ff0000", "#0000ff", "#ffff00", plain["paper"], plain["surface"]):
                with self.subTest(preset=preset, text=picked):
                    colors = theme.palette(preset, "teal", picked)
                    for name in ("ink", "ink2", "ink3"):
                        for background in ("paper", "paper2", "surface", "topbar"):
                            self.assertGreaterEqual(theme.contrast(colors[name], colors[background]), 4.5, (name, background))
                    for background in ("add", "del"):
                        self.assertGreaterEqual(theme.contrast(colors["ink"], colors[background]), 4.5, background)
                    self.assertGreaterEqual(theme.contrast(colors["ink2"], colors["accent_wash"]), 4.5)
                    loud, middle, quiet = (theme.contrast(colors[name], colors["paper"]) for name in ("ink", "ink2", "ink3"))
                    self.assertGreaterEqual(loud, middle)
                    self.assertGreaterEqual(middle, quiet)
                    # Pages, lines and what a color means stay as they are.
                    self.assertEqual({key for key in plain if colors[key] != plain[key]} - {"ink", "ink2", "ink3", "accent_wash"}, set())

    def test_a_text_color_is_kept_until_it_is_taken_back(self):
        configure.save_appearance(self.home, "dark", "teal", "#B4BEC8")
        self.assertEqual(configure.appearance(Workspace(self.home).home), {"preset": "dark", "accent": "teal", "text": "#b4bec8", "error": None})
        for wrong in ("#12345", "123456", "#123456; }", "", 3, "teal"):
            with self.subTest(wrong), self.assertRaises(configure.Invalid):
                configure.save_appearance(self.home, "dark", "teal", wrong)
            (self.home / "wrong").mkdir(exist_ok=True)
            save(self.home / "wrong/appearance.json", {"preset": "dark", "accent": "teal", "text": wrong})
            self.assertIn("could not be used", configure.appearance(self.home / "wrong")["error"])
        configure.save_appearance(self.home, "dark", "teal")
        self.assertEqual(load(self.home / "appearance.json"), {"preset": "dark", "accent": "teal"})

    def test_choice_persists_across_restarts_and_never_touches_streamlit_config(self):
        self.assertEqual(configure.appearance(self.home), {"preset": "rockflow", "accent": "apricot", "error": None})
        user_home = self.root / "user-home"
        user_home.mkdir()
        checkout_config = (ROOT / ".streamlit" / "config.toml").read_bytes()
        with patch.dict(os.environ, {"HOME": str(user_home)}):
            configure.save_appearance(self.home, "red", "amber")
            configure.save_appearance(self.home, "dark", "red")
        self.assertFalse((user_home / ".streamlit").exists())
        self.assertEqual((ROOT / ".streamlit" / "config.toml").read_bytes(), checkout_config)
        restarted = Workspace(self.home)  # A new dashboard process reads the same home.
        self.assertEqual(configure.appearance(restarted.home), {"preset": "dark", "accent": "red", "error": None})
        self.assertEqual(load(self.home / "appearance.json"), {"preset": "dark", "accent": "red"})
        self.assertEqual(len(self.backups("appearance.json")), 1)  # The first save had nothing to back up.
        with self.assertRaises(configure.Invalid) as caught:
            configure.save_appearance(self.home, "neon", "glow")
        self.assertEqual(len(caught.exception.problems), 2)
        save(self.home / "appearance.json", {"preset": "neon", "accent": "teal"})
        fallback = configure.appearance(self.home)
        self.assertEqual((fallback["preset"], fallback["accent"]), ("rockflow", "apricot"))
        self.assertIn("could not be used", fallback["error"])


class ProjectTests(Base):
    def test_register_detects_unittest_checks_and_previews_exactly_what_is_saved(self):
        repo = self.seed_tracker()
        head = repo.head("main")
        checked = configure.check_project(self.ws, self.form())
        self.assertEqual(checked["problems"], [])
        rows = dict(checked["preview"])
        self.assertEqual(set(rows), {"Name", "Repository", "Base branch", "Read and write scope", "Checks", "Test discovery",
                                     "Time limit", "Regression coverage",
                                     "Model connection", "Configuration", "Run records"})
        self.assertIn("main at " + head[:12], rows["Base branch"])
        self.assertIn("-m unittest discover -v -b -s tests (detected: 1 of 1 test file(s) use unittest)", rows["Checks"])
        self.assertFalse(Path(rows["Configuration"]).exists())  # Previewing writes nothing.
        message = configure.register_project(self.ws, self.form())
        self.assertEqual(message, "Registered Seed tracker. It is now in the project list.")
        entry = self.ws.project("seed-tracker")
        self.assertEqual((entry["name"], entry["base"], entry["error"]), ("Seed tracker", "main", None))
        config = Path(rows["Configuration"])
        self.assertEqual(load(config), checked["raw"])
        self.assertEqual(stat.S_IMODE(config.stat().st_mode), 0o600)
        self.assertEqual(Path(load(config)["storage"]), Path(rows["Run records"]))
        settings = Settings.parse(load(config), config.parent)
        self.assertEqual(settings.checks[0].argv[1:], ("-m", "unittest", "discover", "-v", "-b", "-s", "tests"))
        self.assertEqual(settings.checks[0].protected_paths, ("tests/__init__.py", "tests/test_store.py"))
        self.assertEqual((repo.head("main"), repo.output("status", "--porcelain")), (head, ""))  # Repo untouched.
        conversation = self.ws.create_conversation("seed-tracker")["id"]
        self.ws.send(conversation, "What does count do?")  # The scripted model answers anything as analysis.
        self.assertEqual(self.ws.view(conversation)["turns"][-1]["status"]["key"], "answered")

    def test_every_problem_is_reported_together_and_nothing_is_written(self):
        self.seed_tracker()
        projects = (self.home / "projects.json").read_bytes()
        checked = configure.check_project(self.ws, self.form(
            name="", base="trunk", write="../outside", checks="manual", command="no-such-tool --run",
            connection="file", connection_file=str(self.root / "missing.json"), python=str(self.root / "nope")))
        problems = "\n".join(checked["problems"])
        for expected in ("Name the project.", "Model connection", "missing.json could not be read",
                         "Python for the checks", "is not an executable interpreter", "Repository",
                         "no-such-tool was not found"):
            self.assertIn(expected, problems)
        self.assertGreaterEqual(len(checked["problems"]), 5)
        with self.assertRaises(configure.Invalid):
            configure.register_project(self.ws, self.form(name="", checks="manual", command=""))
        self.assertEqual((self.home / "projects.json").read_bytes(), projects)
        self.assertFalse((self.home / "projects").exists())

    def test_inconclusive_detection_invents_no_command(self):
        self.seed_tracker({"seeds.py": "def count(rows):\n    return len(rows)\n",
                           "test_seeds.py": "def test_count():\n    assert True\n"})
        checked = configure.check_project(self.ws, self.form())
        self.assertEqual(len(checked["problems"]), 1)
        self.assertIn("none uses unittest and pytest is not configured", checked["problems"][0])
        self.assertIn("enter the command that runs the tests", checked["problems"][0])
        manual = configure.check_project(self.ws, self.form(checks="manual", command="{python} -m pytest -q"))
        self.assertEqual(manual["problems"], [])
        self.assertEqual(manual["raw"]["checks"][0]["argv"], [sys.executable, "-m", "pytest", "-q"])
        reused = configure.check_project(self.ws, self.form(checks="reuse", reuse="reading-room"))
        source = load(self.ws.project("reading-room")["config"])["checks"]
        self.assertEqual(source[0]["argv"][0], "{python}")  # The fixture's reusable check names no interpreter.
        self.assertEqual(reused["raw"]["checks"], [dict(source[0], argv=[sys.executable, *source[0]["argv"][1:]])])
        self.assertIn("reused from reading-room", dict(reused["preview"])["Checks"])

    def test_pytest_configuration_is_detected(self):
        self.seed_tracker({"seeds.py": "X = 1\n", "pyproject.toml": "[tool.pytest.ini_options]\naddopts = \"-q\"\n",
                           "tests/test_seeds.py": "def test_x():\n    assert True\n"})
        checked = configure.check_project(self.ws, self.form())
        self.assertEqual(checked["problems"], [])
        self.assertEqual(checked["raw"]["checks"][0]["argv"][1:], ["-m", "pytest"])

    def test_the_same_repository_cannot_be_registered_twice(self):
        checked = configure.check_project(self.ws, self.form(repo=str(self.root / "demo" / "pantry-planner")))
        self.assertIn("already registered as pantry-planner", "\n".join(checked["problems"]))

    def test_edit_previews_changes_backs_up_and_keeps_the_identity(self):
        config = Path(self.ws.project("reading-room")["config"])
        original = config.read_bytes()
        form = dict(configure.edit_form(self.ws, "reading-room"), name="Reading room", checks="manual",
                    command="{python} -m unittest discover -s tests -v")
        preview = configure.check_edit(self.ws, "reading-room", form)
        self.assertEqual([change[0] for change in preview["changes"]], ["Name", "Checks"])
        self.assertEqual(config.read_bytes(), original)
        self.assertIn("checks is now regression", configure.save_edit(self.ws, "reading-room", form))
        backup, = self.backups("reading-room.json")
        self.assertEqual(backup.read_bytes(), original)
        self.assertEqual(load(config)["checks"][0]["argv"][-1], "-v")
        self.assertEqual(self.ws.project("reading-room")["name"], "Reading room")
        nothing = configure.check_edit(self.ws, "reading-room", configure.edit_form(self.ws, "reading-room"))
        self.assertEqual(nothing["problems"], ["Nothing has changed."])
        bad = configure.check_edit(self.ws, "reading-room", dict(configure.edit_form(self.ws, "reading-room"),
                                                                 name="", base="no-such-branch"))
        self.assertEqual(len(bad["problems"]), 2)

    def test_existing_cli_registrations_keep_working(self):
        """A config written by `rockflow register`, listed by absolute path, is edited in place with a backup."""
        repo = self.seed_tracker()
        trusted = self.root / "trusted"
        trusted.mkdir()
        save(trusted / "adapter.json", {"adapter": "example.dashboard.scripted:PantryModel"})
        config = trusted / "seed-tracker.json"
        env = dict(os.environ, PYTHONPATH=str(ROOT))
        result = subprocess.run([sys.executable, "-m", "rockflow", "--config", str(config), "register",
                                 str(repo.root), "--model-config", str(trusted / "adapter.json")],
                                cwd=ROOT, env=env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        entries = load(self.home / "projects.json")
        entries["projects"].append({"id": "seed-tracker", "config": str(config)})
        save(self.home / "projects.json", entries)
        self.assertEqual(self.ws.project("seed-tracker")["error"], None)
        configure.save_edit(self.ws, "seed-tracker", dict(configure.edit_form(self.ws, "seed-tracker"),
                                                          name="Seeds"))
        self.assertEqual(load(self.home / "projects.json")["projects"][-1],
                         {"id": "seed-tracker", "config": str(config), "name": "Seeds"})
        self.assertEqual(self.backups("seed-tracker.json"), [])  # A name lives in the dashboard's list only.
        configure.save_edit(self.ws, "seed-tracker", dict(configure.edit_form(self.ws, "seed-tracker"),
                                                          checks="manual", command="{python} -m unittest -v"))
        self.assertEqual(len(self.backups("seed-tracker.json")), 1)
        self.assertEqual(sorted(p.name for p in trusted.iterdir()), ["adapter.json", "seed-tracker.json",
                                                                     "seed-tracker.json.runs"])
        talk = subprocess.run([sys.executable, "-m", "rockflow", "--session", str(self.root / "chat"), "--config",
                               str(config), "talk", "What does count do?"], cwd=ROOT, env=env, capture_output=True,
                              text=True)
        self.assertEqual(talk.returncode, 0, talk.stdout + talk.stderr)

    def test_unregister_keeps_everything_and_registering_again_restores_the_history(self):
        conversation = self.ws.create_conversation("pantry-planner")["id"]
        pending = self.ws.send(conversation, scripted.MOCKUPS)
        self.ws.send(conversation, f"Run reviewed tests {pending['id']} {pending['test_review_tree']}")
        run = self.ws.view(conversation)["turns"][-1]["run"]
        entry = self.ws.project("pantry-planner")
        repo = GitRepo(entry["repo"])
        engine = self.ws.engine("pantry-planner")
        from rockflow.memory import notes_path
        notes = notes_path(engine).read_bytes()
        tree = sorted(str(p.relative_to(self.root)) for p in self.root.rglob("*") if ".git" not in p.parts)
        refs = repo.output("for-each-ref")
        summary = configure.unregister_summary(self.ws, "pantry-planner")
        self.assertEqual((summary["conversations"], summary["runs"], summary["branches"]), (1, 1, 1))
        message = configure.unregister_project(self.ws, "pantry-planner")
        self.assertIn("left as they were", message)
        self.assertEqual([p["id"] for p in self.ws.projects()], ["reading-room"])
        kept = sorted(str(p.relative_to(self.root)) for p in self.root.rglob("*") if ".git" not in p.parts)
        self.assertLessEqual(set(tree), set(kept))  # Nothing was deleted: only the list and a backup changed.
        self.assertEqual(sorted(set(kept) - set(tree)), sorted(str(p.relative_to(self.root)) for p in
                                                               [self.home / "unregistered.json", self.home / "backups",
                                                                *self.backups("projects.json")]))
        self.assertEqual((repo.output("for-each-ref"), notes_path(engine).read_bytes()), (refs, notes))
        self.assertEqual(self.ws.conversation(conversation)["project"], "pantry-planner")
        again = configure.check_project(self.ws, self.form(repo=str(entry["repo"]), name="Pantry again",
                                                           connection="project:reading-room"))
        self.assertIn("Register it again from Unregistered projects", "\n".join(again["problems"]))
        self.assertIn("again, with its conversations", configure.restore_project(self.ws, "pantry-planner"))
        self.assertEqual(configure.unregistered(self.ws), [])
        self.assertEqual(self.ws.view(conversation)["turns"][-1]["run"]["commit"], run["commit"])
        self.assertTrue(self.ws.acceptance("pantry-planner", run["id"])["eligible"])

    def test_new_ids_never_reuse_an_earlier_projects_history(self):
        configure.unregister_project(self.ws, "reading-room")
        app = self.root / "demo" / "reading-room"
        shutil.copytree(app, self.root / "reading-room-copy")
        checked = configure.check_project(self.ws, self.form(repo=str(self.root / "reading-room-copy"),
                                                             name="reading-room"))
        self.assertEqual((checked["problems"], checked["id"]), ([], "reading-room-2"))


class ModelTests(Base):
    def models(self):
        return load(self.home / "models.json")

    def test_add_edit_remove_default_and_automatic(self):
        added = configure.save_model(self.ws, {"name": "Birch Next", "identifier": "birch-std-r5",
                                               "api_type": "dialogue-v2", "max_output_tokens": "32000"})
        self.assertEqual(added, "Added Birch Next. It is now offered in the composer.")
        self.assertEqual(self.models()["models"][-1], {"name": "Birch Next", "api_type": "dialogue-v2",
                                                       "deployment": "birch-std-r5", "max_output_tokens": 32000})
        self.assertIn("Birch Next", self.ws.model_options()[0])
        configure.save_model(self.ws, {"name": "Birch Mini 2", "identifier": "birch-mini-r3",
                                       "api_type": "dialogue-v1"}, original="Birch Mini")
        self.assertEqual(self.models()["automatic"], {"questions": "Birch Mini 2", "changes": "Birch"})
        with self.assertRaises(configure.Invalid) as caught:
            configure.remove_model(self.ws, "Birch Mini 2")
        self.assertIn("Automatic uses Birch Mini 2 for questions", caught.exception.problems[0])
        configure.set_reviewer(self.ws, "Birch Next")
        self.assertEqual(self.ws.model_choice("Birch")["reviewer"]["deployment"], "birch-std-r5")
        self.assertEqual(self.ws.model_choice(AUTOMATIC)["reviewer"]["name"], "Birch Next")
        configure.save_model(self.ws, {"name": "Birch Next", "identifier": "birch-std-r5", "api_type": "dialogue-v2"}, original="Birch Next")
        with self.assertRaises(configure.Invalid) as caught:
            configure.remove_model(self.ws, "Birch Next")
        self.assertIn("Birch Next reviews changes", caught.exception.problems[0])
        configure.set_reviewer(self.ws, None)
        self.assertNotIn("reviewer", {**self.models(), **self.ws.model_choice("Birch")})
        configure.set_automatic(self.ws, "Birch Next", "Birch Large")
        self.assertEqual(self.ws.model_choice(AUTOMATIC)["changes"]["deployment"], "birch-xl-r4")
        configure.set_default(self.ws, "Birch Next")
        self.assertEqual(self.ws.model_options(), ([AUTOMATIC, "Birch", "Birch Large", "Birch Mini 2", "Birch Next"], 4))
        self.assertEqual(Workspace(self.home).model_options()[1], 4)  # Persisted for a new dashboard process.
        self.assertIn("Removed Birch Mini 2", configure.remove_model(self.ws, "Birch Mini 2"))
        with self.assertRaises(configure.Invalid):
            configure.set_automatic(self.ws, "Birch", None)
        configure.set_automatic(self.ws, None, None)
        self.assertNotIn("automatic", self.models())
        self.assertIsNone(self.ws.model_choice(AUTOMATIC))  # The projects' own models, as before.

    def test_duplicate_invalid_and_unsupported_entries_are_rejected_together(self):
        before = (self.home / "models.json").read_bytes()
        checked = configure.check_model(self.ws, {"name": "birch", "identifier": "birch-std-r4",
                                                  "api_type": "dialogue-v2", "max_output_tokens": "x",
                                                  "timeout": "5000"})
        self.assertEqual(checked["problems"], [
            "A model named birch already exists.", "Another model already uses birch-std-r4 with API type dialogue-v2.",
            "The output capacity override must be a whole number of at least 1, or empty.",
            "The timeout override must be from 1 to 900 for this model connection. (pantry-planner and reading-room)"])
        self.assertIn("Choose an API type the model connection supports: dialogue-v1, dialogue-v2.",
                      configure.check_model(self.ws, {"name": "Oak", "identifier": "oak-1", "api_type": "messages"})["problems"])
        self.assertEqual(len(configure.check_model(self.ws, {"name": AUTOMATIC, "identifier": " ",
                                                             "api_type": ""})["problems"]), 3)
        with self.assertRaises(configure.Invalid):
            configure.save_model(self.ws, {"name": "birch", "identifier": "x", "api_type": "dialogue-v2"})
        self.assertEqual((self.home / "models.json").read_bytes(), before)
        self.assertEqual(self.backups("models.json"), [])

    def test_api_types_come_from_the_adapter_and_none_declared_blocks_adding(self):
        self.assertEqual(configure.api_types(self.ws), ["dialogue-v1", "dialogue-v2"])
        with patch.object(scripted.PantryModel, "capabilities", None):
            configure._ADAPTERS.clear()
            self.addCleanup(configure._ADAPTERS.clear)
            checked = configure.check_model(self.ws, {"name": "Oak", "identifier": "oak-1", "api_type": "dialogue-v2"})
        self.assertIn("declares the API types it supports", checked["problems"][0])

    def test_a_removed_model_keeps_its_name_in_history_and_its_waiting_task(self):
        done = self.ws.create_conversation("pantry-planner")["id"]
        pending = self.ws.send(done, scripted.MOCKUPS, "Birch Large")
        self.ws.send(done, f"Run reviewed tests {pending['id']} {pending['test_review_tree']}")
        waiting = self.ws.create_conversation("pantry-planner")["id"]
        self.ws.send(waiting, scripted.REPEATS, "Birch Large")
        self.assertEqual([c["id"] for c in configure.model_uses(self.ws, "Birch Large")], [waiting])
        message = configure.remove_model(self.ws, "Birch Large")
        self.assertIn("1 waiting task keeps Birch Large when continued", message)
        self.assertEqual(V.model_used(self.ws.view(done)["turns"][-1]), "Birch Large")
        pending = self.ws.view(waiting)["turns"][-1]
        self.assertIn("no longer in your model list. It keeps that model: answering or Continue still sends "
                      "birch-xl-r4", V.model_note(pending, self.ws.models()["models"]))
        scripted.LOG.clear()
        self.ws.send(waiting, "Only the same recipe counts.")  # Never switched to another model.
        self.assertEqual({name for _, name in scripted.LOG}, {"Birch Large"})
        self.assertEqual(self.ws.view(waiting)["turns"][-1]["run"]["model_selection"]["name"], "Birch Large")

    def test_an_edited_model_does_not_change_a_task_already_started(self):
        conversation = self.ws.create_conversation("pantry-planner")["id"]
        self.ws.send(conversation, scripted.REPEATS, "Birch")
        configure.save_model(self.ws, {"name": "Birch", "identifier": "birch-std-r5", "api_type": "dialogue-v2",
                                       "timeout": "300"}, original="Birch")
        pending = self.ws.view(conversation)["turns"][-1]
        self.assertIn("changed in Settings after this task started", V.model_note(pending, self.ws.models()["models"]))
        pending = self.ws.send(conversation, "Only the same recipe counts.", "Birch")
        self.ws.send(conversation, f"Run reviewed tests {pending['id']} {pending['test_review_tree']}")
        run = self.ws.view(conversation)["turns"][-1]["run"]
        self.assertEqual((run["status"], run["model_selection"]["deployment"]), ("ready", "birch-std-r4"))
        self.assertNotIn("timeout", run["model_selection"])

    def test_a_model_test_counts_as_a_request(self):
        """With one request a minute allowed, a second test used to be sent all the same."""
        limited = capacity.Capacity()
        limited.configure(dict(capacity.DEFAULTS, requests_per_minute=1))
        with patch.object(configure, "SHARED", limited):
            self.assertTrue(configure.run_model_test(self.ws, "Birch", "pantry-planner")["ok"])
            scripted.LOG.clear()
            with self.assertRaisesRegex(Stop, "limit of model requests you set.*Test again in a minute"):
                configure.run_model_test(self.ws, "Birch", "pantry-planner")
            self.assertEqual(scripted.LOG, [])
        self.assertTrue(configure.run_model_test(self.ws, "Birch", "pantry-planner")["ok"])  # Without a limit nothing waits.

    def test_model_test_reports_success_and_failure_without_records(self):
        storage = Path(self.ws.project("pantry-planner")["storage"])
        result = configure.run_model_test(self.ws, "Birch", "pantry-planner")
        self.assertTrue(result["ok"], result)
        self.assertEqual((result["details"]["model_label"], result["details"]["api_type"]),
                         ("birch-std-r4", "dialogue-v2"))
        self.assertIn("using birch-std-r4 with API type dialogue-v2", result["summary"])
        self.assertTrue(configure.current_test(self.ws, self.ws.models()["models"][0], "pantry-planner")["ok"])
        configure.save_model(self.ws, {"name": "Ghost", "identifier": "ghost-1", "api_type": "dialogue-v1"})
        failed = configure.run_model_test(self.ws, "Ghost", "pantry-planner")
        self.assertFalse(failed["ok"])
        self.assertEqual(failed["summary"], "The model call failed: The scripted runner does not serve model "
                                            "identifier ghost-1")
        self.assertFalse((storage / "runs").exists() and any((storage / "runs").iterdir()))
        self.assertEqual(self.ws.conversations(), [])
        configure.save_model(self.ws, {"name": "Birch", "identifier": "birch-std-r4", "api_type": "dialogue-v2",
                                       "timeout": "120"}, original="Birch")
        self.assertIsNone(configure.current_test(self.ws, self.ws.models()["models"][0], "pantry-planner"))


class WriteSafetyTests(Base):
    def test_every_write_backs_up_the_previous_version(self):
        projects, models = (self.home / name for name in ("projects.json", "models.json"))
        original_models = models.read_bytes()
        configure.set_default(self.ws, "Birch")
        self.assertEqual(self.backups("models.json")[0].read_bytes(), original_models)
        original_projects = projects.read_bytes()
        configure.unregister_project(self.ws, "reading-room")
        self.assertEqual(self.backups("projects.json")[0].read_bytes(), original_projects)
        configure.set_default(self.ws, "Birch")  # No change, so no write and no new backup.
        self.assertEqual(len(self.backups("models.json")), 1)
        with patch.object(configure, "KEEP_BACKUPS", 3):
            for preset in ["dark", "grey", "red", "light", "dark", "grey"]:
                configure.save_appearance(self.home, preset, "teal")
        self.assertEqual(len(self.backups("appearance.json")), 3)

    def test_a_failed_write_leaves_the_original_and_no_temporary_file(self):
        models = self.home / "models.json"
        original = models.read_bytes()
        with patch("rockflow.configure.os.replace", side_effect=OSError("disk full")):
            with self.assertRaisesRegex(OSError, "disk full"):
                configure.set_default(self.ws, "Birch")
        self.assertEqual(models.read_bytes(), original)
        self.assertEqual([p.name for p in self.home.iterdir() if p.name.startswith(".rockflow-settings-")], [])

    def test_a_failed_second_write_puts_the_first_back(self):
        config = Path(self.ws.project("reading-room")["config"])
        original = config.read_bytes()
        real = configure.write_json

        def fail_on_list(home, path, value):
            if Path(path).name == "projects.json":
                raise OSError("list is read-only")
            return real(home, path, value)

        form = dict(configure.edit_form(self.ws, "reading-room"), name="Reading room", checks="manual",
                    command="{python} -m unittest discover -s tests -v")
        with patch.object(configure, "write_json", side_effect=fail_on_list):
            with self.assertRaisesRegex(OSError, "read-only"):
                configure.save_edit(self.ws, "reading-room", form)
        self.assertEqual(config.read_bytes(), original)
        self.assertEqual(self.ws.project("reading-room")["name"], "reading-room")
        self.seed_tracker()
        with patch.object(configure, "write_json", side_effect=fail_on_list):
            with self.assertRaises(OSError):
                configure.register_project(self.ws, self.form())
        self.assertFalse((self.home / "projects" / "seed-tracker.json").exists())

    def test_a_list_with_a_mistake_is_never_rewritten(self):
        save(self.home / "models.json", {"models": [{"name": "Birch"}]})
        broken = (self.home / "models.json").read_bytes()
        with self.assertRaisesRegex(Stop, "could not be read"):
            configure.set_default(self.ws, AUTOMATIC)
        self.assertIn("could not be read", configure.check_model(self.ws, {"name": "Oak"})["problems"][0])
        self.assertEqual((self.home / "models.json").read_bytes(), broken)

    def test_writes_wait_for_the_running_task_which_keeps_its_settings(self):
        conversation = self.ws.create_conversation("pantry-planner")["id"]
        gate, entered = threading.Event(), threading.Event()
        original = scripted.PantryModel._intake

        def slow(ctx):
            entered.set()
            gate.wait(30)
            return original(ctx)

        files = {name: (self.home / name).read_bytes() for name in ("projects.json", "models.json")}
        config = Path(self.ws.project("pantry-planner")["config"]).read_bytes()
        with patch.object(scripted.PantryModel, "_intake", staticmethod(slow)):
            RUNNER.start(self.ws, conversation, scripted.REPEATS, "Birch Large")
            self.assertTrue(entered.wait(30))
            attempts = [
                lambda: configure.save_model(self.ws, {"name": "Oak", "identifier": "oak-1", "api_type": "dialogue-v1"}),
                lambda: configure.remove_model(self.ws, "Birch Large"),
                lambda: configure.set_default(self.ws, "Birch"),
                lambda: configure.set_automatic(self.ws, None, None),
                lambda: configure.save_edit(self.ws, "pantry-planner", dict(
                    configure.edit_form(self.ws, "pantry-planner"), checks="manual", command="{python} -m unittest")),
                lambda: configure.unregister_project(self.ws, "pantry-planner"),
                lambda: configure.run_model_test(self.ws, "Birch", "pantry-planner"),
            ]
            for attempt in attempts:
                with self.assertRaisesRegex(Stop, "RockFlow is working on a task"):
                    attempt()
            gate.set()
            self.assertTrue(RUNNER.wait(60))
        self.assertEqual({name: (self.home / name).read_bytes() for name in files}, files)
        self.assertEqual(Path(self.ws.project("pantry-planner")["config"]).read_bytes(), config)
        run = self.ws.view(conversation)["turns"][-1]["run"]
        self.assertEqual(run["model_selection"]["name"], "Birch Large")
        configure.set_default(self.ws, "Birch")  # Allowed again once the task stopped.

    def test_a_task_cannot_start_while_a_model_test_runs(self):
        with RUNNER.testing():
            with self.assertRaisesRegex(Stop, "A model test is running"):
                RUNNER.start(self.ws, self.ws.create_conversation("pantry-planner")["id"], scripted.ASK)


if __name__ == "__main__":
    unittest.main()
