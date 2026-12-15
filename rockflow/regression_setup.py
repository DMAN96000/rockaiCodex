"""One project-bound setup candidate. Acceptance of its Git files precedes atomic registration."""
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
from pathlib import Path, PurePosixPath
import json
import os
import re
import sys

from . import conversation
from .case_data import evidence_setup, literal_cases
from .configure import write_json
from .core import Check, Settings, Stop, load, lock, matches, object_keys, save, scoped, text
from .engine import Engine
from .git import edit
from .onboarding import detect
from .setup_examples import CASES, CLASS, INPUT, SMOKE, assertion_scope, harness, seams, seed
from .setup_repair import repair_plan, require_clean, stage_repair
from .verification import _discovery, inventory_problem, measures_inventory, module_command
from .workspace import RUNNER


def digest(value):
    return sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def registration(raw, cfg, repo, base):
    """Only add a literal write path, harness protection and binding to direct unittest discovery."""
    if any(c.regression_cases for c in cfg.checks):
        raise Stop("This project already has an example registration. Inspect its configured check in Settings.")
    files = repo.entries(base)
    desired = deepcopy(raw)
    mandatory = [i for i, c in enumerate(cfg.checks) if c.always]
    if not cfg.checks:
        inspected = [p for p in files if (PurePosixPath(p).name.startswith("test_") or p.endswith("_test.py")
                     or p.startswith("tests/") or p in ("pyproject.toml", "setup.cfg", "tox.ini")) and scoped(p, ["*"])]
        if any(not scoped(path, cfg.read) or path in cfg.local_read for path in inspected):
            raise Stop("The test files or test settings needed for detection are outside the read scope. Review the check in Settings.")
        item, reason = detect(repo, base, sys.executable)
        if item is None or not measures_inventory(Check.parse(item)):
            raise Stop("No supported direct unittest check was detected on the start revision: " + reason)
        desired["checks"].append(item)
        idx = 0
    elif len(mandatory) == 1 and measures_inventory(cfg.checks[mandatory[0]]):
        idx = mandatory[0]
        item = desired["checks"][idx]
    else:
        raise Stop("Setup supports one mandatory direct unittest discovery check. Existing checks need project-specific review.")
    check = Check.parse(item)
    if check.contract()["visibility"] != "visible":
        raise Stop("The mandatory check must permit visible named results.")
    discovery = _discovery(check.argv)
    module = str(PurePosixPath(discovery["start"]) / "test_rockflow_examples.py")
    target = module_command(discovery, module)
    if not target:
        raise Stop("The configured discovery pattern does not collect the proposed example module.")
    for path in (CASES, module):
        if path in files and files[path] != "100644":
            raise Stop(f"Setup needs a regular tracked file at {path}.")
        protected = any(matches(path, c.protected_paths) for c in cfg.checks)
        hidden = any(c.visibility in ("hidden", "contract-only") and matches(path, c.protected_paths) for c in cfg.checks)
        if (not scoped(path, cfg.read) or path in cfg.local_read or hidden
                or (protected and (path == CASES or path not in files))):
            raise Stop(f"The existing project policy protects or excludes {path}.")
    klass = target[1] + "." + CLASS
    item.update(regression_cases=CASES, case_test_class=klass, visibility="visible", baseline=True,
                protected_paths=list(dict.fromkeys([*item.get("protected_paths", []), module])))
    if not scoped(CASES, cfg.write):
        desired["write"].append(CASES)
    return desired, idx, module


