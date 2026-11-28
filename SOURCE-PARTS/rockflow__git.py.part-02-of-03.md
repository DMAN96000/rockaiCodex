# rockflow/git.py

- File lines: 369
- File SHA-256: 4542628551890935ec852375548fbe5c8b69a587b0e103e5c26dae9dbcaa128d
- File part: 2 of 3
- Source lines: 188–364
- Part SHA-256: f18ec6dfe3c1014ad30bd1cb15eec4e5cfd839d8e486c71d497271515c497e10

Copy only the contents of the code block. Preserve its closing newline.

```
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
```
