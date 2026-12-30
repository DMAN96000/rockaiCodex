"""Local Git adapter and the scoped read/edit operations used by the engine."""
from contextlib import ExitStack, closing, contextmanager
from datetime import datetime
from hashlib import sha256
from pathlib import Path, PurePosixPath
import errno
import json
import os
import re
import shutil
import sqlite3
import stat
import subprocess
import sys
import tempfile
import threading
import time

from .core import Stop, TemporaryFailure, matches, number, object_keys, portable_path, scoped, strings, text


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

    def git(self, *args, cwd=None, data=None, env=None, ok=(0,), max_stdout=None):
        cwd = cwd or self.root
        # check-ignore --stdin accepts raw pathnames and rejects Git's literal pathspec magic.
        pathspec_options = () if args[0] == "check-ignore" else ("--literal-pathspecs",)
        argv = (
            self.executable, "-c", f"core.hooksPath={os.devnull}", "-c", "core.fsmonitor=false",
            "-c", "commit.gpgSign=false", *pathspec_options, *args,
        )
        git_env = {key: value for key, value in os.environ.items() if not key.upper().startswith("GIT_")}
        git_env.update(GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0", LC_ALL="C")
        git_env.update(env or {})
        if self.record:
            self.record.note("git", argv=argv, cwd=str(cwd))
        capped = False
        try:
            if max_stdout is None:
                result = subprocess.run(
                    argv, cwd=cwd, input=data if data is not None else b"",
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120, env=git_env,
                )
            else:
                result, capped = self._bounded_git(argv, cwd, git_env, max_stdout)
        except subprocess.TimeoutExpired as exc:
            raise TemporaryFailure(f"Git {args[0]} timed out") from exc
        except OSError as exc:
            raise Stop(f"Git {args[0]} could not complete: {exc}", category="git_tool") from exc
        if self.record:
            self.record.note("git_result", command=args[0], code=result.returncode, capped=capped)
        if not capped and result.returncode not in ok:
            error = result.stderr.decode("utf-8", "replace").strip()[-2000:]
            raise Stop(f"Git {args[0]} exited {result.returncode}: {error}", category="git_tool")
        return result.stdout

    @staticmethod
    def _bounded_git(argv, cwd, env, limit):
        """Read a bounded prefix. One extra byte signals omitted output."""
        with tempfile.TemporaryFile() as errors, subprocess.Popen(
            argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=errors,
        ) as proc:
            expired = threading.Event()

            def timeout():
                if proc.poll() is None:
                    expired.set()
                    proc.kill()

            timer = threading.Timer(120, timeout)
            timer.start()
            capped = False
            try:
                raw = proc.stdout.read(limit + 1)
                if len(raw) > limit and proc.poll() is None:
                    capped = True
                    proc.kill()
                proc.wait()
            finally:
                timer.cancel()
                if proc.poll() is None:
                    proc.kill()
                timer.join()
            if expired.is_set():
                raise subprocess.TimeoutExpired(argv, 120)
            size = errors.seek(0, os.SEEK_END)
            errors.seek(max(0, size - 2000))
            return subprocess.CompletedProcess(argv, proc.returncode, raw, errors.read()), capped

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
        if re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", branch):
            return self.head(branch + "^{commit}")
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

    def diff(self, *revisions, cwd=None, paths=(), limit=90000, truncate=False, complete=False):
        raw = self.git(
            "diff", "--no-ext-diff", "--no-textconv", "--no-color", "--no-renames",
            *(("--ignore-submodules=none", "--submodule=short") if complete else ()),
            *revisions, "--", *paths, cwd=cwd,
        )
        try:
            diff = raw.decode("utf-8", errors="strict" if complete else "replace")
        except UnicodeDecodeError as exc:
            raise Stop("The diff contains non-UTF-8 data") from exc
        if complete and (re.search(r"^Binary files .* differ$", diff, re.MULTILINE) or "\0" in diff):
            raise Stop("Git cannot display the complete file contents as a text diff")
        if len(diff) > limit:
            if truncate:
                return diff[:limit] + "\n[remaining diff omitted]"
            raise Stop("Candidate diff exceeds review budget. Split the request.", category="diff_size")
        return diff

    WINDOWS = " (only its Windows line ending)"

    def whitespace(self, cwd):
        """What Git finds wrong with the staged lines themselves, "path:line: reason" each: trailing blanks, a leftover conflict marker.
        A line whose only fault is its Windows ending says so: no edit can correct that one."""
        found = self.git("diff", "--cached", "--check", cwd=cwd, ok=(0, 2)).decode("utf-8", "replace").split("\n")
        found = found[:-1] if found[-1] == "" else found
        named = re.compile(r"(.+):\d+: (?:trailing whitespace|space before tab in indent|indent with spaces|tab in indent|new blank line at EOF|leftover conflict marker).*")
        rows = []
        for index, line in enumerate(found):
            if named.fullmatch(line):
                own = found[index + 1] if index + 1 < len(found) else ""
                if line.endswith(": trailing whitespace.") and own.startswith("+") and own.endswith("\r") and own[1:-1] == own[1:-1].rstrip():
                    line = line[:-1] + self.WINDOWS
                rows.append(line)
        return rows or found

    def names(self, *args, **kwargs):
        return [name for name in self.output(*args, **kwargs).split("\0") if name]

    def overlay_tests(self, base, tree, paths, directory):
        """Build a disposable index from base, replacing only named candidate test blobs."""
        with tempfile.TemporaryDirectory(prefix="proof-", dir=directory) as temp:
            env = {"GIT_INDEX_FILE": str(Path(temp) / "index")}
            self.git("read-tree", base, env=env)
            blobs = self.git("ls-tree", "-z", tree, "--", *paths)
            self.git("update-index", "-z", "--index-info", data=blobs, env=env)
            return self.output("write-tree", env=env)

    def compose_tree(self, tree, contents, removed, directory):
        """A disposable tree: tree with the given file contents, and without the removed files. Moves no ref."""
        with tempfile.TemporaryDirectory(prefix="proof-", dir=directory) as temp:
            env = {"GIT_INDEX_FILE": str(Path(temp) / "index")}
            self.git("read-tree", tree, env=env)
            rows = [f"0 {'0' * len(tree)}\t{path}" for path in removed]
            for path, content in contents.items():
                blob = self.git("hash-object", "-w", "--stdin", data=content).decode().strip()
                rows.append(f"100644 {blob}\t{path}")
            if rows:
                self.git("update-index", "-z", "--index-info", data=("\0".join(rows) + "\0").encode(), env=env)
            return self.output("write-tree", env=env)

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

    def require_checkout_locks(self):
        backend = self.output("config", "--get", "extensions.refStorage", ok=(0, 1))
        if backend.lower() not in ("", "files"):
            raise Stop("Acceptance needs a Git files ref store to lock the checked-out HEAD")

    def activation_paths(self, ref):
        self.require_checkout_locks()
        if not ref.startswith("refs/heads/") or self.output("check-ref-format", "--normalize", ref, ok=(0, 1)) != ref:
            raise Stop("Registration activation needs a local branch")
        return [self.root / self.output("rev-parse", "--git-path", name) for name in ("index", "HEAD", ref)]

    def require_activation_available(self, ref):
        guards = [Path(str(path) + ".lock") for path in self.activation_paths(ref)]
        busy = [guard for guard in guards if os.path.lexists(guard)]
        if busy:
            raise Stop(self.checkout_recovery(busy))

    @staticmethod
    def checkout_recovery(guards):
        return ("Git checkout busy or interrupted. Inspect " + ", ".join(str(p) for p in guards) +
                ". Retry after the active Git operation ends. If it persists, ask the repository owner to inspect "
                "lock ownership and checkout consistency. Activation writes registration after file acceptance. "
                "An interrupted Accept may have advanced the branch before the index and working files were updated.")

    @contextmanager
    def activation_guard(self, ref):
        if os.name != "posix":
            raise Stop("Registration activation needs a local POSIX checkout with directory locking.")
        paths = self.activation_paths(ref)
        paths[-1].parent.mkdir(parents=True, exist_ok=True)
        helper = Path(__file__).with_name("activation_guard.py")
        with subprocess.Popen([sys.executable, "-I", str(helper), *(str(p) + ".lock" for p in paths)],
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              start_new_session=True) as guard:
            message = self.checkout_recovery([Path(str(p) + ".lock") for p in paths])
            try:
                if guard.stdout.readline() != b"ready\n":
                    raise Stop(message)
                try:
                    guard.stdin.write(b"B")
                    guard.stdin.flush()
                except BrokenPipeError as exc:
                    raise Stop(message) from exc
                if guard.stdout.readline() != b"pinned\n":
                    raise Stop(message)
                if paths[1].read_bytes().rstrip(b"\n") != b"ref: " + os.fsencode(ref):
                    raise Stop("Destination branch changed. Review registration again.")
                yield
            finally:
                try:
                    guard.stdin.close()
                except BrokenPipeError:
                    pass
                if guard.wait() != 0:
                    detail = guard.stderr.read(512).decode("utf-8", "replace").strip()
                    raise Stop(message + (" " + detail if detail else ""))

    @contextmanager
    def locked_checkout(self, ref):
        """Exclude Git index writers and HEAD switches until the checked-out ref and files agree."""
        self.require_checkout_locks()
        index = self.root / self.output("rev-parse", "--git-path", "index")
        head = self.root / self.output("rev-parse", "--git-path", "HEAD")
        with ExitStack() as guards:
            paths = [index, head]
            for path in paths:
                guard = Path(str(path) + ".lock")
                try:
                    guard.open("xb").close()
                except FileExistsError as exc:
                    raise Stop(self.checkout_recovery([guard])) from exc
                guards.callback(guard.unlink)
            # Git 2.25 symbolic-ref recursively resolves aliases. Verify the immediate HEAD itself.
            if head.read_bytes().rstrip(b"\n") != b"ref: " + os.fsencode(ref):
                raise Stop("Destination branch changed. Preview the candidate again before accepting")
            yield index

    def _stage_fast_forward(self, stage, index, old, new):
        candidate_index = stage / "index"
        shutil.copy2(index, candidate_index)
        env = {"GIT_INDEX_FILE": str(candidate_index)}
        self.git("update-index", "--refresh", env=env)
        self.git("read-tree", "--dry-run", "-m", "-u", old, new, env=env)
        # Materialize Git's two-tree checkout privately. Only changed tracked files need worktree
        # preimages. Git still reads attributes, file modes and sparse-checkout rules from this repo.
        checkout = stage / "files"
        checkout.mkdir()
        changes = self.names("diff", "--raw", "--no-renames", "--ignore-submodules=none", "-z", old, new, "--")
        files = []
        for meta, name in zip(changes[::2], changes[1::2]):
            before, after = meta[1:].split()[:2]
            if not portable_path(name) or any(p.lower() == ".git" for p in PurePosixPath(name).parts):
                raise Stop("Cannot install a nonportable candidate path")
            if {before, after} - {"000000", "100644", "100755"}:
                raise Stop(f"Cannot update a special Git entry: {name}")
            dest = safe_file(self.root, name)
            source = checkout / name
            original = None
            if before != "000000" and dest.exists():
                if not dest.is_file():
                    raise Stop(f"Cannot replace a special tracked file: {name}")
                source.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(dest, source)
                original = _file_signature(source)
            files.append((dest, source, original))
        env["GIT_WORK_TREE"] = str(checkout)
        self.git("update-index", "--ignore-missing", "--refresh", env=env)
        self.git("read-tree", "-m", "-u", old, new, env=env)
        updates = []
        for dest, source, original in files:
            if original is None and not source.exists():  # Outside the sparse checkout.
                continue
            if original is None and dest.exists():
                raise Stop(f"Candidate would overwrite an existing path: {dest.relative_to(self.root)}")
            parent = next(folder for folder in dest.parents if folder.exists())
            scratch = stage if stage.stat().st_dev == parent.stat().st_dev else parent
            updates.append((dest, source if source.exists() else None, original, scratch))
        return candidate_index, updates

    def fast_forward_checkout(self, index, ref, old, new, check_checkout, reflog="RockFlow accept: fast-forward"):
        """Called with the live HEAD and index locked. Prepare the checkout privately before the named-ref CAS."""
        if self.head(ref) != old or self.output("symbolic-ref", "-q", ref, ok=(0, 1)):
            raise Stop("Destination changed. Preview the candidate again before accepting")
        self.git("merge-base", "--is-ancestor", old, new)
        with tempfile.TemporaryDirectory(dir=index.parent, prefix="accept-") as temp, ExitStack() as cleanup:
            stage = Path(temp)
            candidate_index, updates = self._stage_fast_forward(stage, index, old, new)

            # A private per-worktree HEAD lets update-ref take its own locks without releasing the live
            # HEAD.lock. The common ref store (including packed refs and branch reflogs) is the real one.
            common = (self.root / self.output("rev-parse", "--git-common-dir")).resolve()
            (stage / "commondir").write_bytes(os.fsencode(common) + b"\n")
            (stage / "HEAD").write_text("ref: " + ref + "\n", encoding="utf-8")
            ref_env = {"GIT_DIR": str(stage), "GIT_WORK_TREE": str(self.root)}
            head_log = self.root / self.output("rev-parse", "--git-path", "logs/HEAD")
            if head_log.is_file():
                (stage / "logs").mkdir()
                os.link(head_log, stage / "logs/HEAD")
            check_checkout()
            prepared = []
            for number, (dest, source, original, scratch) in enumerate(updates):
                backup = stage / f"original-{number}"
                if scratch != stage:  # A linked worktree can be on a different filesystem from its index.
                    local = Path(cleanup.enter_context(tempfile.TemporaryDirectory(dir=scratch, prefix=".accept-")))
                    backup = local / "original"
                    if source is not None:
                        shutil.copy2(source, local / "candidate")
                        source = local / "candidate"
                prepared.append((dest, source, _file_signature(source) if source else None, original, backup))
            self.git("update-ref", "--no-deref", "-m", reflog, ref, new, old, env=ref_env)
            with ExitStack() as undo:
                # A failed CAS has touched no checkout files. If publication itself fails, restore only our
                # own update. An independent ref writer must never be rewound by recovery.
                undo.callback(self.git, "update-ref", "--no-deref", "-m", "RockFlow: checkout failed",
                              ref, old, new, env=ref_env)
                for dest, source, installed, original, backup in prepared:
                    safe_file(self.root, dest.relative_to(self.root))
                    missing = [folder for folder in dest.parents if not folder.exists()]
                    for folder in reversed(missing):
                        folder.mkdir()
                        undo.callback(_remove_empty_directory, folder)
                    if original is not None:
                        os.replace(dest, backup)
                        undo.callback(_restore_original, backup, dest, index.parent)
                        if backup.is_symlink() or not backup.is_file() or _file_signature(backup) != original:
                            raise Stop(f"Tracked file changed during acceptance: {dest.name}")
                    if source is not None:
                        os.link(source, dest)  # Never overwrite a late ignored/untracked addition.
                        undo.callback(_remove_installed, source, dest, installed)
                os.replace(candidate_index, index)
                undo.pop_all()

    def update_task_branch(self, branch, commit, base):
        if not re.fullmatch(r"rockflow/[0-9]{8}-[0-9]{6}-[0-9a-f]{10}|rockflow/weekly-[0-9a-f]{24}", branch):
            raise Stop("Unexpected task branch name")
        self.git("update-ref", "refs/heads/" + branch, commit, base)


def _file_signature(path):
    with path.open("rb") as stream:
        return stat.S_IMODE(os.fstat(stream.fileno()).st_mode), stream_digest(stream)


def _remove_installed(source, dest, signature):
    # A writer may have replaced or edited this file after installation and before recovery.
    try:
        if not dest.is_symlink() and source.samefile(dest) and _file_signature(dest) == signature:
            dest.unlink()
    except FileNotFoundError:
        pass


def _restore_original(backup, dest, gitdir):
    try:
        os.link(backup, dest, follow_symlinks=False)
    except OSError as exc:
        # Never overwrite a concurrent edit or discard the only copy of the captured file.
        recovery = Path(tempfile.mkdtemp(dir=gitdir, prefix="accept-recovery-")) / "original"
        shutil.move(str(backup), str(recovery))
        raise Stop(f"Could not restore {dest}. Its original contents are saved at {recovery}") from exc


def _remove_empty_directory(path):
    try:
        path.rmdir()
    except OSError as exc:
        if exc.errno not in (errno.ENOTEMPTY, errno.EEXIST):
            raise


def safe_file(root, name):
    path = root / name
    if path.resolve() != path or path.is_symlink():
        raise Stop(f"Linked or noncanonical path: {name}")
    for parent in path.parents:
        if parent == root:
            break
        if parent.is_symlink() or (parent.exists() and not parent.is_dir()):
            raise Stop(f"Linked or non-directory parent: {name}")
    return path


def decode(raw):
    if b"\0" in raw:
        raise Stop("Binary file")
    return raw.decode("utf-8-sig").replace("\r\n", "\n")


def edit(repo, root, edits, plan_paths, scope):
    """Validate the full batch before any I/O that can change the checkout."""
    if not isinstance(edits, list) or len(edits) > 40:
        raise Stop("Expected at most 40 text edits")
    staged = repo.entries(cwd=root)
    contents = {}
    for item in edits:
        object_keys(item, ("path", "old", "new"))
        name = text(item["path"], "Edit path", 400)
        old, new = item["old"], item["new"]
        if any(not isinstance(value, str) or len(value) > 150000 or "\r" in value or "\0" in value for value in (old, new)):
            raise Stop("Edits require bounded LF text")
        if name not in plan_paths or not scoped(name, scope):
            raise Stop(f"Edit outside the plan or write scope: {name}", category="policy")
        path = safe_file(root, name)
        if name not in contents:
            if name in staged and staged[name] not in ("100644", "100755"):
                raise Stop(f"Cannot edit a linked or special Git entry: {name}")
            if path.exists() and (
                name not in staged or not path.is_file() or path.stat().st_size > 300000
            ):
                raise Stop(f"Cannot edit an untracked, oversized, or nonregular file: {name}")
            raw = path.read_bytes() if path.exists() else None
            if raw is not None and b"\r\n" in raw and b"\n" in raw.replace(b"\r\n", b""):
                raise Stop(f"Cannot preserve mixed line endings: {name}")
            mode = stat.S_IMODE(path.stat().st_mode) if raw is not None else 0o644
            contents[name] = (raw, mode, decode(raw) if raw is not None else None)
        raw, mode, before = contents[name]
        if before is None and old == "" and new:
            after = new
        elif before is not None and old and before.count(old) == 1 and new != old:
            after = before.replace(old, new, 1)
        else:
            raise Stop(f"Edit must create a new file or replace one unique match: {name}")
        encoded = after.encode("utf-8")
        if len(encoded) > 300000:
            raise Stop(f"Edited file exceeds size limit: {name}")
        contents[name] = (raw, mode, after)
    new_paths = [name for name in contents if name not in staged]
    if new_paths and repo.git("check-ignore", "--stdin", "-z", data=("\0".join(new_paths) + "\0").encode(),
                                  cwd=root, ok=(0, 1)):
        raise Stop("Cannot create a Git-ignored file in the candidate")
    all_paths = set(staged) | set(contents)
    folded = {name.casefold() for name in all_paths}
    if len(folded) != len(all_paths):
        raise Stop("Case-insensitive file collision")
    for name in contents:
        if any(parent.as_posix().casefold() in folded for parent in PurePosixPath(name).parents):
            raise Stop(f"File and directory paths collide: {name}")
        if name not in staged and any(other.startswith(name.casefold() + "/") for other in folded):
            raise Stop(f"File and directory paths collide: {name}")
    try:
        for name, (raw, mode, after) in contents.items():
            path = safe_file(root, name)
            if raw is not None and b"\r\n" in raw and b"\n" not in raw.replace(b"\r\n", b""):
                after = after.replace("\n", "\r\n")
            bom = b"\xef\xbb\xbf" if raw is not None and raw.startswith(b"\xef\xbb\xbf") else b""
            path.parent.mkdir(parents=True, exist_ok=True)
            fd, temp = tempfile.mkstemp(prefix=".edit-", dir=path.parent)
            try:
                with os.fdopen(fd, "wb") as stream:
                    stream.write(bom + after.encode("utf-8"))
                os.chmod(temp, mode)
                os.replace(temp, path)
            finally:
                Path(temp).unlink(missing_ok=True)
        if contents:
            repo.git("add", "--", *contents, cwd=root)
    except (Stop, OSError) as exc:
        exc.mid_write = True  # Files of this batch may be in place and never staged. The caller records that.
        raise
    return list(contents)


# What Explorer.source_map reads: definitions at the start of a line's code, and the test files among importers.
DEFINITION = re.compile(r"^([ \t]*)(?:(?:export|default|async|static|public|private)[ \t]+)*"
                        r"(?:def|class|function\*?|interface)[ \t]+([A-Za-z_$][\w$]*)", re.M)
SCRIPTS = (".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx")
TEST_FILE = re.compile(r"(?:^|/)(?:tests?|__tests__)/|(?:^|/)test_[^/]*$|[._]test\.[^/]+$|\.spec\.[^/]+$")


SQLITE = b"SQLite format 3\0"
DATABASES = (".db", ".sqlite", ".sqlite3", ".db3")
BINARY_DATA = (".parquet", ".xlsx", ".xls", ".feather", ".duckdb", ".pkl", ".mdb", ".accdb", *DATABASES)
DATABASE_BYTES = 64 * 1024 * 1024
DATABASE_SECONDS = 5  # For one statement: a small damaged file can describe an endless table.
COUNTED_ROWS = 1000000


class _Selection(Stop):
    """A table or column that is not there. It says nothing against the file."""


class Explorer:
    MAP_CHARS, MAP_FILES = 700, 8
    GREP_BYTES = 512 * 1024
    GREP_BATCHES = 16

    def __init__(self, repo, record, scope, request, *, tree=None, cwd=None, excluded=(), local_read=()):
        self.repo = repo
        self.record = record
        self.tree = tree
        self.cwd = cwd
        tracked = repo.entries(tree, cwd)
        self.files = {
            path for path, mode in tracked.items()
            if mode in ("100644", "100755") and scoped(path, scope) and not matches(path, excluded)
        }
        self.full_search_scope = len(self.files) == len(tracked)
        self.local_files = {name for name in local_read if name not in tracked and scoped(name, scope)
                            and not matches(name, excluded)}
        self.approved = self.files.intersection(local_read)  # Committed, and named there too: a database among them may be opened.
        self.journaled = {name for name in self.approved if {name + "-wal", name + "-journal"}.intersection(tracked)}
        self.unopened = {}  # {path: why} of data that is there and could not be read.
        words = re.findall(r"[a-z0-9_]{3,}", request.lower())

        def rank(path):
            name = Path(path).name.lower()
            conventions = name in ("agents.md", "readme.md", "pyproject.toml", "package.json", "makefile")
            return (not conventions, -sum(word in path.lower() for word in words), path.count("/"), path)

        self.collection = sorted(self.files | self.local_files, key=rank)
        self.seen = set()
        self.described = set()  # Files whose source_map entry the caller still has.
        self._definitions = {}
        self.supplied = ()  # The observations the engine read for a request before its first call.
        self.supplied_reads = ()  # What it read them with.
        self.searches = []
        self.windows = []  # The reads a request was given: these and the ones it asked for.

    def overview(self):
        overview = {"count": len(self.collection), "paths": self.collection[:160]}
        if self.local_files:
            overview["local_read_only"] = sorted(self.local_files)
        if self.approved:
            overview["committed_local_read"] = sorted(self.approved)
        return overview

    @staticmethod
    def validate_request(request):
        object_keys(request, (), ("reads", "queries", "path_filters", "search_paths", "path_offset"))
        notices, errors, continuation = [], [], {}

        def read(item):
            if isinstance(item, str):
                item = {"path": item}
            object_keys(item, ("path",), ("start", "lines", "column", "table", "columns"))
            name = text(item["path"], "Read path", 402).removeprefix("./")
            start = Explorer._integer(item.get("start", 1), 1, 1000000, "First line")
            column = Explorer._integer(item.get("column", 1), 1, 500001, "First column")
            lines = Explorer._integer(item.get("lines", 120), 1, 240, "Lines", clamp=True)
            if lines == 240 and item.get("lines") not in (None, 240, "240"):
                notices.append(f"{name}: reads return at most 240 lines per excerpt. Use the returned cursor.")
            table = {"table": text(item["table"], "SQLite table name", 255)} if "table" in item else {}
            if item.get("columns"):
                if not table:
                    raise Stop("Name the table whose columns you want")
                table["columns"] = tuple(strings([*item["columns"]] if isinstance(item["columns"], tuple) else item["columns"], "Column name", 40))
            return {"path": name, "start": start, "lines": lines, "column": column, **table}

        def literal(item):
            query = text(item, "Search query", 160)
            if "\n" in query or "\r" in query:
                raise Stop("Search requires a short, single-line literal")
            return query

        def search_path(item):
            name = text(item, "Search path", 402).removeprefix("./")
            if not portable_path(name):
                raise Stop("Search paths must be portable repository-relative paths", category="policy")
            return name

        def batch(key, limit, normalize, singletons):
            items = request.get(key, [])
            if isinstance(items, singletons):
                items = [items]
            if not isinstance(items, list):
                errors.append((f"{key} must be a list", "invalid_response"))
                return []
            values, seen = [], set()
            # Only inspect a bounded prefix even when the parsed model reply was very large.
            for index, item in enumerate(items[:limit * 3], 1):
                try:
                    value = normalize(item)
                except Stop as exc:
                    errors.append((f"{key}[{index}]: {exc}", exc.category))
                    continue
                identity = tuple(value.items()) if isinstance(value, dict) else value
                if identity not in seen:
                    values.append(value)
                    seen.add(identity)
            if len(items) > limit * 3:
                notices.append(f"{key}: ignored items beyond the first {limit * 3}. Submit smaller batches.")
            if len(values) > limit:
                notices.append(f"{key}: inspected {limit} items. Use continuation for the deferred items.")
                continuation[key] = values[limit:]
            return values[:limit]

        result = {
            "reads": batch("reads", 8, read, (str, dict)),
            "queries": batch("queries", 5, literal, (str,)),
            "path_filters": batch("path_filters", 5, lambda value: text(value, "Path filter", 400), (str,)),
            "search_paths": batch("search_paths", 8, search_path, (str,)),
            "path_offset": 0,
        }
        try:
            result["path_offset"] = Explorer._integer(request.get("path_offset", 0), 0, 10000000, "Path offset")
        except Stop as exc:
            errors.append((str(exc), exc.category))
            result["path_filters"] = []
            continuation.pop("path_filters", None)
        if "search_paths" in request and not result["search_paths"]:
            if request["search_paths"] != [] and result["queries"]:
                # An invalid narrowing must not turn into a whole-repository search.
                errors.append(("Search skipped because no valid search_paths were supplied.", "policy"))
                result["queries"] = []
                continuation.pop("queries", None)
        if not any(result[key] for key in ("reads", "queries", "path_filters")):
            if errors:
                raise Stop(errors[0][0], category=errors[0][1])
            raise Stop("Request at least one read, query, or path filter")
        deferred_paths = continuation.pop("search_paths", [])
        if "queries" in continuation and result["search_paths"]:
            continuation["search_paths"] = result["search_paths"]
        if deferred_paths:
            result["deferred_search_paths"] = deferred_paths
        if "path_filters" in continuation and result["path_offset"]:
            continuation["path_offset"] = result["path_offset"]
        if notices or errors:
            result["notices"] = notices[:16] + [message for message, _ in errors[:8]]
        if continuation:
            result["continuation"] = continuation
        return result

    @staticmethod
    def _integer(value, low, high, label, *, clamp=False):
        if isinstance(value, str) and re.fullmatch(r"[0-9]{1,10}", value.strip()):
            value = int(value.strip())
        if clamp and type(value) is int and value > high:
            value = high
        return number(value, low, high, label)

    def _local_text(self, name, table, columns=()):
        path = safe_file(self.repo.root, name)
        if not path.is_file() or path.stat().st_nlink != 1:
            raise Stop("Local input must be an existing regular file with no links")
        with path.open("rb") as stream:
            if stream.read(16) != SQLITE:
                if table:
                    raise Stop("Table reads require a local SQLite database")
                stream.seek(0)
                raw = stream.read(500001)
                if len(raw) > 500000:
                    raise Stop("Local text exceeds the source read limit")
                return decode(raw)
        # Immutable mode reads a stationary main database without creating journal/SHM files.
        if any(Path(str(path) + suffix).exists() for suffix in ("-wal", "-journal")):
            raise Stop("Use a closed SQLite snapshot without a WAL or rollback journal")
        return self._database(path, table, columns)

    @staticmethod
    def _database(path, table, wanted=()):
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
            started = [time.monotonic()]
            db.set_progress_handler(lambda: time.monotonic() - started[0] > DATABASE_SECONDS, 10000)
            db.execute("PRAGMA trusted_schema=OFF")
            if table:
                # Only ordinary tables and stored columns; never accept SQL from the model.
                entry = db.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone()
                if not entry or not isinstance(entry[0], str) or not re.match(r"CREATE\s+TABLE\s", entry[0], re.I):
                    raise _Selection("Select an ordinary table from the database schema")
                quoted = '"' + table.replace('"', '""') + '"'
                # table_xinfo also lists generated columns. A SQLite that does not know it returns nothing.
                every = [row[1] for row in db.execute(f"PRAGMA table_xinfo({quoted})").fetchmany(2000) if row[6] != 1] or [
                    row[1] for row in db.execute(f"PRAGMA table_info({quoted})").fetchmany(2000)]
                unknown = [column for column in wanted if column not in every]
                if unknown:
                    raise _Selection("The table has no column " + ", ".join(unknown)[:200])
                columns = list(dict.fromkeys(wanted) if wanted else every)[:12]
                left = [column for column in every if column not in columns]
                expressions = []
                for column in columns:
                    field = '"' + column.replace('"', '""') + '"'
                    expressions.append(f"CASE WHEN typeof({field})='blob' THEN '[blob]' "
                                       f"ELSE substr({field},1,200) END")
                rows = db.execute(f"SELECT {', '.join(expressions)} FROM {quoted} LIMIT 25").fetchall()
                started[0] = time.monotonic()
                try:
                    count = db.execute(f"SELECT count(*) FROM (SELECT 1 FROM {quoted} LIMIT {COUNTED_ROWS + 1})").fetchone()[0]
                    count = f"{count} rows" if count <= COUNTED_ROWS else f"more than {COUNTED_ROWS} rows"
                except sqlite3.OperationalError:
                    count = "an unknown number of rows"
                return "\n".join([f"Sample: up to 25 rows, 12 columns, 200 characters per value. The table has {count} and {len(every)} columns",
                                  *(["Columns not shown, ask for them with \"columns\": " + json.dumps(left)[:4000]] if left else []),
                                  json.dumps(columns), *(json.dumps(row) for row in rows)])
            rows = db.execute("SELECT substr(sql,1,2000) FROM sqlite_master "
                              "WHERE typeof(sql)='text' ORDER BY name LIMIT 101").fetchall()
        lines = [str(row[0]) for row in rows[:100]]
        if len(rows) > 100:
            lines.append("[remaining schema entries omitted]")
        return "SQLite schema (first 100 objects, up to 2000 characters each)\n" + "\n".join(lines)

    def _committed_database(self, name, raw, item):
        """The schema or a table of a committed SQLite file, at the revision this request reads. None when it is no such file.

        Only a file that the project also names in local_read is opened. It is copied out of Git and read there, never in the checkout."""
        if raw is None:
            if name.lower().endswith(DATABASES):
                raise Stop(f"it is there, but larger than the {DATABASE_BYTES // 1024 // 1024} MB that RockFlow opens")
            return None
        if not raw.startswith(SQLITE):
            if item.get("table"):
                raise Stop("Table reads require an approved SQLite database")
            return None
        if name not in self.approved:
            raise Stop('it is there, a SQLite database that the project has not approved for reading. Its owner approves it by naming '
                       'it in "local_read" in the project\'s settings')
        if name in self.journaled:
            raise Stop("Use a closed SQLite snapshot without a WAL or rollback journal: one is committed beside it")
        with tempfile.TemporaryDirectory(prefix="rockflow-data-") as folder:
            copy = Path(folder) / "data"
            copy.write_bytes(raw)
            return self._database(copy, item.get("table"), item.get("columns", ()))

    def _read(self, item, char_limit):
        name, start, column = item["path"], item["start"], item["column"]
        if name in self.local_files:
            try:
                contents = self._local_text(name, item.get("table"), item.get("columns", ()))
            except (Stop, OSError, ValueError, TypeError, sqlite3.Error) as exc:
                return {"path": name, "error": str(exc)}
        else:
            if name not in self.files:
                return {"path": name, "error": "Outside the approved tracked text scope", "category": "policy"}
            ref = (self.tree or "") + ":" + name
            try:
                size = int(self.repo.output("cat-file", "-s", ref, cwd=self.cwd))
            except ValueError as exc:
                raise Stop("Git cat-file returned an invalid blob size") from exc
            # Outside the handlers below: a failure of Git says nothing about the file and ends or repeats the inspection.
            raw = self.repo.git("cat-file", "blob", ref, cwd=self.cwd) if size <= DATABASE_BYTES else None
            contents = None
            if name in self.approved or size > 500000 or item.get("table") or name.lower().endswith(DATABASES):
                try:
                    contents = self._committed_database(name, raw, item)
                except (Stop, OSError, ValueError, TypeError, sqlite3.Error) as exc:
                    if not isinstance(exc, _Selection):
                        self.unopened[name] = str(exc)
                    return {"path": name, "error": str(exc)}
            if contents is None and size > 500000:
                return {"path": name, "error": "File exceeds the source read limit. Search for a narrower literal."}
            try:
                if contents is None:
                    contents = decode(raw)
            except (UnicodeError, Stop) as exc:
                if name.lower().endswith(BINARY_DATA):
                    self.unopened[name] = "it is there, but RockFlow cannot open this kind of file"
                    return {"path": name, "error": f"{exc}. The file is in the repository, but RockFlow cannot open this kind. Do not call its data missing"}
                return {"path": name, "error": str(exc)}
        # Git and model cursors count only LF as a line break.
        parts = contents.split("\n")
        all_lines = [line + "\n" for line in parts[:-1]]
        if parts[-1]:
            all_lines.append(parts[-1])
        total = len(all_lines)
        if start > max(1, total) or (total and column > len(all_lines[start - 1])) or (not total and column != 1):
            return {"path": name, "start": start, "total_lines": total, "error": "Read cursor is beyond the file"}
        self.seen.add(name)
        self.unopened.pop(name, None)
        view = {"path": name, "start": start, "total_lines": total}
        if name in self.local_files:
            view["origin"] = "local read-only input (outside pinned Git tree)"
        elif name in self.approved and contents.startswith(("SQLite schema (", "Sample: up to 25 rows")):
            view["origin"] = "committed database, read at the pinned revision"
        if column > 1:
            view["column"] = column
        pieces = []
        end = min(total, start - 1 + item["lines"])
        offset = column - 1
        for index in range(start - 1, end):
            line = all_lines[index][offset:]
            if len(line) > char_limit:
                pieces.append(line[:char_limit])
                view.update(next_start=index + 1, next_column=offset + char_limit + 1)
                break
            pieces.append(line)
            char_limit -= len(line)
            offset = 0
        else:
            if end < total:
                view.update(next_start=end + 1, next_column=1)
        view.update(text="".join(pieces), excerpt_truncated="next_start" in view)
        if (view["excerpt_truncated"] or start > 1 or column > 1) and name.endswith((".py", *SCRIPTS)):
            self._definitions[name] = [(len(found[1].expandtabs()), contents.count("\n", 0, found.start()) + 1, found[2])
                                       for found in DEFINITION.finditer(contents)][:2000]
        return view

    def _search_groups(self, search_paths):
        if self.full_search_scope:
            yield search_paths
            return
        parents = tuple(path + "/" for path in search_paths)
        group, size = [], 0
        for name in self.collection:
            if name in self.local_files:
                continue
            if search_paths and name not in search_paths and not name.startswith(parents):
                continue
            width = len(name.encode("utf-8")) + 1
            if size + width > 10000:
                yield group
                group, size = [], 0
            group.append(name)
            size += width
        if group:
            yield group

    def _search(self, query, search_paths):
        args = ["grep", "-I", "-n", "-z", "--no-color", "--no-column", "-F", "-e", query]
        if self.tree:
            args.append(self.tree)
        else:
            args.insert(1, "--cached")
        found, per_file = [], {}
        remaining = self.GREP_BYTES
        for batch, paths in enumerate(self._search_groups(search_paths), 1):
            if batch > self.GREP_BATCHES or remaining <= 0:
                return found, True
            data = self.repo.git(*args, "--", *paths, cwd=self.cwd, ok=(0, 1), max_stdout=remaining)
            raw = data[:remaining].decode("utf-8", "surrogateescape")
            for name, line, snippet in self._grep_records(raw, self.tree):
                if name not in self.files or per_file.get(name, 0) >= 3:
                    continue
                if len(found) == 35:
                    return found, True
                found.append({"path": name, "line": line, "text": snippet})
                per_file[name] = per_file.get(name, 0) + 1
                self.seen.add(name)
            if len(data) > remaining:
                return found, True
            remaining -= len(data)
        return found, False

    @staticmethod
    def _grep_records(raw, tree):
        # With -z Git emits path NUL line-number NUL line-text LF. Filenames
        # outside the portable scope may contain LF, so split on NUL first.
        position = 0
        while position < len(raw):
            name_end = raw.find("\0", position)
            if name_end < 0:
                break
            number_end = raw.find("\0", name_end + 1)
            if number_end < 0:
                break
            line_end = raw.find("\n", number_end + 1)
            name, line = raw[position:name_end], raw[name_end + 1:number_end]
            if tree:
                name = name.removeprefix(tree + ":")
            if line.isascii() and line.isdigit():
                end = line_end if line_end >= 0 else len(raw)
                snippet = raw[number_end + 1:min(end, number_end + 351)]
                yield name, int(line), snippet.encode("utf-8", "replace").decode()
            if line_end < 0:
                break
            position = line_end + 1

    def _importers(self, name):
        """Files with an import line that names this module, tests apart. Found by text: a lead, not a complete list."""
        path = PurePosixPath(name)
        stem = path.parent.name if path.stem in ("__init__", "index") else path.stem
        if not re.fullmatch(r"[A-Za-z0-9_.-]{2,80}", stem):
            return [], []
        word = re.escape(stem).replace("\\-", "-")
        if path.suffix == ".py":
            pattern = rf"^[[:space:]]*(from|import)[[:space:]](.*[^A-Za-z0-9_])?{word}([^A-Za-z0-9_]|$)"
            kinds = (".py",)
        else:
            pattern = rf"(from|import|require[(])[^;]*[\"'/]{word}([.][a-z]+)?[\"']"
            kinds = SCRIPTS
        where = (self.tree,) if self.tree else ()
        try:
            found = self.repo.names("grep", "-l", "-z", "-I", "-E", *(() if self.tree else ("--cached",)), "-e", pattern,
                                    *where, cwd=self.cwd, ok=(0, 1), max_stdout=self.GREP_BYTES)
        except Stop:
            return [], []  # Only a lead: the inspection itself never fails for want of it.
        prefix = self.tree + ":" if self.tree else ""
        found = [item.removeprefix(prefix) for item in found]
        found = sorted((item for item in found if item in self.files and item != name and item.endswith(kinds)),
                       key=lambda item: (not item.startswith(str(path.parent) + "/"), item))
        return [item for item in found if not TEST_FILE.search(item)], [item for item in found if TEST_FILE.search(item)]

    def source_map(self, names):
        """{path: {"imported_by", "tests", "definitions"}} for source files just read, each only when there is one.

        It answers from the pinned source what a model otherwise spends further inspections on. Bounded, and what does
        not fit is counted. Definitions are given only for a file that was not delivered whole, outermost first.
        """
        described = {}
        for name in names:
            if name in self.described or name not in self.files or not name.endswith((".py", *SCRIPTS)):
                continue
            entry = {}
            for field, found in zip(("imported_by", "tests"), self._importers(name)):
                if found:
                    entry[field] = found[:self.MAP_FILES]
                    if len(found) > self.MAP_FILES:
                        entry[field + "_not_listed"] = len(found) - self.MAP_FILES
            definitions, room, kept = self._definitions.pop(name, []), self.MAP_CHARS, []
            for depth, line, symbol in sorted(definitions):
                room -= len(f"{line} {symbol}") + 4
                if room < 0:
                    break
                kept.append((line, symbol))
            if kept:
                entry["definitions"] = [f"{line} {symbol}" for line, symbol in sorted(kept)]
                if len(kept) < len(definitions):
                    entry["definitions_not_listed"] = len(definitions) - len(kept)
            if entry:
                described[name] = entry
                self.described.add(name)
        return described

    def inspect(self, request, validated):
        reply = {"reads": [], "matches": {}, "paths": {}}
        reads = validated["reads"]
        if reads:
            char_limit = min(14000, 32000 // len(reads))
            reply["reads"] = [self._read(item, char_limit) for item in reads]
            described = self.source_map(dict.fromkeys(item["path"] for item in reply["reads"] if "text" in item))
            if described:
                reply["source_map"] = described
        for query in validated["queries"]:
            found, incomplete = self._search(query, validated["search_paths"])
            reply["matches"][query] = found
            if incomplete:
                reply.setdefault("grep_incomplete", []).append(query)
        filters = validated["path_filters"]
        if filters:
            page_size = 100 // len(filters)
            offset = validated["path_offset"]
            for pattern in filters:
                found = [name for name in self.collection if matches(name, (pattern,))]
                reply["paths"][pattern] = found[offset:offset + page_size]
                if len(found) > offset + page_size:
                    reply.setdefault("next_path_offset", {})[pattern] = offset + page_size
        for field in ("notices", "continuation", "deferred_search_paths"):
            if field in validated:
                reply[field] = validated[field]
        self.record.note(
            "inspection", files=sorted(self.seen), requests=validated,
            read_windows=[
                {field: item[field] for field in ("path", "origin", "start", "column", "total_lines", "next_start", "next_column", "error", "category")
                 if field in item}
                for item in reply["reads"]
            ],
            grep_incomplete=reply.get("grep_incomplete", []),
        )
        return reply
