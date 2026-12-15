"""Apply an exported patch to a disposable index built from a base commit, and return the tree it makes."""
from pathlib import Path
import tempfile


def applied_tree(repo, base, patch):
    """git write-tree after `git apply --cached` of patch (bytes) onto base, in a private index. The repo is untouched
    apart from blob objects Git writes for the result."""
    with tempfile.TemporaryDirectory(prefix="exact-patch-") as temp:
        env = {"GIT_INDEX_FILE": str(Path(temp) / "index")}
        repo.git("read-tree", base, env=env)
        repo.git("apply", "--cached", "--whitespace=nowarn", data=patch, env=env)
        return repo.output("write-tree", env=env)
