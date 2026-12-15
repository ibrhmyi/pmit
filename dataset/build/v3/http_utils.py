"""Shared HTTP and timestamp helpers for PMIT v3 build scripts."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import re
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from .config import NAME_HASHES_PATH, USER_AGENT


def http_get_json(url: str, params: dict | None = None, *, timeout: int = 15, retries: int = 3):
    full_url = f"{url}?{urlencode(params)}" if params else url
    for attempt in range(retries):
        try:
            req = Request(full_url, headers={"User-Agent": USER_AGENT})
            with urlopen(req, timeout=timeout) as resp:
                return json.load(resp)
        except HTTPError as exc:
            if exc.code not in (429, 500, 502, 503, 504) or attempt == retries - 1:
                raise
            sleep(1.5 * (attempt + 1))
        except (URLError, TimeoutError, OSError, ValueError):
            if attempt == retries - 1:
                raise
            sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Failed GET {full_url}")


def parse_iso_unix(val) -> int | None:
    if val is None or (isinstance(val, float) and val != val):
        return None
    if isinstance(val, (int, float)):
        return int(val)
    s = str(val).strip()
    if not s or s.lower() in ("nat", "none", "nan"):
        return None
    s = s.replace("Z", "+00:00")
    if len(s) >= 3 and s[-3] in ("+", "-") and s[-2:].isdigit():
        s += ":00"
    s = re.sub(r"\.(\d+)(?=[+-]\d\d:\d\d$)", lambda m: "." + m[1][:6].ljust(6, "0"), s)
    try:
        dt = datetime.fromisoformat(s)
    except ValueError:
        try:
            dt = datetime.strptime(s[:19], "%Y-%m-%d %H:%M:%S")
        except ValueError:
            return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return int(dt.timestamp())


def unix_to_iso(ts: int | None) -> str | None:
    if ts is None:
        return None
    return datetime.fromtimestamp(int(ts), tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def wayback_url(url: str | None, ts_unix: int | None = None) -> str:
    if not url:
        return ""
    stamp = (
        datetime.fromtimestamp(int(ts_unix), tz=timezone.utc).strftime("%Y%m%d")
        if ts_unix
        else "20261215"
    )
    return f"https://web.archive.org/web/{stamp}/{url}"


def load_withheld_name_hashes() -> set[str]:
    if not NAME_HASHES_PATH.exists():
        return set()
    return {
        line.strip()
        for line in NAME_HASHES_PATH.read_text().splitlines()
        if re.fullmatch(r"[0-9a-f]{64}", line.strip())
    }


def scrub_withheld_names(text: str | None, hashes: set[str]) -> str | None:
    if not text or not hashes:
        return text
    s = str(text)
    if s.startswith(("http://", "https://")):
        return s
    words = re.findall(r"[a-z0-9']+", s.lower().replace("-", " ").replace("_", " "))
    for n in (1, 2, 3):
        for i in range(len(words) - n + 1):
            phrase = " ".join(words[i : i + n])
            if hashlib.sha256(phrase.encode()).hexdigest() in hashes:
                return "[REDACTED_NAME]"
    return s
