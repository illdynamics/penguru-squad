"""Private, same-filesystem replacement for small service records."""
import json
import os
import tempfile


def write_json(path, data):
    parent = os.path.dirname(path)
    with tempfile.NamedTemporaryFile(mode="w", dir=parent, delete=False) as stream:
        try:
            json.dump(data, stream)
            stream.flush()
            os.fsync(stream.fileno())
            stream.close()
            os.replace(stream.name, path)
        finally:
            if os.path.exists(stream.name):
                os.unlink(stream.name)
