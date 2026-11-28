# scripts/smoke.py

- File lines: 216
- File SHA-256: f538c26893def6088fd885be239630b22d52eb74c3c8cf13a14cffa583c98fd0
- File part: 2 of 2
- Source lines: 177–216
- Part SHA-256: 26672749a163445634b9db0f87e3314d3cc5cb03c30fc2db79b8281a302c000d

Copy only the contents of the code block. Preserve its closing newline.

```
            require(adapter.models["review"] not in {adapter.models["plan"], adapter.models["implement"]},
                    "Configure a separate reviewer model label for the live smoke test.")
        else:
            require(not worktrees and args.model_options is None and FAKE.is_file(),
                    "Offline mode uses the bundled fake runner and disposable fixtures.")
        if args.check:
            for path in worktrees:
                worktree_evidence(path)
            if args.mode == "live":
                adapter._environment()
            print("Prerequisites passed. No inference was attempted.")
            return 0
        directory = Path(tempfile.mkdtemp(prefix="rockflow-smoke-", dir="/tmp")).resolve()
        print(f"Artifacts retained under {directory}. Remove that exact directory when finished.", flush=True)
        if args.mode == "offline":
            runner_config = directory / "runner.json"
            write_json(runner_config, {"mode": "smoke"})
            options = {
                "interpreter": sys.executable, "runner": str(FAKE), "config_path": str(runner_config),
                "models": {"plan": "offline-implementer", "implement": "offline-implementer",
                           "review": "offline-reviewer", "weekly": "offline-implementer"},
            }
        before = capture_worktrees(worktrees, directory, "before")
        try:
            run_smoke(directory, options)
        finally:
            after = capture_worktrees(worktrees, directory, "after")
            require(before == after, "A monitored worktree changed. Compare the retained before/after files.")
        print("Offline smoke passed with scripted replies." if args.mode == "offline"
              else "Configured runner smoke passed with a verified local task commit.")
        return 0
    except Stop as exc:
        print(f"Smoke blocked: {exc}", file=sys.stderr)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print(f"Smoke blocked: {type(exc).__name__}. Check the supplied paths and retained diagnostics.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
```
