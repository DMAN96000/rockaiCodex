"""A short-lived lock owner for the settings transaction. EOF also releases on dashboard death."""
from contextlib import ExitStack
import fcntl
import os
from pathlib import Path
import secrets
import signal
import sys


def identity(fd):
    st = os.fstat(fd)
    return st.st_dev, st.st_ino


def release(parent, name, owner, marker):
    # Only this process knows the marker and retains both original directory descriptors.
    # rmdir cannot delete a Git lockfile, even if Git creates it during cleanup.
    def same_directory():
        stat = os.stat(name, dir_fd=parent, follow_symlinks=False)
        return (stat.st_dev, stat.st_ino) == identity(owner)

    if not same_directory() or os.listdir(owner) != [marker]:
        raise RuntimeError("activation lock ownership changed")
    os.unlink(marker, dir_fd=owner)
    if not same_directory():
        raise RuntimeError("activation lock was replaced")
    os.rmdir(name, dir_fd=parent)


def hold(paths):
    # Block termination during acquisition and release. Once the parent starts its
    # settings transaction, its pipe is the lease: keep Git pinned until EOF even
    # if a supervisor signals the helper separately during the atomic write.
    signals = {signal.SIGTERM, signal.SIGHUP, signal.SIGINT}
    previous = signal.pthread_sigmask(signal.SIG_BLOCK, signals)

    def terminate(signum, frame):
        raise SystemExit(0)

    for sig in signals:
        signal.signal(sig, terminate)
    flags = os.O_DIRECTORY | os.O_RDONLY | os.O_NOFOLLOW
    with ExitStack() as stack:
        parents = {}
        def opened(path, **kwargs):
            fd = os.open(path, flags, **kwargs)
            stack.callback(os.close, fd)
            return fd

        for path in paths:
            if path.parent not in parents:
                parents[path.parent] = opened(path.parent)
        # Serialize independent RockFlow dashboards in the same checkout or linked worktrees.
        locked = set()
        for fd in sorted(parents.values(), key=identity):
            if identity(fd) not in locked:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                locked.add(identity(fd))
        for path in paths:
            parent, name = parents[path.parent], path.name
            os.mkdir(name, 0o700, dir_fd=parent)
            owner = opened(name, dir_fd=parent)
            marker = "rockflow-" + secrets.token_hex(16)
            os.close(os.open(marker, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600, dir_fd=owner))
            stack.callback(release, parent, name, owner, marker)
        print("ready", flush=True)
        try:
            signal.pthread_sigmask(signal.SIG_UNBLOCK, signals)
            begin = sys.stdin.buffer.read(1)
        finally:
            signal.pthread_sigmask(signal.SIG_BLOCK, signals)
        if begin == b"B":
            print("pinned", flush=True)
            sys.stdin.buffer.read(1)
    signal.pthread_sigmask(signal.SIG_SETMASK, previous)


if __name__ == "__main__":
    try:
        hold([Path(p) for p in sys.argv[1:]])
    except (OSError, RuntimeError) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
