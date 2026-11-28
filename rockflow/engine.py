"""One change engine for direct requests and reproducible weekly findings."""
from dataclasses import asdict
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path
import json
import re

from .core import (
    LocalRunner, Record, Result, Stop, load, lock, matches, now, object_keys, run_id, scoped,
    strings, text,
)
from .git import Explorer, GitRepo, edit
from .model import COMMON, ROLES, json_object


class Engine:
    def __init__(self, settings, model, runner=None, repository=GitRepo):
        self.cfg = settings
        self.model = model
        self.runner = runner if runner is not None else LocalRunner()
        self.repository = repository
        self.checks = {check.name: check for check in settings.checks}
        self.cfg.storage.mkdir(mode=0o700, parents=True, exist_ok=True)
        # Bind resumable state to the checked-out project and its configured policy.
        identity = json.dumps(asdict(settings), default=str, sort_keys=True)
        self.policy = sha256(identity.encode()).hexdigest()

    def _ask(self, role, context, explorer, record, validate, *, inspect=False):
        observations = []
        error = ""
        invalid = 0
        for _ in range(7):
            payload = {**context, "observations": observations}
            if error:
                payload["response_error"] = error
            if len(json.dumps(payload, ensure_ascii=True)) > 340000:
                raise Stop(f"{role} exceeded the source context limit")
            record.note("model_call", role=role, adapter=self.model.label)
            try:
                reply = self.model.complete(role, COMMON + "\n\n" + ROLES[role], payload)
            except Stop:
                raise
            except Exception as exc:
                raise Stop(f"{role} model adapter failed ({type(exc).__name__})") from exc
            finally:
                metadata = getattr(self.model, "last_call", None)
                if metadata is not None:
                    record.note("model_transport", **metadata)
            try:
                value = json_object(reply)
                if "inspect" in value:
                    object_keys(value, ("inspect",))
                    if len(observations) >= 5:
                        raise Stop("Inspection budget spent. Return your final response.")
                    inspection = explorer.validate_request(value["inspect"])
                else:
                    if inspect and not explorer.seen:
                        raise Stop("Inspect relevant source before completing this role")
                    validated = validate(value)
            except Stop as exc:
                invalid += 1
                error = str(exc)
                record.note("invalid_response", role=role, error=error)
                if invalid >= 2:
                    raise Stop(f"{role} returned invalid responses: {error}") from exc
                continue
            if "inspect" in value:
                try:
                    observations.append(explorer.inspect(value["inspect"], inspection))
                except (Stop, OSError) as exc:
                    record.note("inspection_failed", role=role, error=str(exc))
                    raise Stop(f"{role} inspection failed: {exc}") from exc
                error = ""
                continue
            record.note("model_result", role=role, files=sorted(explorer.seen))
            return validated
        raise Stop(f"{role} exhausted its model call budget")

    def _plan(self, value):
        if "question" in value or "no_change" in value:
            key = "question" if "question" in value else "no_change"
            object_keys(value, (key,))
            return {key: text(value[key], key)}
        object_keys(value, ("summary", "steps", "paths", "checks"))
        summary = text(value["summary"], "Plan summary")
        steps = strings(value["steps"], "Plan step", 12)
        paths = strings(value["paths"], "Plan path", 40)
        checks = strings(value["checks"], "Planned check", 30)
        if not steps or not paths or len(set(paths)) != len(paths):
            raise Stop("The plan needs concrete steps and unique edit paths")
        if any(not scoped(path, self.cfg.write) or not scoped(path, self.cfg.read) for path in paths):
            raise Stop("Planned path outside the configured read or write scope")
        if not set(checks) <= self.checks.keys():
            raise Stop("The plan named an unconfigured check")
        return {"summary": summary, "steps": steps, "paths": paths, "checks": checks}

    @staticmethod
    def _implementation(value):
        if "question" in value:
            object_keys(value, ("question",))
            return {"question": text(value["question"], "Product question")}
        object_keys(value, ("summary", "edits"))
        text(value["summary"], "Implementation summary")
        if not isinstance(value["edits"], list):
            raise Stop("Implementation edits must be a list")
        return value

    @staticmethod
    def _review(value):
        object_keys(value, ("verdict", "summary", "findings"))
        text(value["summary"], "Review summary")
        verdict, findings = value["verdict"], value["findings"]
        if verdict not in ("pass", "block") or not isinstance(findings, list) or len(findings) > 12:
            raise Stop("Invalid reviewer verdict or findings")
        if (verdict == "block") != bool(findings):
            raise Stop("A blocking review needs concrete findings")
        for finding in findings:
            object_keys(finding, ("path", "issue"))
            text(finding["path"], "Review location", 400)
            text(finding["issue"], "Review issue")
        return value

    def _run_check(self, repo, record, tree, check):
        record.note("check_start", tree=tree, name=check.name, kind=check.kind, argv=check.argv, timeout=check.timeout)
        try:
            with repo.snapshot(tree, record.directory) as snapshot:
                result = self.runner.run(check, snapshot)
            if not isinstance(result, Result) or (result.code is not None and type(result.code) is not int):
                raise Stop("Command runner must return a Result with an integer exit code or None")
            if not isinstance(result.output, str) or not isinstance(result.error, str):
                raise Stop("Command runner output and error must be text")
        except Stop as exc:
            result = Result(None, "", str(exc))
        except Exception as exc:
            result = Result(None, "", f"Command adapter failed ({type(exc).__name__})")
        output = result.output
        if len(output) > 14000:
            output = "[earlier output omitted]\n" + output[-14000:].partition("\n")[2]
        outcome = {
            "name": check.name, "kind": check.kind, "argv": check.argv, "tree": tree,
            "code": result.code, "output": output, "error": result.error[:2000],
            "executed_argv": result.executed_argv,
        }
        record.note("check_result", **outcome)
        return outcome

    def _run_directory(self, key):
        if not re.fullmatch(r"[0-9]{8}-[0-9]{6}-[0-9a-f]{10}|weekly-[0-9a-f]{24}", key):
            raise Stop("Invalid run ID")
        return self.cfg.storage / "runs" / key

    def status_path(self, key):
        return self._run_directory(key) / "run.json"

    def status(self, key):
        try:
            state = load(self.status_path(key))
        except FileNotFoundError as exc:
            raise Stop(f"Unknown run {key}") from exc
        if state.get("policy") != self.policy:
            raise Stop("Run belongs to a different project or configuration")
        return state

    def change(self, request):
        request = text(request, "Change request", 8000)
        base = self.repository(self.cfg.repo).resolve(self.cfg.base)
        return self._start(request, base)

    def _start(self, request, base, *, key=None, forced=(), answers=(), trigger=None):
        fixed_id = key is not None
        key = key or run_id()
        directory = self._run_directory(key)
        directory.mkdir(mode=0o700, parents=True, exist_ok=fixed_id)
        with lock(directory / "run.lock"):
            checkout = directory / "checkout"
            if (directory / "run.json").exists() or checkout.exists():
                raise Stop(f"Artifacts already exist for run {key}")
            record = Record(directory, {
                "id": key, "policy": self.policy, "model": self.model.label, "request": request,
                "status": "running", "base": base, "branch": "rockflow/" + key,
                "checkout": str(checkout), "created": now(), "trigger": trigger,
                "forced_checks": list(forced), "answers": list(answers), "attempts": [],
            })
            repo = self.repository(self.cfg.repo, record)
            record.note("started", branch=record.state["branch"], base=base, model=self.model.label)
            try:
                repo.worktree(checkout, record.state["branch"], base)
                return self._advance(record, repo)
            except KeyboardInterrupt:
                return self._interrupt(record)
            except (Stop, OSError, UnicodeError) as exc:
                return self._failure(record, exc)

    @staticmethod
    def _interrupt(record):
        status = "finalizing" if record.state.get("pending_commit") else "interrupted"
        return record.finish(status, error="Interrupted. The task checkout and records were preserved.")

    @staticmethod
    def _failure(record, exc):
        status = "finalizing" if record.state.get("pending_commit") else "blocked"
        return record.finish(status, error=str(exc)[:4000])

    @staticmethod
    def _question(record, question):
        answers = record.state["answers"]
        if len(answers) >= 3 or any(answer["question"] == question for answer in answers):
            raise Stop("The model could not resolve the product decision within the clarification budget")
        return record.finish("needs_input", question=question)

    def resume(self, key, answer=None):
        directory = self._run_directory(key)
        if not directory.is_dir():
            raise Stop(f"Unknown run {key}")
        with lock(directory / "run.lock"):
            state = self.status(key)
            record = Record(directory, state)
            repo = self.repository(self.cfg.repo, record)
            try:
                if state["status"] == "finalizing" and answer is None:
                    return self._finalize(record, repo)
                if state["status"] != "needs_input" or answer is None:
                    raise Stop("Supply an answer for needs_input, or use retry to start from a preserved base")
                reply = text(answer, "Product answer")
                state["answers"].append({"question": state.pop("question"), "answer": reply})
                record.finish("running", error="")
                return self._advance(record, repo)
            except KeyboardInterrupt:
                return self._interrupt(record)
            except (Stop, OSError, UnicodeError) as exc:
                if state["status"] in ("running", "finalizing"):
                    return self._failure(record, exc)
                raise

    def retry(self, key):
        directory = self._run_directory(key)
        if not directory.is_dir():
            raise Stop(f"Unknown run {key}")
        with lock(directory / "run.lock"):
            state = self.status(key)
            if state["status"] not in ("running", "interrupted", "blocked"):
                raise Stop("Retry is available for blocked or interrupted runs")
            return self._start(
                state["request"], state["base"], forced=state["forced_checks"], answers=state["answers"],
                trigger={**(state["trigger"] or {}), "retry_of": key},
            )

    def _advance(self, record, repo):
        state = record.state
        checkout = Path(state["checkout"])
        request = state["request"]
        trigger = state.get("trigger") or {}
        shared = {
            "request": request, "answers": state["answers"],
            "observed_failure": {key: trigger[key] for key in ("check", "path", "failure_line", "evidence") if key in trigger},
        }
        # A model sees the check catalog and work policy, never arbitrary shell execution.
        check_catalog = [{"name": check.name, "kind": check.kind, "always": check.always} for check in self.checks.values()]
        plan = state.get("plan")
        if plan is None:
            repo.candidate(checkout, state["branch"], state["base"], ())
            explorer = Explorer(repo, record, self.cfg.read, request, cwd=checkout)
            plan = self._ask("plan", {
                **shared, "repository": explorer.overview(), "write_scope": self.cfg.write,
                "checks": check_catalog, "required_checks": state["forced_checks"],
            }, explorer, record, self._plan, inspect=True)
            if "question" in plan:
                return self._question(record, plan["question"])
            if "no_change" in plan:
                if state["forced_checks"]:
                    raise Stop("The proposed no-op does not address the observed weekly failure")
                return record.finish("no_change", summary=plan["no_change"], verification="not_run")
            state["plan"] = plan
            record.note("planned", plan=plan)
        required = set(plan["checks"]) | set(state["forced_checks"])
        selected = [check for check in self.checks.values() if check.always or check.name in required]
        for check in selected:
            if any(matches(path, check.protected_paths) for path in plan["paths"]):
                raise Stop(f"The plan touches files protected by check {check.name}")

        while len(state["attempts"]) <= self.cfg.corrections:
            _, previous_paths = repo.candidate(checkout, state["branch"], state["base"], plan["paths"])
            explorer = Explorer(repo, record, self.cfg.read, request, cwd=checkout)
            reply = self._ask("implement", {
                **shared, "plan": plan, "repository": explorer.overview(),
                "staged_paths": previous_paths, "feedback": state.get("feedback"),
            }, explorer, record, self._implementation, inspect=True)
            if "question" in reply:
                return self._question(record, reply["question"])
            attempt = {"number": len(state["attempts"]) + 1, "summary": reply["summary"]}
            state["attempts"].append(attempt)
            record.note("edit_start", attempt=attempt["number"], summary=reply["summary"])
            try:
                attempt["edited"] = edit(repo, checkout, reply["edits"], plan["paths"], self.cfg.write)
            except Stop as exc:
                attempt["edits_rejected"] = str(exc)
                state["feedback"] = {"edit_error": str(exc)}
                record.note("edits_rejected", error=str(exc))
                continue
            tree, paths = repo.candidate(checkout, state["branch"], state["base"], plan["paths"])
            attempt.update(tree=tree, paths=paths)
            if not paths:
                state["feedback"] = {"edit_error": "There is no change to verify"}
                record.note("empty_candidate")
                continue
            diff = repo.diff("--cached", cwd=checkout)
            with (record.directory / "candidate.diff").open("w", encoding="utf-8", newline="") as stream:
                stream.write(diff)
            record.note("candidate", tree=tree, paths=paths)
            results = []
            attempt["checks"] = results
            for check in selected:
                result = self._run_check(repo, record, tree, check)
                if check.name in state["forced_checks"] and check.failure_line in result["output"].splitlines():
                    result["failure_marker_present"] = True
                    record.note("defect_marker_present", name=check.name, marker=check.failure_line)
                results.append(result)
                record.note("verification_progress", done=len(results), total=len(selected))
            if repo.candidate(checkout, state["branch"], state["base"], plan["paths"]) != (tree, paths):
                raise Stop("The task tree changed while checks ran")
            failures = [
                result for result in results
                if result["code"] != 0 or result["error"] or result.get("failure_marker_present")
            ]
            if failures:
                state["feedback"] = {"failed_checks": failures}
                record.note("verification_failed", names=[check["name"] for check in failures])
                continue
            explorer = Explorer(repo, record, self.cfg.read, request, tree=tree)
            review = self._ask("review", {
                **shared, "diff": diff, "checks": results, "repository": explorer.overview(),
            }, explorer, record, self._review)
            attempt["review"] = review
            record.note("reviewed", **review)
            if review["verdict"] == "block":
                state["feedback"] = {"review": review}
                record.note("correction_required")
                continue
            if repo.candidate(checkout, state["branch"], state["base"], plan["paths"]) != (tree, paths):
                raise Stop("The task tree changed after verification")
            repo.git("diff", "--cached", "--check", cwd=checkout)
            evidence = "behavioral" if any(check.kind == "behavioral" for check in selected) else (
                "static_only" if selected else "no_checks"
            )
            message = request.splitlines()[0].strip()[:100] or "Apply reviewed application change"
            commit = repo.commit(tree, state["base"], message + "\n", checkout)
            state.update(pending_commit=commit, candidate_tree=tree, files_modified=paths, verification=evidence)
            record.finish("finalizing")
            return self._finalize(record, repo)
        raise Stop("Correction limit reached. See the last verification or review in the run record.")

    def _finalize(self, record, repo):
        state = record.state
        checkout = Path(state["checkout"])
        commit, branch, base = state["pending_commit"], state["branch"], state["base"]
        actual = repo.head("refs/heads/" + branch, checkout)
        if actual == base:
            tree, paths = repo.candidate(checkout, branch, base, state["plan"]["paths"])
            if tree != state["candidate_tree"] or paths != state["files_modified"]:
                raise Stop("The candidate changed before the branch could be finalized")
            repo.update_task_branch(branch, commit, base)
        elif actual != commit:
            raise Stop("The task branch was moved externally")
        if repo.head(commit + "^{tree}", checkout) != state["candidate_tree"]:
            raise Stop("Commit differs from the reviewed tree")
        state.pop("pending_commit")
        state.pop("feedback", None)
        return record.finish("ready", commit=commit, error="")

    def weekly(self):
        area = self.cfg.storage / "weekly"
        area.mkdir(mode=0o700, exist_ok=True)
        with lock(area / "weekly.lock"):
            head = self.repository(self.cfg.repo).resolve(self.cfg.base)
            digest = sha256((self.policy + head).encode()).hexdigest()[:24]
            directory = area / digest
            directory.mkdir(mode=0o700, exist_ok=True)
            state = load(directory / "run.json") if (directory / "run.json").exists() else {
                "status": "running", "base": head, "policy": self.policy, "model": self.model.label,
                "findings": [], "repairs": [], "created": now(),
            }
            if state["status"] == "reviewed":
                for repair in state["repairs"]:
                    repair["status"] = self.status(repair["id"])["status"]
                return state
            record = Record(directory, state)
            repo = self.repository(self.cfg.repo, record)
            try:
                return self._weekly(record, repo, head)
            except KeyboardInterrupt:
                return record.finish("interrupted", error="Interrupted; rerun weekly to recover.")
            except (Stop, OSError, UnicodeError) as exc:
                return record.finish("blocked", error=str(exc)[:4000])

    def _weekly(self, record, repo, head):
        state = record.state
        if "review" not in state:
            since = (datetime.now(timezone.utc) - timedelta(days=self.cfg.lookback_days)).isoformat()
            start, all_paths = repo.recent(head, since)
            paths = [path for path in all_paths if scoped(path, self.cfg.read)]
            state.update(range_start=start, changed_paths=paths, lookback_days=self.cfg.lookback_days)
            record.finish("running", error="")
            if not paths:
                return record.finish("reviewed", summary="No in-scope files changed in the review window.")
            plans = {
                check.name: [path for path in paths if matches(path, check.weekly_paths)]
                for check in self.checks.values() if check.weekly_paths
            }
            evidence = {}
            state["reproductions"] = {}
            for name, covered_paths in plans.items():
                if not covered_paths:
                    continue
                check = self.checks[name]
                results = [self._run_check(repo, record, head, check) for _ in range(2)]
                confirmed = all(
                    result["code"] == check.failure_code and not result["error"]
                    and check.failure_line in result["output"].splitlines()
                    for result in results
                )
                state["reproductions"][name] = {"confirmed": confirmed, "runs": results}
                record.note("reproduction", name=name, confirmed=confirmed)
                if confirmed:
                    evidence[name] = {
                        "paths": covered_paths, "failure_line": check.failure_line,
                    }
            explorer = Explorer(repo, record, self.cfg.read, " ".join(paths[:60]), tree=head)
            diff = repo.diff(start, head, paths=paths[:60], limit=48000, truncate=True)
            review = self._ask("weekly", {
                "range": {"start": start, "head": head, "lookback_days": self.cfg.lookback_days},
                "changed_paths": paths[:200], "changed_path_count": len(paths),
                "paths_in_diff": paths[:60], "diff": diff,
                "reproductions": {
                    name: {
                        "confirmed": reproduction["confirmed"],
                        "runs": [{**result, "output": result["output"][-1500:]} for result in reproduction["runs"]],
                    }
                    for name, reproduction in state["reproductions"].items()
                },
                "confirmed": {name: {"paths": data["paths"][:200], "failure_line": data["failure_line"]}
                              for name, data in evidence.items()},
                "repository": explorer.overview(),
            }, explorer, record, lambda value: self._weekly_review(value, evidence))
            state["review"] = review
            state["findings"] = review["findings"]
            record.note("weekly_reviewed", **review)
        completed = {repair["check"] for repair in state["repairs"]}
        for finding in state["findings"][:self.cfg.max_weekly_repairs]:
            check_name = finding["check"]
            if check_name in completed:
                continue
            key = "weekly-" + sha256((self.policy + head + "\0" + check_name).encode()).hexdigest()[:24]
            if (self._run_directory(key) / "run.json").exists():
                run = self.status(key)
            else:
                check = self.checks[check_name]
                trigger = {
                    "weekly_record": str(record.path), "check": check_name, "path": finding["path"],
                    "failure_line": check.failure_line, "evidence": finding["evidence"],
                }
                run = self._start(finding["task"], head, key=key, forced=(check_name,), trigger=trigger)
            state["repairs"].append({"check": check_name, "id": key, "status": run["status"]})
            record.note("weekly_repair", **state["repairs"][-1])
        return record.finish(
            "reviewed", summary=state["review"]["summary"], error="",
            deferred_findings=state["findings"][self.cfg.max_weekly_repairs:],
        )

    @staticmethod
    def _weekly_review(value, evidence):
        object_keys(value, ("summary", "findings"))
        text(value["summary"], "Weekly summary")
        findings = value["findings"]
        if not isinstance(findings, list) or len(findings) > 12:
            raise Stop("Weekly findings must be a list of at most twelve entries")
        seen = set()
        for item in findings:
            object_keys(item, ("check", "path", "task", "evidence"))
            name = text(item["check"], "Reproduction name", 80)
            path = text(item["path"], "Affected path", 400)
            text(item["task"], "Repair request", 8000)
            text(item["evidence"], "Reproduction link to behavior")
            if name in seen or name not in evidence or path not in evidence[name]["paths"]:
                raise Stop("Finding lacks a unique, matching repeated behavioral reproduction")
            seen.add(name)
        return value
