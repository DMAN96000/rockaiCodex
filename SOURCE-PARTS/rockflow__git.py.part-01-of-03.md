# rockflow/git.py

- File lines: 369
- File SHA-256: 4542628551890935ec852375548fbe5c8b69a587b0e103e5c26dae9dbcaa128d
- File part: 1 of 3
- Source lines: 1–187
- Part SHA-256: ff777be2440a42c9ee4e1e1b4e2ab402a7f066e240f36e32479ac8404bfcc584

Copy only the contents of the code block. Preserve its closing newline.

```
"""Local Git adapter and the scoped read/edit operations used by the engine."""
from contextlib import contextmanager
from datetime import datetime
from hashlib import sha256
from pathlib import Path, PurePosixPath
import os
import re
import shutil
import stat
import subprocess
import tempfile

from .core import Stop, matches, number, object_keys, portable_path, scoped, strings, text


def stream_digest(stream):
    digest = sha256()
    for chunk in iter(lambda: stream.read(128 * 1024), b""):
        digest.update(chunk)
    return digest.digest()


class GitRepo:
    def __init__(self, root, record=None):
        self.root = root
        self.record = record
        self.executable = shutil.which("git")
        if not self.executable:
            raise Stop("Git is required")

    def git(self, *args, cwd=None, data=None, env=None, ok=(0,)):
        cwd = cwd or self.root
        argv = (
            self.executable, "-c", f"core.hooksPath={os.devnull}", "-c", "core.fsmonitor=false",
            "-c", "commit.gpgSign=false", "--literal-pathspecs", *args,
        )
        git_env = {key: value for key, value in os.environ.items() if not key.upper().startswith("GIT_")}
        git_env.update(GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0", LC_ALL="C")
        git_env.update(env or {})
        if self.record:
            self.record.note("git", argv=argv, cwd=str(cwd))
        try:
            result = subprocess.run(
                argv, cwd=cwd, input=data if data is not None else b"",
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120, env=git_env,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise Stop(f"Git {args[0]} could not complete: {exc}") from exc
        if self.record:
            self.record.note("git_result", command=args[0], code=result.returncode)
        if result.returncode not in ok:
            error = result.stderr.decode("utf-8", "replace").strip()[-2000:]
            raise Stop(f"Git {args[0]} exited {result.returncode}: {error}")
        return result.stdout

    def output(self, *args, **kwargs):
        return self.git(*args, **kwargs).decode("utf-8", "surrogateescape").rstrip("\n")

    def init(self, branch):
        ref = "refs/heads/" + branch
        self.git("check-ref-format", ref)
        self.git("init")
        self.git("symbolic-ref", "HEAD", ref)

    def resolve(self, branch):
        if Path(self.output("rev-parse", "--show-toplevel")).resolve() != self.root:
            raise Stop("repo must point to the root of the approved Git checkout")
        ref = branch if branch.startswith("refs/") else "refs/heads/" + branch
        if not ref.startswith(("refs/heads/", "refs/remotes/")):
            raise Stop("base must be a local branch or a full remote-tracking ref")
        self.git("check-ref-format", ref)
        return self.output("rev-parse", "--verify", "--end-of-options", ref + "^{commit}")

    def head(self, ref, cwd=None):
        return self.output("rev-parse", "--verify", "--end-of-options", ref, cwd=cwd)

    def worktree(self, path, branch, base):
        self.git("worktree", "add", "--no-track", "-b", branch, str(path), base)

    def entries(self, tree=None, cwd=None):
        if tree is None:
            raw = self.output("ls-files", "--stage", "-z", cwd=cwd)
        else:
            raw = self.output("ls-tree", "-r", "-z", "--full-tree", tree)
        entries = {}
        for entry in raw.rstrip("\0").split("\0"):
            if entry:
                meta, name = entry.split("\t", 1)
                entries[name] = meta.split(" ", 1)[0]
        return entries

    def candidate(self, cwd, branch, base, paths):
        if self.output("symbolic-ref", "-q", "HEAD", cwd=cwd) != "refs/heads/" + branch:
            raise Stop("Task checkout is on an unexpected branch")
        if self.head("HEAD", cwd) != base:
            raise Stop("Task branch moved during the run")
        if self.git("diff", "--name-only", "-z", cwd=cwd) or self.git(
            "ls-files", "--others", "--exclude-standard", "-z", cwd=cwd
        ):
            raise Stop("Task checkout contains unstaged or untracked changes")
        changed = sorted(self.names("diff", "--cached", "--name-only", "--no-renames", "-z", cwd=cwd))
        if not set(changed) <= set(paths):
            raise Stop("Staged changes extend outside the plan")
        return self.output("write-tree", cwd=cwd), changed

    def diff(self, *revisions, cwd=None, paths=(), limit=90000, truncate=False):
        diff = self.git(
            "diff", "--no-ext-diff", "--no-textconv", "--no-color", "--no-renames",
            *revisions, "--", *paths, cwd=cwd,
        ).decode("utf-8", errors="replace")
        if len(diff) > limit:
            if truncate:
                return diff[:limit] + "\n[remaining diff omitted]"
            raise Stop("Candidate diff exceeds review budget. Split the request.")
        return diff

    def names(self, *args, **kwargs):
        return [name for name in self.output(*args, **kwargs).split("\0") if name]

    @contextmanager
    def snapshot(self, tree, directory):
        """Export a fixed tree using a private index and an ordinary checkout."""
        tracked = self.entries(tree)
        for name, mode in tracked.items():
            if mode not in {"100644", "100755"} or not portable_path(name):
                raise Stop("The local check adapter requires portable regular files, including in untouched areas")
            if any(part.casefold() == ".git" for part in name.split("/")):
                raise Stop("Git administration paths are forbidden in check snapshots")
        with tempfile.TemporaryDirectory(prefix="snapshot-", dir=directory) as temp:
            folder = Path(temp)
            checkout = folder / "checkout"
            checkout.mkdir()
            env = {"GIT_INDEX_FILE": str(folder / "index")}
            # A fresh index loaded without sparse checkout has no skip-worktree bits.
            self.git("read-tree", "--no-sparse-checkout", tree, env=env)
            self.git(
                "checkout-index", "--all",
                "--prefix=" + checkout.as_posix() + "/", env=env,
            )
            original = self._snapshot_signature(checkout, tracked)
            yield checkout
            if self._snapshot_signature(checkout, tracked) != original:
                raise Stop("The check modified tracked files in its candidate snapshot")

    @staticmethod
    def _snapshot_signature(checkout, tracked):
        signature = {}
        for name in tracked:
            path = safe_file(checkout, name)
            try:
                mode = path.stat().st_mode
                if not stat.S_ISREG(mode):
                    raise Stop("A check replaced a tracked file with a special entry")
                with path.open("rb") as stream:
                    signature[name] = (stream_digest(stream), mode)
            except FileNotFoundError as exc:
                raise Stop(f"A tracked file is missing from the check snapshot: {name}") from exc
        return signature

    def recent(self, head, since):
        cutoff = int(datetime.fromisoformat(since).timestamp())
        cursor, count, parent = head, 0, None
        # Advance by the first parent at the batch boundary. Date order is not
        # guaranteed, so an older commit cannot terminate the search.
        while cursor and count < 1000:
            history = self.output(
                "rev-list", "--first-parent", "--timestamp", "--parents", "--max-count=1000", cursor, "--",
            )
            cursor = None
            for entry in history.splitlines():
                timestamp, _, *parents = entry.split()
                cursor = parents[0] if parents else None
                if int(timestamp) >= cutoff:
                    parent = cursor
                    count += 1
                    if count == 1000:
                        break
        if not count:
            return None, []
        start = parent or self.output("mktree", data=b"")
        names = self.names("diff", "--name-only", "--no-renames", "-z", start, head)
        return start, [name for name in names if name]

    def commit(self, tree, base, message, cwd):
        return self.output("commit-tree", tree, "-p", base, "-F", "-", cwd=cwd, data=message.encode("utf-8"))

    def update_task_branch(self, branch, commit, base):
```
