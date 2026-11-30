"""The dashboard launcher, without Streamlit: a stand-in module satisfies its import check."""
import os
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

from rockflow.dashboard import __main__ as launcher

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

    def test_explains_a_missing_streamlit_and_starts_nothing(self):
        with patch.dict(sys.modules, {"streamlit": None}), \
                patch.object(launcher.subprocess, "call") as call, patch("builtins.print") as shown:
            self.assertEqual(launcher.main([]), 1)
        call.assert_not_called()
        self.assertIn("The engine and the CLI do not", shown.call_args[0][0])


if __name__ == "__main__":
    unittest.main()
