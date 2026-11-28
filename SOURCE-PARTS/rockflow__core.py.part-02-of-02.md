# rockflow/core.py

- File lines: 305
- File SHA-256: 87a3b839aaadf3b7b4b76df5a7f55c599aed6cf4b6a1dfc14162fe433befc005
- File part: 2 of 2
- Source lines: 235–305
- Part SHA-256: 4e07aa8cfd621076d225e56f336eba36184a459c1d82a04e749f12d25dd5b12b

Copy only the contents of the code block. Preserve its closing newline.

```
            number(raw.get("max_weekly_repairs", 2), 1, 10, "max_weekly_repairs"),
            text(raw.get("adapter", ""), "adapter") if "adapter" in raw else "", options,
        )


@dataclass(frozen=True)
class Result:
    code: Optional[int]
    output: str
    error: str = ""
    executed_argv: tuple[str, ...] = ()


class CommandRunner(Protocol):
    def run(self, check: Check, cwd: Path) -> Result: ...


def capture(argv, cwd, timeout, env, *, input_text=None, limit=12000):
    """Spool output to disk and tear down a POSIX process group on exit."""
    with tempfile.TemporaryFile() as output:
        with subprocess.Popen(
            argv, cwd=cwd, env=env, stdin=subprocess.PIPE if input_text is not None else subprocess.DEVNULL,
            stdout=output, stderr=subprocess.STDOUT, start_new_session=os.name == "posix",
        ) as proc:
            try:
                proc.communicate(None if input_text is None else input_text.encode("utf-8"), timeout=timeout)
                error = ""
            except subprocess.TimeoutExpired:
                error = f"Timed out after {timeout} seconds"
            finally:
                if os.name == "posix":
                    try:
                        os.killpg(proc.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                elif proc.poll() is None:
                    proc.kill()
                proc.wait()
        size = output.seek(0, os.SEEK_END)
        output.seek(max(0, size - limit))
        report = output.read().decode("utf-8", errors="replace")
        if size > limit:
            # Discard the partial first line so it cannot become a false evidence marker.
            report = "[earlier output omitted]\n" + report.partition("\n")[2]
        return Result(None if error else proc.returncode, report, error, tuple(argv))


class LocalRunner:
    """Run operator-selected tests from a throwaway export of a trusted checkout."""

    def run(self, check, cwd):
        # Keep tool discovery and platform basics. Work adapters own any extra credentials.
        inherited = {"PATH", "PATHEXT", "SYSTEMROOT", "WINDIR", "COMSPEC", "LANG", "LC_ALL"}
        env = {key: value for key, value in os.environ.items() if key.upper() in inherited}
        with tempfile.TemporaryDirectory(prefix="rockflow-test-", dir=cwd.parent) as scratch:
            env.update(
                PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1", HOME=scratch, USERPROFILE=scratch,
                TMPDIR=scratch, TMP=scratch, TEMP=scratch,
            )
            argv = tuple(sys.executable if arg == "{python}" else arg for arg in check.argv)
            # Resolve bare executables on the host, before entering the candidate directory.
            executable = argv[0]
            if not Path(executable).is_absolute() and ("/" in executable or "\\" in executable):
                return Result(None, "", "Use a PATH executable or an absolute tool path")
            executable = executable if Path(executable).is_absolute() else shutil.which(executable)
            if not executable or Path(executable).suffix.lower() in (".bat", ".cmd"):
                return Result(None, "", "Executable missing or requires a shell wrapper")
            try:
                return capture((str(Path(executable).resolve()), *argv[1:]), cwd, check.timeout, env)
            except OSError as exc:
                return Result(None, "", str(exc))
```
