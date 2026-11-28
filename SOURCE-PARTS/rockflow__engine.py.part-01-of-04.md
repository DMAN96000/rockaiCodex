# rockflow/engine.py

- File lines: 487
- File SHA-256: eca725accb3d05242f4a989b2c50757800f4ca986bbaa154d5a44dc250468154
- File part: 1 of 4
- Source lines: 1–179
- Part SHA-256: c52adceb00b9fa089a238562cb6c44df7cdae69c46226faf7e72c42467eb8049

Copy only the contents of the code block. Preserve its closing newline.

```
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
```