class SetupEngine(Engine):
    """Use the standard checkout, exact-tree approval, runner, independent review and Git acceptance."""
    def _require_current_target(self, state):
        """Nothing here: every setup pass checks its own start revision first, in its own words (see _advance)."""

    def _advance(self, record, repo):
        state = record.state
        info = state["trigger"]["setup"]
        base, checkout = state["base"], Path(state["checkout"])
        if repo.resolve(self.cfg.base) != base:
            raise Stop("The project start revision changed. Prepare a fresh setup.")
        check = self.checks[info["check"]]
        repair = info.get("repair")
        if not state.get("approved_test_tree") and repair:
            paths = stage_repair(repo, checkout, base, info["module"], repair)
            state["anchor"] = info["method"]
            return self._offer_setup(repo, record, paths, check)
        if not state.get("approved_test_tree"):
            options = seams(repo, base, self.cfg, check, self.hidden_paths)
            if not options:
                raise Stop("The inspected discovery files have no supported assertion that calls a tracked project function with "
                           "literal fixtures, a final text input and a text or integer expectation (optionally len). "
                           "This setup supports functions that operate directly on their arguments.")
            def choose(reply):
                if "question" in reply:
                    object_keys(reply, ("question",))
                    return {"question": text(reply["question"], "Missing behavior", 500)}
                object_keys(reply, ("test",), ("sample",))
                if not isinstance(reply["test"], str) or reply["test"] not in options:
                    raise Stop("Select one of the inspected test identities.")
                if "sample" in reply:
                    sample = reply["sample"]
                    object_keys(sample, ("input", "expected"))
                    if (not isinstance(sample["input"], str) or not re.fullmatch(INPUT, sample["input"])
                            or type(sample["expected"]) is not type(options[reply["test"]]["expected"])
                            or len(str(sample["expected"])) > 256):
                        raise Stop("The example must supply a short data input and a literal of the inspected result type.")
                return reply
            reply = self._ask("plan", dict(request=state["request"], answers=state["answers"], setup_assertions=options),
                              None, record, choose, prompt=(
                                  "Select an existing assertion only when it directly exercises the requested behavior "
                                  "and its final string argument is ordinary application data. Return {\"test\":\"full identity\"}. "
                                  "If the request describes a different example of this same operation, include sample with "
                                  "literal input and expected values of the same types. Use the inspected fixed fixtures. "
                                  "Never invent the expected behavior. "
                                  "Otherwise return {\"question\":\"missing behavior or concrete unsupported seam\"}. "
                                  "The assertion and implementation are pinned source; do not supply code or commands."))
            if "question" in reply:
                return self._question(record, reply["question"])
            seam = dict(options[reply["test"]], **reply.get("sample", {}))
            generated = harness(seam, info["module"])
            contents = {CASES: seed(seam), info["module"]: generated}
            tracked = repo.entries(base)
            for path in list(contents):
                if path not in tracked:
                    continue
                if repo.git("cat-file", "blob", base + ":" + path, max_stdout=65537) != contents[path].encode():
                    raise Stop(f"The existing {path} differs from the reviewed setup template. It will not be overwritten.")
                del contents[path]
            paths = sorted(contents)
            self._ensure_unprotected(paths)
            if contents:
                edit(repo, checkout, [dict(path=p, old="", new=v) for p, v in contents.items()], paths, paths)
            blob = repo.output("hash-object", "--stdin", data=generated.encode())
            state["assertion_scope"] = assertion_scope(seam, info["module"], blob)
            state.update(anchor=reply["test"], test_source=seam["test"], application_source=seam["source"],
                         assertion=seam["assertion"], implementation=seam["implementation"],
                         sample=dict(input=seam["input"], expected=str(seam["expected"])))
            return self._offer_setup(repo, record, paths, check)

        tree, paths = repo.candidate(checkout, state["branch"], base, state["plan"]["paths"])
        if tree != state["approved_test_tree"] or paths != state["plan"]["paths"]:
            raise Stop("The approved setup tree changed.")
        if repair:
            require_clean(repo, base, repair["old"], repair["new"], info["module"])
        before = self._run_check(repo, record, base, check)
        state["baseline_checks"] = {check.name: before}
        self._require_method(before, state["anchor"])
        candidate_check = Check.parse(info["registration"]) if repair else check
        after = self._run_check(repo, record, tree, candidate_check)
        state["attempts"].append(dict(tree=tree, checks=[after]))
        problem = inventory_problem(before, after)
        if problem:
            raise Stop(problem)
        self._require_method(after, info["method"])
        if repair:
            for name in repair["methods"]:
                self._require_method(before, name)
                self._require_method(after, name)
            if before["unittest_outcomes"] != after["unittest_outcomes"]:
                raise Stop("The repair changed the mandatory unittest inventory or its outcomes.")
            context = dict(original_check=check.contract(), preserved_methods=repair["methods"])
            guidance = "Confirm that only the registered JSON location changed and that all original assertions are preserved."
        else:
            if info["module"] in paths and info["method"] in before["unittest_outcomes"]:
                raise Stop("The proposed smoke identity is already present on the start revision.")
            rows = literal_cases(repo, tree, CASES)
            if rows != [dict(id=SMOKE, **state["sample"])]:
                raise Stop("The approved literal example differs from the proposal.")
            context = dict(assertion=state["assertion"], implementation=state["implementation"], example=state["sample"])
            guidance = ("Confirm that the original project function actually exercises the requested behavior with "
                        "ordinary fixture data. Block if the input can select commands, code, paths, network operations "
                        "or external state, or if the smoke is unrelated.")
        diff = repo.diff(base, tree, complete=True)
        review = self._ask("review", dict(request=state["request"], diff=diff, checks=self._check_context([after]),
                                           candidate_tree=tree, target_base=base, baseline_test=state["anchor"],
                                           registration=info["registration"], **context),
                           self._explorer(repo, record, state["request"], tree=tree), record, self._review,
                           review_tree=tree, suffix="For this registration: " + guidance)
        state["attempts"][-1]["review"] = review
        if review["verdict"] != "pass":
            raise Stop("Setup review blocked: " + review["summary"])
        message = "Relocate protected regression examples" if repair else "Register a baseline regression example"
        if not paths:
            return record.finish("ready", candidate_tree=tree, commit=base, files_modified=[], verification="behavioral")
        commit = repo.commit(tree, base, message, checkout)
        state.update(candidate_tree=tree, pending_commit=commit, files_modified=paths, verification="behavioral",
                     commit_message=message)
        record.finish("finalizing")
        return self._finalize(record, repo)

    def _offer_setup(self, repo, record, paths, check):
        state = record.state
        checkout, base = Path(state["checkout"]), state["base"]
        tree, actual = repo.candidate(checkout, state["branch"], base, paths)
        scope = state.get("assertion_scope")
        if scope and repo.head(tree + ":" + scope["module"]) != scope["blob"]:
            raise Stop("The staged harness differs from its described assertion. Setup stopped before approval.")
        diff = self._record_diff(record, repo, checkout)
        if paths != actual or diff != repo.diff(base, tree, complete=True):
            raise Stop("The generated setup does not match its complete review diff.")
        state.update(plan=dict(paths=paths, checks=[check.name]), selected_checks=[check.contract()],
                     test_review_tree=tree, test_review_digest=sha256(diff.encode()).hexdigest())
        return record.finish("needs_input", question="Review the setup files and registration before running the checks.")

    @staticmethod
    def _require_method(row, name):
        if (not row["runner_invoked"] or row["code"] != 0 or row["error"] or not row.get("inventory_complete")
                or row.get("unittest_outcomes", {}).get(name, {}).get("status") != "ok"):
            detail = row["error"] or row.get("inventory_diagnostic") or f"exit {row['code']}"
            raise Stop(f"The mandatory check did not record a complete passing result for {name}: {detail}")


