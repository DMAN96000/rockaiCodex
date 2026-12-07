"""Installed command, commit messages from implementation summaries, and register argument checks."""
import configparser
import contextlib
import importlib
import importlib.metadata
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import venv

import rockflow
from rockflow.__main__ import console, main
from rockflow.core import load, save
from rockflow.demo import DemoModel, REQUEST, create_demo
from rockflow.engine import Engine
from rockflow.core import Settings
from rockflow.git import GitRepo

ROOT = Path(rockflow.__file__).resolve().parents[1]

# Run inside a venv: what PEP 517 editable installs need from its setuptools. Before 70.1 the
# bdist_wheel command comes only from the separate wheel package, and the PEP 517 hooks need it:
# the dist_info command behind prepare_metadata_for_build_wheel (setuptools 58.1.0, for example), and
# editable_wheel behind build_editable (PEP 660) in 64 to 70.0.
TOOLS_PROBE = """import json, sysconfig
tools = {"purelib": sysconfig.get_paths()["purelib"]}
try:
    import setuptools, setuptools.build_meta
    from setuptools.dist import Distribution
except Exception as exc:
    tools["error"] = repr(exc)
else:
    tools.update(setuptools=setuptools.__version__, build_editable=hasattr(setuptools.build_meta, "build_editable"))
    try:
        Distribution().get_command_class("bdist_wheel")
        tools["bdist_wheel"] = True
    except Exception as exc:
        tools.update(bdist_wheel=False, error=repr(exc))
print(json.dumps(tools))
"""


def packaging_tools(python, env):
    result = subprocess.run([str(python), "-c", TOOLS_PROBE], env=env, capture_output=True, text=True)
    if result.returncode:
        raise AssertionError(f"packaging probe failed in {python}: {result.stdout}{result.stderr}")
    return json.loads(result.stdout)


def copy_distribution(dist, site_packages):
    """Copy an installed pure-Python distribution's packages and metadata into another site-packages.

    Reads the source only. With a file record (RECORD), copies what it lists inside the source
    site-packages, so console scripts are left out. System package managers often strip the record;
    then the metadata directory and the top-level packages it names are copied. Bytecode is never
    copied. Returns the copied paths, relative to site_packages.
    """
    if dist.files is not None:
        names = [Path(*file.parts) for file in dist.files if file.parts[0] != ".."]
    else:
        metadata = Path(getattr(dist, "_path", ""))
        if not metadata.name or not metadata.exists():
            raise AssertionError(f"no installed metadata to copy from at {metadata}")
        base = metadata.parent
        tops = (dist.read_text("top_level.txt") or dist.metadata["Name"].replace("-", "_")).split()
        names = []
        for entry in [metadata.name] + tops + [top + ".py" for top in tops]:
            path = base / entry
            if path.is_dir():
                names += [p.relative_to(base) for p in sorted(path.rglob("*")) if p.is_file()]
            elif path.is_file():
                names.append(Path(entry))
        if not any(name.parts[0] in tops or name.name in [top + ".py" for top in tops] for name in names):
            raise AssertionError(f"no package {tops} beside {metadata}")
    copied = []
    for name in names:
        if "__pycache__" in name.parts or name.suffix == ".pyc":
            continue
        target = Path(site_packages, name)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(str(dist.locate_file(str(name))), str(target))
        copied.append(name)
    return copied


