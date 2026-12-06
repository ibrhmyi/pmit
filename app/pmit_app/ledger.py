"""Fsynced, advisory-locked, hash-chained JSONL. Not remote notarisation."""
import fcntl
import hashlib
import json
import os
from pathlib import Path

# Only this process's own fsynced append can advance this verified head. Any
# external change (including another writer) invalidates it and is reverified.
_HEADS = {}


def signature(path):
    if not path.exists():
        return None
    stat = path.stat()
    return (stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def read_log(path):
    path = Path(path)
    if not path.exists():
        return []
    # Readers must not observe a writer's partial last write.
    with path.with_suffix(path.suffix + ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_SH)
        return _read_log(path)


def _read_log(path):
    previous = "0" * 64
    if not path.exists():
        return []
    rows = []
    content = path.read_text()
    if content and not content.endswith("\n"):
        raise ValueError("incomplete final log line")
    for line in content.splitlines():
        row = json.loads(line)
        digest = row.pop("sha256")
        if row.get("previous_sha256") != previous:
            raise ValueError("broken log chain")
        if hashlib.sha256(canonical(row).encode()).hexdigest() != digest:
            raise ValueError("log digest mismatch")
        row["sha256"] = digest
        rows.append(row)
        previous = digest
    return rows


def append(path, record):
    """Never truncate or replace. A damaged final line is a hard error."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with path.with_suffix(path.suffix + ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        key = str(path.resolve())
        cached = _HEADS.get(key)
        if cached is not None and cached[0] == signature(path):
            previous = cached[1]
        else:
            rows = _read_log(path)
            previous = rows[-1]["sha256"] if rows else "0" * 64
        row = dict(record, previous_sha256=previous)
        row["sha256"] = hashlib.sha256(canonical(row).encode()).hexdigest()
        fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
        try:
            payload = (canonical(row) + "\n").encode()
            while payload:
                payload = payload[os.write(fd, payload):]
            os.fsync(fd)
        finally:
            os.close(fd)
        _HEADS[key] = (signature(path), row["sha256"])
        return row
