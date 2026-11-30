"""The dashboard launcher and theme config, without Streamlit: a stand-in module satisfies its import check."""
import json
import os
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

from rockflow.dashboard import __main__ as launcher
from rockflow.dashboard.notebook import TRACKED, WORKING_COPY, notebook_text
from rockflow.dashboard.theme import MARKER, THEME, config_toml, options, write_config
from rockflow.git import GitRepo

ROOT = Path(__file__).resolve().parents[1]


class LauncherTests(unittest.TestCase):
    def launch(self, argv, environment):
        with tempfile.TemporaryDirectory() as tmp, \
                patch.dict(sys.modules, {"streamlit": types.ModuleType("streamlit")}), \
                patch.dict(os.environ, environment), \
                patch.object(launcher.subprocess, "call", return_value=0) as call:
            caller = Path(tmp).resolve()
            previous = os.getcwd()
            os.chdir(caller)
            try:
                with patch("builtins.print"):
                    self.assertEqual(launcher.main(argv), 0)
            finally:
                os.chdir(previous)
        (command,), options = call.call_args
        return caller, command, options

    def test_runs_from_the_checkout_never_the_callers_directory(self):
        caller, command, options = self.launch([], {"ROCKFLOW_DASHBOARD_HOME": "relative/home"})
        # `python -m` puts the working directory first on sys.path, so a same-named module where the
        # command was typed could replace an adapter. The CLI never imports from there; neither does this.
        self.assertEqual(options["cwd"], str(ROOT))
        self.assertEqual(options["env"]["ROCKFLOW_DASHBOARD_HOME"], str(caller / "relative" / "home"))
        self.assertEqual(options["env"]["PYTHONPATH"].split(os.pathsep)[0], str(ROOT))
        self.assertEqual(command[:4], [sys.executable, "-m", "streamlit", "run"])

    def test_serves_locally_without_usage_statistics_or_file_watching(self):
        _, command, _ = self.launch(["--home", "home", "--port", "8642"], {})
        flags = dict(zip(command[5::2], command[6::2]))
        self.assertEqual(flags["--server.address"], "127.0.0.1")
        self.assertEqual(flags["--server.port"], "8642")
        self.assertEqual(flags["--server.headless"], "true")
        self.assertEqual(flags["--browser.gatherUsageStats"], "false")
        self.assertEqual(flags["--server.fileWatcherType"], "none")

    def test_theme_flags_come_from_the_one_theme_definition(self):
        _, command, _ = self.launch([], {})
        flags = dict(zip(command[5::2], command[6::2]))
        self.assertEqual({k[len("--theme."):]: v for k, v in flags.items() if k.startswith("--theme.")},
                         {k: str(v) for k, v in THEME.items()})

    def test_explains_a_missing_streamlit_and_starts_nothing(self):
        with patch.dict(sys.modules, {"streamlit": None}), \
                patch.object(launcher.subprocess, "call") as call, patch("builtins.print") as shown:
            self.assertEqual(launcher.main([]), 1)
        call.assert_not_called()
        self.assertIn("The engine and the CLI do not", shown.call_args[0][0])