def cli(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = main(list(argv))
        except SystemExit as exc:
            code = exc.code
    return code, out.getvalue(), err.getvalue()


class PackagingTests(unittest.TestCase):
    def test_console_entry_point_is_declared(self):
        config = configparser.ConfigParser()
        config.read(ROOT / "setup.cfg")
        self.assertEqual(config["options"]["packages"].strip(), "rockflow")
        self.assertEqual(config["options"]["python_requires"].strip(), ">=3.9")
        entry = config["options.entry_points"]["console_scripts"].strip()
        self.assertEqual(entry, "rockflow = rockflow.__main__:console")
        module, _, name = entry.split(" = ")[1].partition(":")
        self.assertIs(getattr(importlib.import_module(module), name), console)
        self.assertFalse(config.has_option("options", "install_requires"))

    def test_console_adds_the_rockflow_root_but_never_the_callers_directory(self):
        with tempfile.TemporaryDirectory() as caller:
            path = [entry for entry in sys.path if entry not in ("", str(ROOT))]
            with patch.object(sys, "path", path), patch.object(sys, "argv", ["rockflow", "--help"]), \
                    contextlib.redirect_stdout(io.StringIO()) as shown:
                cwd = os.getcwd()
                os.chdir(caller)
                try:
                    with self.assertRaises(SystemExit) as exit_:
                        console()
                finally:
                    os.chdir(cwd)
                self.assertEqual(exit_.exception.code, 0)
                self.assertEqual(sys.path[-1], str(ROOT))
                self.assertNotIn(caller, sys.path)
                self.assertNotIn("", sys.path)
        self.assertTrue(shown.getvalue().startswith("usage: rockflow "))

    def provide_bdist_wheel(self, python, env):
        """Give the venv the bdist_wheel that its setuptools' PEP 517 hooks need, offline.

        The documented install runs first in the venv exactly as created. Only when the venv's
        setuptools cannot resolve bdist_wheel is the wheel distribution that the running
        interpreter already has copied into the venv. The running environment is only read.
        """
        tools = packaging_tools(python, env)
        if tools.get("bdist_wheel"):
            return tools
        try:
            dist = importlib.metadata.distribution("wheel")
        except importlib.metadata.PackageNotFoundError:
            self.fail(f"setuptools {tools.get('setuptools')} in the test venv has no bdist_wheel, which its PEP 517 "
                      f"hooks need, and {sys.executable} has no wheel package to copy offline: {tools}")
        copy_distribution(dist, tools["purelib"])
        tools = packaging_tools(python, env)
        self.assertTrue(tools.get("bdist_wheel"),
                        f"wheel {dist.version} copied from {sys.executable} gave the venv no bdist_wheel: {tools}")
        return tools

    def test_bdist_wheel_is_provided_for_setuptools_without_build_editable(self):
        """Setuptools 58 (a Python 3.9 venv) needs bdist_wheel for PEP 517 metadata, not only for PEP 660."""
        try:
            importlib.metadata.distribution("wheel")
        except importlib.metadata.PackageNotFoundError:
            self.skipTest(f"{sys.executable} has no wheel distribution")
        with tempfile.TemporaryDirectory() as tmp:
            venv.EnvBuilder(with_pip=False, symlinks=os.name != "nt").create(Path(tmp) / "env")
            python = Path(tmp, "env", "Scripts" if os.name == "nt" else "bin", "python.exe" if os.name == "nt" else "python")
            env = {key: value for key, value in os.environ.items() if not key.startswith("PYTHON")}
            # Stands in for setuptools 58: no build_editable hook, and bdist_wheel only via an installed
            # distutils.commands entry point, which is how setuptools resolves it.
            fake = Path(packaging_tools(python, env)["purelib"], "setuptools")
            fake.mkdir()
            (fake / "__init__.py").write_text("__version__ = '58.1.0'\n")
            (fake / "build_meta.py").write_text("")
            (fake / "dist.py").write_text(
                "import importlib.metadata\n\n\nclass Distribution:\n"
                "    def get_command_class(self, command):\n"
                "        for dist in importlib.metadata.distributions():\n"
                "            for entry in dist.entry_points:\n"
                "                if entry.group == 'distutils.commands' and entry.name == command:\n"
                "                    return entry\n"
                "        raise RuntimeError('invalid command %r' % command)\n")
            before = packaging_tools(python, env)
            self.assertEqual((before["build_editable"], before["bdist_wheel"]), (False, False), before)

            tools = self.provide_bdist_wheel(python, env)

            self.assertEqual((tools["setuptools"], tools["build_editable"], tools["bdist_wheel"]),
                             ("58.1.0", False, True), tools)
            self.assertTrue(list(Path(tools["purelib"]).glob("wheel-*.dist-info")))

    def test_installed_wheel_copies_into_a_venv_that_uses_it_on_its_own(self):
        """The copy is a working wheel install in the venv, independent of the running environment."""
        try:
            dist = importlib.metadata.distribution("wheel")
        except importlib.metadata.PackageNotFoundError:
            self.skipTest(f"{sys.executable} has no wheel distribution")
        with tempfile.TemporaryDirectory() as tmp:
            venv.EnvBuilder(with_pip=False, symlinks=os.name != "nt").create(Path(tmp) / "env")
            python = Path(tmp, "env", "Scripts" if os.name == "nt" else "bin", "python.exe" if os.name == "nt" else "python")
            env = {key: value for key, value in os.environ.items() if not key.startswith("PYTHON")}
            purelib = packaging_tools(python, env)["purelib"]
            copy_distribution(dist, purelib)
            # Not the running interpreter's copy: the venv imports wheel from its own site-packages
            # and finds the bdist_wheel command entry point that setuptools resolves.
            check = ("import importlib.metadata as m, wheel\n"
                     "d = m.distribution('wheel')\n"
                     "print(d.version, wheel.__file__, [e.value for e in d.entry_points if e.name == 'bdist_wheel'],"
                     " sep='\\n')")
            result = subprocess.run([str(python), "-c", check], env=env, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            version, location, commands = result.stdout.strip().splitlines()
            self.assertEqual(version, dist.version)
            self.assertTrue(Path(location).resolve().is_relative_to(Path(purelib).resolve()), location)
            self.assertIn("bdist_wheel", commands)

    def test_copy_distribution_takes_package_and_metadata_but_not_scripts_or_bytecode(self):
        files = {
            "fakewheel/__init__.py": "VERSION = '1.0'\n",
            "fakewheel/bdist.py": "class bdist_wheel: pass\n",
            "fakewheel/__pycache__/bdist.cpython-39.pyc": "",
            "fakewheel-1.0.dist-info/METADATA": "Metadata-Version: 2.1\nName: fakewheel\nVersion: 1.0\n",
            "fakewheel-1.0.dist-info/entry_points.txt": "[distutils.commands]\nbdist_wheel = fakewheel.bdist:bdist_wheel\n",
            "unrelated/__init__.py": "",  # another distribution in the same site-packages
        }
        wanted = ["fakewheel/__init__.py", "fakewheel/bdist.py",
                  "fakewheel-1.0.dist-info/METADATA", "fakewheel-1.0.dist-info/entry_points.txt"]
        # As pip installs it, and as system package managers that strip RECORD install it.
        for has_record in (True, False):
            with self.subTest(record=has_record), tempfile.TemporaryDirectory() as tmp:
                source, target = Path(tmp, "source"), Path(tmp, "target")
                for name, text in files.items():
                    Path(source, name).parent.mkdir(parents=True, exist_ok=True)
                    Path(source, name).write_text(text)
                Path(tmp, "bin").mkdir()
                Path(tmp, "bin", "fakewheel").write_text("#!/bin/sh\n")
                if has_record:
                    record = [name for name in files if not name.startswith("unrelated/")]
                    record += ["fakewheel-1.0.dist-info/RECORD", "../bin/fakewheel"]
                    Path(source, "fakewheel-1.0.dist-info", "RECORD").write_text("".join(f"{n},,\n" for n in record))

                def snapshot():
                    return {str(p.relative_to(tmp)): p.read_text() for p in Path(tmp).rglob("*")
                            if p.is_file() and not p.is_relative_to(target)}
                before = snapshot()

                copied = copy_distribution(importlib.metadata.Distribution.at(source / "fakewheel-1.0.dist-info"),
                                           target)

                expected = sorted(wanted + ["fakewheel-1.0.dist-info/RECORD"] * has_record)
                self.assertEqual(sorted(map(str, copied)), expected)
                self.assertEqual(sorted(str(p.relative_to(target)) for p in target.rglob("*") if p.is_file()),
                                 expected)
                self.assertEqual(snapshot(), before)
                found = list(importlib.metadata.distributions(path=[str(target)]))
                self.assertEqual([d.metadata["Name"] for d in found], ["fakewheel"])
                self.assertEqual([(e.name, e.value) for e in found[0].entry_points],
                                 [("bdist_wheel", "fakewheel.bdist:bdist_wheel")])
                with self.assertRaises(AssertionError):
                    copy_distribution(importlib.metadata.Distribution.at(Path(tmp, "missing.dist-info")), target)
                shutil.rmtree(source / "fakewheel")
                if not has_record:  # metadata alone, without its package, is not a usable copy
                    with self.assertRaises(AssertionError):
                        copy_distribution(importlib.metadata.Distribution.at(source / "fakewheel-1.0.dist-info"),
                                          Path(tmp, "other"))

    def test_offline_editable_install_runs_from_any_directory(self):
        """pip install --no-build-isolation -e . with the pip and setuptools a fresh venv already has."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            project, caller = tmp / "rockflow-checkout", tmp / "elsewhere"
            caller.mkdir()
            shutil.copytree(ROOT / "rockflow", project / "rockflow", ignore=shutil.ignore_patterns("__pycache__"))
            shutil.copytree(ROOT / "example", project / "example", ignore=shutil.ignore_patterns("__pycache__"))
            for name in ("setup.cfg", "setup.py", "README.md"):
                shutil.copy2(ROOT / name, project / name)
            # A private adapter kept beside the package, as `python -m rockflow` from the checkout allows.
            (project / "private_probe.py").write_text(
                "from rockflow.demo import DemoModel\n\n\nclass Probe(DemoModel):\n    label = 'private probe'\n")
            # A same-named module where the command runs must not be imported.
            (caller / "private_probe.py").write_text("raise SystemExit('caller directory module imported')\n")
            venv.EnvBuilder(with_pip=True, symlinks=os.name != "nt").create(tmp / "env")
            bin_dir = tmp / "env" / ("Scripts" if os.name == "nt" else "bin")
            python = bin_dir / ("python.exe" if os.name == "nt" else "python")
            env = {key: value for key, value in os.environ.items() if not key.startswith(("PYTHON", "PIP_"))}
            env.update(PIP_NO_INDEX="1", PIP_DISABLE_PIP_VERSION_CHECK="1")
            if subprocess.run([str(python), "-c", "import setuptools"], env=env, capture_output=True).returncode:
                self.skipTest("A fresh venv has no setuptools for an offline editable install (Python 3.12+ ensurepip)")
            def run(*argv, code=0):
                result = subprocess.run([str(a) for a in argv], cwd=caller, env=env, capture_output=True, text=True)
                self.assertEqual(result.returncode, code, result.stdout + result.stderr)
                return result.stdout

            # The documented command, then the PEP 517 path as newer pip uses. Setuptools 64+ installs it
            # through PEP 660, which exposes only the rockflow package. Older setuptools has no
            # build_editable hook, so pip 22 takes metadata from the PEP 517 hook, then runs setup.py develop.
            for number, mode in enumerate(([], ["--use-pep517"])):
                with self.subTest(mode=mode or "documented"):
                    if mode:
                        tools = self.provide_bdist_wheel(python, env)
                    run(python, "-m", "pip", "uninstall", "-y", "-q", "rockflow")
                    installed = run(python, "-m", "pip", "install", "--no-build-isolation", *mode, "-e", project)
                    if mode:
                        self.assertIn("metadata (pyproject.toml)", installed, "--use-pep517 did not use the PEP 517 hooks")
                    if mode and tools["build_editable"]:
                        self.assertTrue(list(Path(tools["purelib"]).glob("__editable__.rockflow-*.pth")),
                                        f"--use-pep517 did not make a PEP 660 install with setuptools {tools['setuptools']}")
                    self.assertIn("usage: rockflow ", run(bin_dir / "rockflow", "--help"))
                    self.assertIn("usage: python -m rockflow ", run(python, "-m", "rockflow", "--help"))
                    config = run(python, "-c", "from pathlib import Path\nfrom rockflow.demo import create_demo\n"
                                 f"print(create_demo(Path({str(tmp / str(number))!r}), 'private_probe:Probe'))").strip()
                    pending = run(bin_dir / "rockflow", "--config", config, "change", REQUEST, code=2)
                    self.assertIn("needs_input", pending.splitlines()[0])
                    approval = pending.split("reply: ", 1)[1].splitlines()[0]
                    checked = run(bin_dir / "rockflow", "--config", config, "resume", approval.split()[-2],
                                  "--answer", approval, code=2)
                    self.assertIn("needs_input", checked.splitlines()[0])  # The scripted correction changed the tree.
                    second = checked.split("reply: ", 1)[1].splitlines()[0]
                    self.assertIn("ready", run(bin_dir / "rockflow", "--config", config, "resume", second.split()[-2],
                                               "--answer", second).splitlines()[0])


class CommitMessageTests(unittest.TestCase):
    def message(self, attempts, plan="Reject blank usernames before saving.", request="Please do the thing"):
        state = {"attempts": attempts, "plan": {"summary": plan} if plan else None, "request": request}
        return Engine._commit_message(state)

    def test_single_or_repeated_summary_becomes_the_subject(self):
        attempt = {"summary": "Check username before writing the register.", "edited": ["records.py"]}
        self.assertEqual(self.message([attempt, dict(attempt)]), "Check username before writing the register\n")

    def test_batches_and_corrections_are_listed_under_the_plan_summary(self):
        attempts = [
            {"summary": "Add boundary tests.", "edited": ["test_rules.py"], "staged_summaries": ["Stage helper."]},
            {"summary": "Edits rejected.", "edited": [], "edits_rejected": "no unique match"},
            {"summary": "Repeat verification of the recorded candidate.", "edited": []},
            {"summary": "Correct the zero boundary.", "edited": ["rules.py"]},
        ]
        self.assertEqual(self.message(attempts), "Reject blank usernames before saving\n\n"
                         "- Stage helper.\n- Add boundary tests.\n- Correct the zero boundary.\n")

    def test_fallbacks_and_length(self):
        recovered = [{"summary": "Repeat verification of the recorded candidate.", "edited": []}]
        self.assertEqual(self.message(recovered), "Reject blank usernames before saving\n")
        self.assertEqual(self.message([], plan=None, request="\n  Require username when saving.\nMore detail"),
                         "Require username when saving\n")
        long = self.message([{"summary": "Normalize " + "very " * 30 + "long input.", "edited": ["a.py"]}])
        self.assertLessEqual(len(long.splitlines()[0]), 72)
        self.assertTrue(long.splitlines()[0].endswith("..."))

    def test_commit_uses_the_implementation_summary_and_record_keeps_the_request(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = create_demo(Path(tmp).resolve(), "rockflow.demo:DemoModel")
            from fixture_review import approve_scripted_candidates
            approve_scripted_candidates(self, Path(tmp).resolve())
            state = Engine(Settings.parse(load(config), config.parent), DemoModel()).change(REQUEST)
            self.assertEqual(state["status"], "ready")
            repo = GitRepo(Path(tmp).resolve() / "sample-app")
            message = repo.output("log", "-1", "--format=%B", state["commit"]) + "\n"
            self.assertEqual(message, "Check username before reading or writing the register\n")
            self.assertEqual(state["commit_message"], message)
            self.assertEqual(load(Path(state["checkout"]).parent / "run.json")["request"], REQUEST)


class RegisterArgumentTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.app = self.root / "app"
        self.app.mkdir()
        (self.app / "mod.py").write_text("VALUE = 1\n")
        repo = GitRepo(self.app)
        repo.init("main")
        repo.git("config", "user.name", "test")
        repo.git("config", "user.email", "test@example.invalid")
        repo.git("add", ".")
        repo.git("commit", "-m", "Application")
        self.approved = self.root / "approved.json"
        save(self.approved, {"adapter": "rockflow.demo:DemoModel"})
        self.fixed = self.root / "fixed-checks.json"
        save(self.fixed, {"checks": [{"name": "unit", "kind": "behavioral", "argv": [sys.executable, "-m", "unittest"]}]})
        self.placeholder = self.root / "placeholder-checks.json"
        save(self.placeholder, {"checks": [{"name": "unit", "kind": "behavioral", "argv": ["{python}", "-m", "unittest"]}]})

    def test_every_conflict_is_reported_in_one_message_without_side_effects(self):
        out = self.root / "out.json"
        code, _, err = cli("register", "--config", str(out), str(self.app), "--checks-from", str(self.fixed),
                           "--suite", "unittest", "--python", str(self.root / "missing-python"), "--local-read", "*.txt")
        self.assertEqual(code, 1)
        self.assertEqual(err.count("Registration not saved"), 1)
        for expected in (f"--config is a global option. Put it before register: rockflow --config {out} register",
                         "--model-config PATH is required",
                         "--checks-from and --suite both select checks",
                         "missing-python is not an executable interpreter",
                         "--python has no effect with --checks-from",
                         "local_read requires exact permitted"):
            self.assertIn(expected, err)
        self.assertEqual(len([line for line in err.splitlines() if line.startswith("- ")]), 6)
        self.assertFalse(out.exists())
        self.assertFalse((self.root / "out.json.runs").exists())

    def test_missing_arguments_and_existing_output_are_reported_together(self):
        code, _, err = cli("register")
        self.assertEqual(code, 1)
        for expected in ("global --config OUTPUT, placed before register", "register REPO", "--model-config PATH"):
            self.assertIn(expected, err)
        existing = self.root / "existing.json"
        existing.write_text("{}")
        code, _, err = cli("--config", str(existing), "register", str(self.root / "not-a-checkout"),
                           "--model-config", str(self.approved), "--config", str(existing))
        self.assertEqual(code, 1)
        for expected in ("given both before and after register", "REPO " + str(self.root / "not-a-checkout"),
                         "already exists"):
            self.assertIn(expected, err)
        self.assertEqual(existing.read_text(), "{}")

    def test_python_with_reused_placeholder_checks_is_accepted(self):
        out = self.root / "reuse.json"
        code, printed, err = cli("--config", str(out), "register", str(self.app), "--model-config", str(self.approved),
                                 "--checks-from", str(self.placeholder), "--python", sys.executable)
        self.assertEqual(code, 0, err)
        self.assertIn("Registered", printed)
        self.assertEqual(load(out)["checks"][0]["argv"][0], str(Path(sys.executable).absolute()))

    def test_help_states_placement_and_exclusions(self):
        code, shown, _ = cli("register", "--help")
        self.assertEqual(code, 0)
        self.assertIn("usage: rockflow --config OUTPUT register REPO --model-config PATH "
                      "[--checks-from PATH | --suite {unittest,pytest}]", shown)
        self.assertIn("check selection (use at most one)", shown)
        self.assertIn("--config OUTPUT is a global option: put it before register", shown)
        self.assertIn("conflicts with reused checks that already name their interpreter", shown)
        self.assertNotIn("register_config", shown)


if __name__ == "__main__":
    unittest.main()
