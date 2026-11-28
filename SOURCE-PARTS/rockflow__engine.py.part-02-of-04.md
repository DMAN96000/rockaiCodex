# rockflow/engine.py

- File lines: 487
- File SHA-256: eca725accb3d05242f4a989b2c50757800f4ca986bbaa154d5a44dc250468154
- File part: 2 of 4
- Source lines: 180–331
- Part SHA-256: 468558e638eeefd0f8d1f4b3e38e45871527805692b3fa4823a9cc7c9c2dba98

Copy only the contents of the code block. Preserve its closing newline.

```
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
```