class ThemeConfigTests(unittest.TestCase):
    """The generated .streamlit/config.toml, for hosts that start Streamlit themselves. No Streamlit needed."""

    def parse(self, text):
        """The flat subset of TOML the generator writes: [section] headers and key = value lines."""
        values, section = {}, ""
        for line in text.splitlines():
            if line.startswith("[") and line.endswith("]"):
                section = line[1:-1]
            elif " = " in line and not line.startswith("#"):
                key, value = line.split(" = ", 1)
                values[f"{section}.{key}"] = json.loads(value)
        return values

    def test_the_generated_config_reproduces_the_theme(self):
        self.assertEqual(self.parse(config_toml()), options())
        self.assertEqual({k: v for k, v in options().items() if k.startswith("theme.")},
                         {"theme." + k: v for k, v in THEME.items()})

    def test_the_checkout_config_is_generated_and_current(self):
        # A notebook Preview App started in the checkout finds this file in its working directory.
        self.assertEqual((ROOT / ".streamlit" / "config.toml").read_text(encoding="utf-8"), config_toml())

    def test_write_config_creates_updates_and_leaves_other_files_alone(self):
        with tempfile.TemporaryDirectory() as tmp, patch("builtins.print"):
            self.assertEqual(launcher.main(["--write-config", tmp]), 0)
            target = Path(tmp) / ".streamlit" / "config.toml"
            self.assertEqual(target.read_text(encoding="utf-8"), config_toml())
            self.assertEqual(write_config(tmp), (target.resolve(), False))  # Already current: untouched.
            target.write_text(MARKER + "\n[theme]\nprimaryColor = \"#000000\"\n", encoding="utf-8")
            self.assertEqual(write_config(tmp), (target.resolve(), True))  # An older generated file is refreshed.
            target.write_text("[theme]\nprimaryColor = \"#ff0000\"\n", encoding="utf-8")
            self.assertEqual(launcher.main(["--write-config", tmp]), 1)  # Another application's file.
            self.assertEqual(target.read_text(encoding="utf-8"), "[theme]\nprimaryColor = \"#ff0000\"\n")

    def test_write_config_never_writes_the_global_streamlit_config(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(Path, "home", return_value=Path(tmp)):
            with self.assertRaisesRegex(ValueError, "global configuration"):
                write_config(tmp)
            self.assertFalse((Path(tmp) / ".streamlit").exists())

    def test_the_tracked_notebook_is_exactly_the_generated_entry_point(self):
        self.assertEqual((ROOT / TRACKED).read_text(encoding="utf-8"), notebook_text())

    def test_a_notebook_working_copy_keeps_the_checkout_clean(self):
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp) / "checkout"
            checkout.mkdir()
            for name in (".gitignore", TRACKED):
                (checkout / name).write_text((ROOT / name).read_text(encoding="utf-8"), encoding="utf-8")
            repo = GitRepo(checkout)
            repo.init("main")
            repo.git("config", "user.name", "Notebook Test")
            repo.git("config", "user.email", "notebook@example.invalid")
            repo.git("add", ".")
            repo.git("commit", "-m", "Start")
            with patch("builtins.print"):
                self.assertEqual(launcher.main(["--write-notebook", str(checkout)]), 0)
            copy = checkout / WORKING_COPY
            cell, = json.loads(copy.read_text(encoding="utf-8"))["cells"]
            self.assertEqual([line for line in "".join(cell["source"]).splitlines() if line.strip()],
                             ["from rockflow.dashboard.app import main", "main()"])
            self.assertEqual((checkout / ".streamlit" / "config.toml").read_text(encoding="utf-8"), config_toml())
            # A notebook platform saves execution counts, outputs and metadata into the copy it opened.
            saved = json.loads(copy.read_text(encoding="utf-8"))
            saved["cells"][0].update(execution_count=3, outputs=[{"output_type": "stream", "text": ["ok"]}])
            saved["metadata"]["platform"] = {"preview": True}
            copy.write_text(json.dumps(saved), encoding="utf-8")
            self.assertEqual(repo.git("status", "--porcelain", "--", WORKING_COPY, TRACKED).strip(), b"")
            with patch("builtins.print"):
                self.assertEqual(launcher.main(["--write-notebook", str(checkout)]), 0)
            self.assertEqual(json.loads(copy.read_text(encoding="utf-8")), saved)  # The saved copy is kept.

    def test_the_notebook_holds_only_the_two_line_entry_point(self):
        notebook = json.loads((ROOT / "rockflow_dashboard.ipynb").read_text(encoding="utf-8"))
        self.assertEqual([cell["cell_type"] for cell in notebook["cells"]], ["code"])
        cell = notebook["cells"][0]
        self.assertEqual([line for line in "".join(cell["source"]).splitlines() if line.strip()],
                         ["from rockflow.dashboard.app import main", "main()"])
        self.assertEqual(cell["outputs"], [])


if __name__ == "__main__":
    unittest.main()