class RegressionSetup:
    def __init__(self, ws, project):
        if os.name != "posix":
            raise Stop("Native regression setup needs POSIX file locking on this host.")
        self.ws, self.project = ws, project
        self.entry = ws.project(project)
        self.config = self.entry["config"]
        self.owner = ws.engine(project)
        self.repo = self.owner.repository(self.owner.cfg.repo)
        if self.config.resolve() == self.repo.root or self.repo.root in self.config.resolve().parents:
            raise Stop("Save the trusted project registration outside the target checkout before setup.")
        identity = digest([project, str(self.config), self.owner.identity])
        self.area = self.owner.cfg.storage / "setup" / identity
        self.pointer = self.area / "current.json"

    def _check_binding(self):
        projects = self.ws.projects()
        owners = [entry["id"] for entry in projects if entry["config"] == self.config]
        if owners != [self.project]:
            raise Stop("Setup needs a registration belonging only to this project. The project list changed or shares this configuration.")

    def current(self):
        if not self.pointer.exists():
            return None
        manifest = load(self.pointer)
        if not re.fullmatch(r"[0-9]{8}-[0-9]{6}-[0-9a-f]{10}", manifest["id"]):
            raise Stop("Invalid setup record identity.")
        record = load(self.area / "runs" / manifest["id"] / "run.json")
        return record

    def _engine(self, raw, info, model=False):
        cfg = Settings.parse(raw, self.config.parent)
        checks = list(cfg.checks)
        if not checks:
            checks.append(Check.parse(info["draft_check"]))
        # Repair is a fixed migration. It needs no extra write permission in the engine's ordinary edit policy.
        cfg = replace(cfg, storage=self.area, checks=tuple(checks),
                      write=cfg.write if info.get("repair") else (CASES, info["module"]))
        adapter = conversation.load_model(cfg.adapter, cfg.model_options) if model else None
        return SetupEngine(cfg, adapter, self.owner.runner, self.owner.repository)

    def prepare_repair(self):
        return self.prepare("Relocate the registered regression examples and preserve their assertions.", repair=True)

    def prepare(self, behavior, *, repair=False):
        behavior = text(behavior, "Expected behavior", 1200)
        self.area.mkdir(parents=True, exist_ok=True)
        with RUNNER.exclusive(), lock(self.area / "setup.lock"):
            self._check_binding()
            raw = load(self.config)
            cfg = Settings.parse(raw, self.config.parent)
            current = self.current()
            if current and self._activated(current, raw):
                return current
            if cfg != self.owner.cfg:
                raise Stop("Project configuration changed. Reopen setup.")
            base = self.repo.resolve(cfg.base)
            destination = cfg.base if cfg.base.startswith("refs/heads/") else "refs/heads/" + cfg.base
            if self.repo.output("symbolic-ref", "-q", "HEAD", ok=(0, 1)) != destination:
                raise Stop("Setup requires the target checkout to be on the configured project branch.")
            if (current and current["status"] == "ready" and current.get("commit") == base
                    and current["trigger"]["setup"]["original"] == digest(raw)):
                return current
            if (current and current["status"] in ("needs_input", "finalizing", "ready") and current["base"] == base
                    and current["trigger"]["setup"]["original"] == digest(raw)):
                return current
            if repair:
                desired, idx, module, migration = repair_plan(raw, cfg, self.repo, base)
            else:
                desired, idx, module = registration(raw, cfg, self.repo, base)
            final_check = desired["checks"][idx]
            draft_check = raw["checks"][idx] if cfg.checks else {
                k: v for k, v in final_check.items() if k not in ("regression_cases", "case_test_class")}
            if not cfg.checks and module not in self.repo.entries(base):
                draft_check["protected_paths"] = [p for p in draft_check["protected_paths"] if p != module]
            info = dict(project=self.project, config=str(self.config), original=digest(raw), desired=digest(desired),
                        module=module, index=idx, check=final_check["name"], registration=final_check,
                        write=desired["write"], draft_check=draft_check,
                        method=final_check["case_test_class"] + ".test_" + SMOKE)
            if repair:
                info.update(repair=migration, read=desired.get("read", list(cfg.read)), method=migration["methods"][0])
            engine = self._engine(raw, info, model=True)
            result = engine._start(behavior, base, trigger={"setup": info})
            save(self.pointer, {"id": result["id"]})
            return result

    def act(self, key, action, token):
        """All mutations bind the project, draft, config, commit and displayed approval/acceptance token again."""
        if not self.pointer.is_file():
            raise Stop("No setup is pending for this project.")
        with RUNNER.exclusive(), lock(self.area / "setup.lock"):
            self._check_binding()
            state = self.current()
            if not state or state["id"] != key:
                raise Stop("This setup belongs to another project or has been superseded.")
            info = state["trigger"]["setup"]
            raw = load(self.config)
            head = self.repo.resolve(self.owner.cfg.base)
            if (info["project"], info["config"]) != (self.project, str(self.config)):
                raise Stop("Wrong project for this registration.")
            if action == "activate" and token == head and self._activated(state, raw):
                return state
            if digest(raw) != info["original"]:
                raise Stop("Project settings changed since this setup was proposed. Prepare a fresh setup.")
            if action == "restart" and state["status"] == "needs_input" and token == state.get("test_review_tree", key):
                self.pointer.unlink()
                return state
            engine = self._engine(raw, info, model=action in ("approve", "answer"))
            if action == "finish" and state["status"] == "finalizing" and head == state["base"] and token == state["pending_commit"]:
                return engine.resume(key)
            if action in ("approve", "answer"):
                if state["status"] != "needs_input" or head != state["base"]:
                    raise Stop("The start revision or setup state changed.")
                if action == "approve":
                    if not token or token != state.get("test_review_tree"):
                        raise Stop("Approval must name the exact displayed tree.")
                    return engine.resume(key, f"Run reviewed tests {key} {token}")
                if state.get("test_review_tree"):
                    raise Stop("Review the displayed candidate before running checks.")
                return engine.resume(key, text(token, "Behavior clarification", 1200))
            if state["status"] != "ready":
                raise Stop("Setup has no verified candidate to accept.")
            if action == "accept":
                engine.accept(key, state["commit"], preview_id=text(token, "Acceptance preview"))
                return engine.status(key)
            if action != "activate" or token != state["commit"] or head != token:
                raise Stop("Activation requires the exact accepted commit on the configured branch.")
            accepted = engine.status(key)
            # Acceptance may have completed its Git CAS just before interruption. The exact accepted commit
            # and clean destination are independently checked again under the existing checkout locks.
            ref = self.owner.cfg.base
            ref = ref if ref.startswith("refs/heads/") else "refs/heads/" + ref
            persisted = False
            try:
                with self.repo.activation_guard(ref):
                    if (self.repo.head(ref) != token or self.repo.head(token + "^{tree}") != accepted["approved_test_tree"]
                            or self.repo.git("status", "--porcelain", "--untracked-files=all")
                            or engine._operation_in_progress(self.repo)):
                        raise Stop("The accepted setup checkout changed. Activation stopped.")
                    desired = deepcopy(raw)
                    if not desired["checks"]:
                        desired["checks"].append(info["registration"])
                    else:
                        desired["checks"][info["index"]] = info["registration"]
                    # The preview shows the effective scope. Keep the original spelling when it already applies.
                    if "read" in info and info["read"] != list(engine.cfg.read):
                        desired["read"] = info["read"]
                    desired["write"] = info["write"]
                    if digest(desired) != info["desired"]:
                        raise Stop("The registration differs from the reviewed proposal.")
                    Settings.parse(desired, self.config.parent)
                    save(self.area / "activation.json", {"id": key, "commit": token, "tree": accepted["approved_test_tree"]})
                    write_json(self.ws.home, self.config, desired, expected=raw, validate_project=self._check_binding)
                    persisted = True
            except Stop as exc:
                if persisted:
                    raise Stop("Registration settings were saved, but Git guard cleanup could not be confirmed. "
                               + str(exc)) from exc
                raise
            return accepted

    def _accepted_checkout(self, ref):
        destination = ref if ref.startswith("refs/heads/") else "refs/heads/" + ref
        self.repo.require_activation_available(destination)
        if self.repo.output("symbolic-ref", "-q", "HEAD", ok=(0, 1)) != destination:
            raise Stop("The accepted setup branch is not checked out. Review the destination checkout.")
        if self.repo.git("status", "--porcelain", "--untracked-files=no"):
            raise Stop("The branch contains the accepted setup commit, but the index or working files differ. "
                       "This can be local work or an interrupted Accept. Ask the repository owner to inspect "
                       "the branch, index and working files before activating.")

    def _activated(self, state, raw):
        receipt = self.area / "activation.json"
        if (state["status"] != "ready" or not receipt.exists()
                or digest(raw) != state["trigger"]["setup"]["desired"]):
            return False
        commit = state["commit"]
        ref = self.owner.cfg.base
        head = self.repo.resolve(ref)
        if head == commit:
            self._accepted_checkout(ref)
        else:
            self.repo.require_activation_available(ref if ref.startswith("refs/heads/") else "refs/heads/" + ref)
            if not evidence_setup(Settings.parse(raw, self.config.parent), self.repo.entries(head))["ready"]:
                return False
        return (load(receipt) == {"id": state["id"], "commit": commit, "tree": state["approved_test_tree"]}
                and self.repo.head(commit + "^{tree}") == state["approved_test_tree"]
                and self.repo.output("merge-base", commit, head, ok=(0, 1)) == commit)

    def preview(self, state):
        info = state["trigger"]["setup"]
        raw = load(self.config)
        if self._activated(state, raw):
            phase = "active" if self.repo.resolve(self.owner.cfg.base) == state["commit"] else "registered"
            return phase, None
        if digest(raw) != info["original"]:
            return "stale", None
        engine = self._engine(raw, info)
        if state["status"] == "ready":
            report = engine.acceptance_status(state["id"], include_diff=True)
            if report["state"] == "accepted":
                if report["target_head"] != state["commit"]:
                    return "stale", report
                self._accepted_checkout(engine.cfg.base)
                return "accepted", report
            if any(b["code"] == "target_moved" for b in report["blockers"]):
                return "stale", report
            return "ready", report
        if self.repo.resolve(engine.cfg.base) != state["base"]:
            return "stale", None
        return state["status"], None
