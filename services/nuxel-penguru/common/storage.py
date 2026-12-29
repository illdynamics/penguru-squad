"""Private service records with serialized same-directory replacement on Linux."""
import fcntl
import json
import os
import stat
import tempfile


def write_json(path, data):
    parent = os.path.dirname(os.path.abspath(path))
    # The parent itself must never be a symlink; the final record is opened
    # via the private same-directory temporary file and checked separately.
    parent_stat = os.lstat(parent)
    if stat.S_ISLNK(parent_stat.st_mode) or not stat.S_ISDIR(parent_stat.st_mode):
        raise ValueError("refusing untrusted record directory")
    if not hasattr(os, "O_DIRECTORY"):
        directory = os.open(parent, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    else:
        directory = os.open(parent, os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(directory, fcntl.LOCK_EX)
        try:
            old = os.lstat(path)
            if not stat.S_ISREG(old.st_mode):
                raise ValueError("refusing non-regular record")
            mode = old.st_mode & 0o600 or 0o600
        except FileNotFoundError:
            mode = 0o600
        stream = tempfile.NamedTemporaryFile(mode="w", dir=parent, delete=False)
        os.fchmod(stream.fileno(), 0o600)
        try:
            with stream:
                json.dump(data, stream, allow_nan=False)
                stream.flush()
                os.fchmod(stream.fileno(), mode)
                os.fsync(stream.fileno())
            os.replace(stream.name, path)
            # Preserve strict sync semantics on POSIX filesystems; platforms
            # that cannot open a directory never reach this branch.
            os.fsync(directory)
        finally:
            try:
                os.unlink(stream.name)
            except FileNotFoundError:
                pass
    finally:
        os.close(directory)
