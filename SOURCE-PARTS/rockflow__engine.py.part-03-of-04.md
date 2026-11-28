# rockflow/engine.py

- File lines: 487
- File SHA-256: eca725accb3d05242f4a989b2c50757800f4ca986bbaa154d5a44dc250468154
- File part: 3 of 4
- Source lines: 332–482
- Part SHA-256: 47fcc8b9f1306f148ec2f3e162c9c9bc0010d0f47b7909d3865444daab703612

Copy only the contents of the code block. Preserve its closing newline.

```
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
```
