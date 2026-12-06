"""Audit static privacy boundary, source-name redaction and local links."""
import hashlib
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse

from .build import DISCLAIMER, REPO, ROOT, public_wallets


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.visible, self.payloads = [], [], []
        self.in_script = False
        self.json_script = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "script":
            self.in_script = True
            self.json_script = attrs.get("type") == "application/json"
        for key in ["href", "src"]:
            if attrs.get(key):
                self.links.append(attrs[key])

    def handle_endtag(self, tag):
        if tag == "script":
            self.in_script = self.json_script = False

    def handle_data(self, data):
        if self.json_script:
            self.payloads.append(json.loads(data))
        elif not self.in_script:
            self.visible.append(data)


def strings(value):
    if isinstance(value, str):
        if not value.startswith(("https://", "http://")):
            yield value
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)
    elif isinstance(value, dict):
        for item in value.values():
            yield from strings(item)


def audit(output=ROOT / "dist", data=REPO / "dataset/release/data"):
    output = Path(output).resolve()
    allowed_by_case = {}
    for case, wallet in public_wallets(data):
        allowed_by_case.setdefault(case, set()).add(wallet)
    hashes = {v.strip() for v in (REPO / "dataset/tests/name_hashes.txt").read_text().splitlines()
              if re.fullmatch(r"[a-f0-9]{64}", v.strip())}
    errors = []
    pages = sorted(output.rglob("*.html"))
    if not pages:
        raise ValueError("no built pages")
    for path in pages:
        page = Page()
        page.feed(path.read_text())
        text = " ".join(page.visible)
        if DISCLAIMER not in text:
            errors.append(f"missing disclaimer: {path.relative_to(output)}")
        cid = path.parent.name if path.parent.parent.name == "cases" else ""
        all_text = text + " " + " ".join(strings(page.payloads))
        displayed = set(re.findall(r"(?<![a-f0-9])0x[a-fA-F0-9]{40}(?![a-fA-F0-9])", all_text))
        if not {w.lower() for w in displayed} <= allowed_by_case.get(cid, set()):
            errors.append(f"wallet without explicit public-source provenance: {path.relative_to(output)}")
        for chunk in [*page.visible, *strings(page.payloads)]:
            words = re.findall(r"[a-z0-9']+", chunk.lower().replace("-", " ").replace("_", " "))
            if any(hashlib.sha256(" ".join(words[i:i+n]).encode()).hexdigest() in hashes
                   for n in (1, 2, 3) for i in range(len(words) - n + 1)):
                errors.append(f"withheld-name hash match: {path.relative_to(output)}")
        for link in page.links:
            parsed = urlparse(link)
            if parsed.scheme:
                if parsed.scheme not in ("http", "https", "data"):
                    errors.append(f"unsafe URL scheme: {path.relative_to(output)}")
                continue
            if not parsed.path:
                continue
            target = (path.parent / unquote(parsed.path)).resolve()
            if output not in target.parents or not target.exists():
                errors.append(f"broken/escaping local link: {path.relative_to(output)}: {link}")
    if any(".private" in str(p.relative_to(output)) or "live-score" in p.name or "forward-report" in p.name for p in output.rglob("*")):
        errors.append("private forward data included in public output")
    if errors:
        raise ValueError("\n".join(sorted(set(errors))))
    result = {"pages": len(pages), "disclaimers": "pass", "local_links": "pass", "public_wallet_provenance": "pass", "withheld_names": "pass", "private_boundary": "pass"}
    print(json.dumps(result))
    return result


if __name__ == "__main__":
    audit()
