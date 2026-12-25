"""List the tests a unittest discovery collects, without running one. Executed by the configured interpreter.

Collecting imports the test modules, so it runs only where the check itself may run. The list says what would run. It
never says that anything passes.
"""
from hashlib import sha256
import json
import os
import platform
import sys
import unittest

FILES_COMPARED = 200000  # Past this many installed files the environment is reported as unknown, not sampled.


def names(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from names(item)
        else:
            yield item.id()


def environment(outside):
    """What an earlier result depended on besides the tree: the interpreter and every importable installed file.

    A file's identity on its disk stands for its content: besides its size and modification time, which tools that copy
    or unpack files set, the system's own record of when the file last changed and which file it is. No tool sets those.
    Where the system keeps no such record (Windows), the content is read. "complete" is False when part of it cannot be
    told: an editable installation can add an importer that finds files elsewhere.
    """
    complete = not any("editable" in str(getattr(finder, "__module__", "")).lower() for finder in sys.meta_path)
    listed, count, walked = sha256(), 0, set()

    def unreadable(error):
        nonlocal complete
        complete = complete and isinstance(error, FileNotFoundError)  # A search path may name what is not there.

    for root in sys.path:
        root = os.path.abspath(root)
        if any(root == own or root.startswith(own + os.sep) for own in outside):
            continue
        listed.update(root.encode("utf-8", "surrogatepass") + b"\0")
        if os.path.isfile(root):
            walk = [(os.path.dirname(root), [], [os.path.basename(root)])]
        else:
            walk = os.walk(root, onerror=unreadable, followlinks=True)
        for folder, inner, files in walk:
            actual = os.path.realpath(folder)
            if actual in walked and not os.path.isfile(root):
                inner[:] = []  # Seen under another name: a linked directory can lead back to itself.
                continue
            walked.add(actual)
            inner[:] = sorted(name for name in inner if name != "__pycache__")
            for name in sorted(files):
                path = os.path.join(folder, name)
                try:
                    found = os.stat(path)
                    signature = [path, found.st_size, found.st_mtime_ns, found.st_ctime_ns, found.st_dev, found.st_ino]
                    if os.name == "nt":
                        with open(path, "rb") as stream:
                            signature.append(sha256(stream.read()).hexdigest())
                except OSError as exc:  # A link to nothing cannot be imported, and its absence is what counts.
                    signature = [path]
                    unreadable(exc)
                count += 1
                listed.update(json.dumps(signature).encode("ascii"))
            if count > FILES_COMPARED:
                complete, inner[:] = False, []
                break
    program = os.path.realpath(sys.executable)
    with open(program, "rb") as stream:
        interpreter = sha256(stream.read()).hexdigest()
    return dict(version=sys.version, program=program, interpreter=interpreter, prefix=sys.prefix, files=count,
                installed=listed.hexdigest(), platform=platform.platform(), complete=complete)


def run(manifest, destination):
    with open(manifest, encoding="utf-8") as stream:
        plan = json.load(stream)
    result = {}
    if plan["environment"]:  # First, before a test module can change what is importable.
        result["environment"] = environment([os.getcwd(), os.path.dirname(os.path.abspath(__file__))])
    if plan["start"] is not None:
        sys.path[0] = os.getcwd()  # As `python -m unittest` has it.
        result["tests"] = list(names(unittest.TestLoader().discover(plan["start"], plan["pattern"], plan["top"])))
        result["modules"] = {path: list(names(unittest.TestLoader().discover(plan["start"], pattern, plan["top"])))
                             for path, pattern in plan["modules"].items()}
    with open(destination, "x", encoding="utf-8") as stream:
        json.dump(result, stream)


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2])
