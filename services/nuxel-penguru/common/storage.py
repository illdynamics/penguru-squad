"""Private service records with serialized same-directory replacement on Linux."""
import fcntl
import json
import os
import stat
import tempfile


def write_json(path, data):
    parent = os.path.dirname(os.path.abspath(path))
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
            os.fsync(directory)
        finally:
            try:
                os.unlink(stream.name)
            except FileNotFoundError:
                pass
    finally:
        os.close(directory)
