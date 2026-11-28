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
        if not re.fullmatch(r"rockflow/[0-9]{8}-[0-9]{6}-[0-9a-f]{10}|rockflow/weekly-[0-9a-f]{24}", branch):
            raise Stop("Unexpected task branch name")
        self.git("update-ref", "refs/heads/" + branch, commit, base)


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
            raise Stop(f"Edit outside the plan or write scope: {name}")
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
    all_paths = set(staged) | set(contents)
    folded = {name.casefold() for name in all_paths}
    if len(folded) != len(all_paths):
        raise Stop("Case-insensitive file collision")
    for name in contents:
        if any(parent.as_posix().casefold() in folded for parent in PurePosixPath(name).parents):
            raise Stop(f"File and directory paths collide: {name}")
        if name not in staged and any(other.startswith(name.casefold() + "/") for other in folded):
            raise Stop(f"File and directory paths collide: {name}")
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
    return list(contents)


class Explorer:
    def __init__(self, repo, record, scope, request, *, tree=None, cwd=None):
        self.repo = repo
        self.record = record
        self.tree = tree
        self.cwd = cwd
        self.files = {
            path for path, mode in repo.entries(tree, cwd).items()
            if mode in ("100644", "100755") and scoped(path, scope)
        }
        words = re.findall(r"[a-z0-9_]{3,}", request.lower())

        def rank(path):
            name = Path(path).name.lower()
            conventions = name in ("agents.md", "readme.md", "pyproject.toml", "package.json", "makefile")
            return (not conventions, -sum(word in path.lower() for word in words), path.count("/"), path)

        self.collection = sorted(self.files, key=rank)
        self.seen = set()

    def overview(self):
        return {"count": len(self.files), "paths": self.collection[:160]}

    @staticmethod
    def validate_request(request):
        object_keys(request, (), ("reads", "queries", "path_filters"))
        reads = request.get("reads", [])
        if not isinstance(reads, list) or len(reads) > 8:
            raise Stop("Request up to eight source excerpts")
        excerpts = []
        for item in reads:
            object_keys(item, ("path",), ("start", "lines"))
            name = text(item["path"], "Read path", 400)
            start = number(item.get("start", 1), 1, 1000000, "First line")
            lines = number(item.get("lines", 120), 1, 240, "Lines")
            excerpts.append((name, start, lines))
        queries = strings(request.get("queries", []), "Search query", 5)
        for query in queries:
            if len(query) > 160 or "\n" in query or "\r" in query:
                raise Stop("Search requires a short, single-line literal")
        filters = strings(request.get("path_filters", []), "Path filter", 5)
        return excerpts, queries, filters

    def inspect(self, request, validated):
        excerpts, queries, filters = validated
        reply = {"reads": [], "matches": {}, "paths": {}}
        for name, start, lines in excerpts:
            if name not in self.files:
                reply["reads"].append({"path": name, "error": "Outside the approved tracked text scope"})
                continue
            ref = (self.tree or "") + ":" + name
            size = int(self.repo.output("cat-file", "-s", ref, cwd=self.cwd))
            if size > 500000:
                reply["reads"].append({"path": name, "error": "File exceeds the source read limit"})
                continue
            raw = self.repo.git("cat-file", "blob", ref, cwd=self.cwd)
            try:
                contents = decode(raw)
            except (UnicodeError, Stop) as exc:
                reply["reads"].append({"path": name, "error": str(exc)})
                continue
            self.seen.add(name)
            all_lines = contents.splitlines(keepends=True)
            excerpt = "".join(all_lines[start - 1:start - 1 + lines])
            reply["reads"].append({
                "path": name, "start": start, "total_lines": len(all_lines),
                "text": excerpt[:14000], "excerpt_truncated": len(excerpt) > 14000,
            })
        for query in queries:
            args = ["grep", "-I", "-n", "-z", "--no-color", "-F", "-e", query]
            if self.tree:
                args.extend([self.tree, "--"])
            else:
                args.insert(1, "--cached")
            raw = self.repo.output(*args, cwd=self.cwd, ok=(0, 1))
            found = []
            per_file = {}
            for match in re.finditer(r"([^\0]+)\0([0-9]+)\0([^\n]*)(?:\n|$)", raw):
                name, line, snippet = match.groups()
                if self.tree:
                    name = name.removeprefix(self.tree + ":")
                if name in self.files and per_file.get(name, 0) < 3:
                    per_file[name] = per_file.get(name, 0) + 1
                    self.seen.add(name)
                    snippet = snippet.encode("utf-8", errors="replace").decode()
                    found.append({"path": name, "line": int(line), "text": snippet[:350]})
                    if len(found) == 35:
                        break
            reply["matches"][query] = found
        for pattern in filters:
            reply["paths"][pattern] = [name for name in self.collection if matches(name, (pattern,))][:100]
        self.record.note("inspection", files=sorted(self.seen), requests=request)
        return reply
