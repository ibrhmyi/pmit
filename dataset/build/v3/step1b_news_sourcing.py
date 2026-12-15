"""Step 1b: Externally source and archive minute-level news timestamps for inferred events.

Queries GDELT Doc 2.0 API and Google News RSS strictly within each market's independent
active/resolution window (NEVER bounded by price-inferred t_news_unix) to find the
earliest verified external news article matching the event, and verifies archived copies
via the Wayback Machine CDX API.

Honesty guarantees:
- Only rows with a strict entity + content-token match inside [created_unix, resolved_unix + 3600]
  are upgraded from t_news_is_inferred=True to t_news_is_inferred=False.
- Every upgraded row stores the matched article's exact title (`news_article_title`),
  URL (`source_url`), method (`gdelt_first_article_minute` or `gnews_rss_first_article_minute`),
  and Wayback CDX verification status (`archive_verified`).
- Any row without a verified external news match stays marked inferred (`t_news_is_inferred=True`,
  `inferred_repricing_minute` or `inferred_close_minus_1h`).
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import json
import re
import sqlite3
import threading
from time import monotonic, sleep
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

import pandas as pd

from .config import TRAIN_END_UNIX, V3_CACHE_DIR, V3_DATA_DIR, VAL_END_UNIX
from .http_utils import unix_to_iso, wayback_url

HEADERS = {"User-Agent": "PMIT-v3-NewsSourcing/1.0 (+https://github.com/ibrhmyi/pmit)"}

STOPWORDS = {
    "will", "the", "a", "an", "of", "in", "on", "to", "for", "by", "at", "from", "with",
    "and", "or", "be", "is", "are", "was", "were", "have", "has", "had", "do", "does",
    "did", "not", "no", "yes", "any", "all", "new", "more", "than", "before", "after",
    "during", "through", "between", "into", "over", "under", "about", "that", "this",
    "its", "their", "his", "her", "who", "what", "when", "where", "which", "how",
    "january", "february", "march", "april", "may", "june", "july", "august",
    "september", "october", "november", "december", "jan", "feb", "mar", "apr", "jun",
    "jul", "aug", "sep", "oct", "nov", "dec", "2024", "2025", "2026", "2027",
    "market", "markets", "polymarket", "kalshi", "end", "day", "week", "month", "year",
    "next", "first", "last", "official", "officially", "announce", "announces", "announced",
    "announcement", "qualifying", "agree", "agrees", "agreed", "occur", "happen", "reach",
    "above", "below", "least", "most", "1st", "2nd", "3rd", "15th", "30th", "31st",
}

ENTITY_TOKENS = {
    "iran", "iranian", "israel", "israeli", "trump", "ukraine", "ukrainian", "russia",
    "russian", "putin", "zelensky", "zelenskyy", "hormuz", "gaza", "hamas", "hezbollah",
    "lebanon", "syria", "yemen", "houthi", "china", "chinese", "taiwan", "xi", "nato",
    "eu", "european", "pentagon", "fed", "powell", "fomc", "sec", "cftc", "doj", "ftc",
    "fda", "bitcoin", "btc", "ethereum", "eth", "solana", "sol", "openai", "anthropic",
    "google", "apple", "nvidia", "tesla", "musk", "spacex", "meta", "amazon", "microsoft",
    "netanyahu", "khamenei", "maduro", "venezuela", "mexico", "canada", "tariff", "tariffs",
    "korea", "pyongyang", "india", "pakistan", "sudan", "myanmar", "cuba", "greenland",
    "panama", "kalshi", "mrbeast", "teleprompter", "sotu", "senate", "house", "congress",
    "supreme", "court", "scotus", "oscars", "grammys", "nba", "nfl", "fifa", "world", "cup",
    "opec", "oil", "crude", "brent", "gold", "sp500", "nasdaq", "recession", "cpi",
    "inflation", "unemployment", "payroll", "payrolls", "gdp", "boe", "ecb", "boj",
}

NEGATIVE_NEWS_TOKENS = {
    "reject", "rejects", "rejected", "collapse", "collapses", "collapsed", "fail", "fails",
    "failed", "failure", "break", "breaks", "broke", "broken", "violate", "violates",
    "violated", "violation", "resume", "resumes", "resumed", "withdraw", "withdraws",
    "withdrew", "withdrawal", "cancel", "cancels", "canceled", "cancelled", "halt", "halts",
    "halted", "deny", "denies", "denied", "refuse", "refuses", "refused", "stall", "stalls",
    "stalled", "deadlock", "block", "blocks", "blocked", "extend", "extends", "extended",
    "extension", "reopen", "reopens", "reopened", "open", "opens", "continue", "continues",
    "hold", "holds", "stays", "remains", "against", "without", "warns", "threatens",
}

REPUTABLE_DOMAINS = {
    "reuters.com", "apnews.com", "bbc.com", "bbc.co.uk", "bloomberg.com", "aljazeera.com",
    "cnbc.com", "cnn.com", "theguardian.com", "nytimes.com", "wsj.com", "ft.com",
    "washingtonpost.com", "politico.com", "axios.com", "timesofisrael.com", "jpost.com",
    "jns.org", "haaretz.com", "france24.com", "dw.com", "abcnews.go.com", "cbsnews.com",
    "nbcnews.com", "npr.org", "pbs.org", "thehill.com", "foxnews.com", "sky.com",
    "news.sky.com", "usnews.com", "forbes.com", "barrons.com", "marketwatch.com",
    "cftc.gov", "justice.gov", "kalshi.com", "news.kalshi.com", "coindesk.com",
    "theblock.co", "cointelegraph.com", "decrypt.co", "techcrunch.com", "theverge.com",
}


GENERIC_TOPIC_STEMS = {
    "case", "rule", "ruling", "decision", "deal", "release", "launch", "model", "price",
    "event", "vote", "bill", "talk", "meet", "report", "news", "say", "plan", "move",
    "take", "make", "give", "get", "win", "lose", "high", "low", "open", "close", "state",
    "united", "american", "donald", "president", "administration", "government", "accept",
}

MONTH_NAMES = {
    "jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec",
    "january", "february", "march", "april", "june", "july", "august", "september",
    "october", "november", "december", "by", "on", "in", "at", "top", "under", "over",
    "least", "most", "more", "than", "day", "days", "week", "weeks", "month", "months",
    "year", "years", "ship", "ships", "bps", "percent", "million", "billion", "usd",
}


def extract_version_tags(text: str) -> dict[str, set[str]]:
    """Extract product/model version identifiers like ('gpt', '6') or ('claude', '4.5')."""
    tags: dict[str, set[str]] = {}
    for prefix, ver in re.findall(r"\b([a-z]{1,12})[-\s]?(\d+(?:\.\d+)*)\b", (text or "").lower()):
        if prefix in MONTH_NAMES or prefix in STOPWORDS:
            continue
        if len(ver) == 4 and ver.startswith(("19", "20")):
            continue
        ver_norm = re.sub(r"(\.0)+$", "", ver)
        tags.setdefault(prefix, set()).add(ver_norm)
    return tags


def open_cache() -> sqlite3.Connection:
    V3_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(V3_CACHE_DIR / "news_sourcing.sqlite", check_same_thread=False)
    db.execute("PRAGMA journal_mode=WAL")
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS gdelt_cache (
            cache_key TEXT PRIMARY KEY,
            payload TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS gnews_cache (
            cache_key TEXT PRIMARY KEY,
            payload TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS cdx_cache (
            url TEXT PRIMARY KEY,
            archive_url TEXT NOT NULL,
            verified INTEGER NOT NULL
        );
        """
    )
    return db


def tokenize(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", (text or "").lower())
    out = []
    for w in words:
        if len(w) <= 1 or w.isdigit() or w in STOPWORDS:
            continue
        out.append(w)
    return out


def stem_token(tok: str) -> str:
    for suf in ("ings", "ing", "ed", "es", "s"):
        if len(tok) > 5 and tok.endswith(suf):
            return tok[: -len(suf)]
    return tok


def extract_query_terms(question: str) -> tuple[list[str], set[str], set[str]]:
    """Return (ordered query terms, entity_tokens, content_stems)."""
    toks = tokenize(question)
    # Deduplicate preserving order
    seen = set()
    ordered = []
    for t in toks:
        if t not in seen:
            seen.add(t)
            ordered.append(t)

    entities = {t for t in ordered if t in ENTITY_TOKENS}
    # Put entity tokens first, then top action/content tokens (max 5 terms for crisp query)
    non_ent = [t for t in ordered if t not in entities]
    q_terms = ([t for t in ordered if t in entities][:3] + non_ent[:3])[:5]
    content_stems = {stem_token(t) for t in ordered}
    return q_terms, entities, content_stems


def parse_gdelt_seendate(s: str) -> int | None:
    if not s:
        return None
    try:
        dt = datetime.strptime(s[:15], "%Y%m%dT%H%M%S").replace(tzinfo=timezone.utc)
        return (int(dt.timestamp()) // 60) * 60
    except Exception:
        return None


def parse_rss_pubdate(s: str) -> int | None:
    if not s:
        return None
    try:
        dt = parsedate_to_datetime(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return (int(dt.timestamp()) // 60) * 60
    except Exception:
        return None


class NewsClient:
    def __init__(self, db: sqlite3.Connection):
        self.db = db
        self._lock = threading.Lock()
        self._gdelt_next = monotonic()
        self._gnews_next = monotonic()
        self._cdx_next = monotonic()

    def search_gdelt(self, query: str, start_unix: int, end_unix: int) -> list[dict]:
        s_str = datetime.fromtimestamp(start_unix, tz=timezone.utc).strftime("%Y%m%d%H%M%S")
        e_str = datetime.fromtimestamp(end_unix, tz=timezone.utc).strftime("%Y%m%d%H%M%S")
        key = f"{query}|{s_str}|{e_str}"
        with self._lock:
            row = self.db.execute("SELECT payload FROM gdelt_cache WHERE cache_key=?", (key,)).fetchone()
        if row is not None:
            return json.loads(row[0])

        with self._lock:
            wait = self._gdelt_next - monotonic()
            if wait > 0:
                sleep(wait)
            self._gdelt_next = monotonic() + 0.35

        params = urllib.parse.urlencode(
            {
                "query": f"{query} sourcelang:english",
                "mode": "ArtList",
                "maxrecords": "40",
                "sort": "DateAsc",
                "format": "json",
                "startdatetime": s_str,
                "enddatetime": e_str,
            }
        )
        url = f"https://api.gdeltproject.org/api/v2/doc/doc?{params}"
        arts = []
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=8) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                if raw.strip().startswith("{"):
                    data = json.loads(raw)
                    for a in data.get("articles") or []:
                        ts = parse_gdelt_seendate(str(a.get("seendate") or ""))
                        u = str(a.get("url") or "").strip()
                        title = str(a.get("title") or "").strip()
                        dom = str(a.get("domain") or "").lower().strip()
                        if ts and u.startswith("http") and len(title) >= 20:
                            arts.append(
                                {
                                    "pub_unix": ts,
                                    "url": u,
                                    "title": title[:300],
                                    "domain": dom,
                                    "method": "gdelt_first_article_minute",
                                }
                            )
        except Exception:
            pass

        with self._lock:
            with self.db:
                self.db.execute("INSERT OR REPLACE INTO gdelt_cache VALUES (?, ?)", (key, json.dumps(arts)))
        return arts

    def search_gnews_rss(self, query: str, start_unix: int, end_unix: int) -> list[dict]:
        s_day = datetime.fromtimestamp(start_unix, tz=timezone.utc).strftime("%Y-%m-%d")
        e_day = datetime.fromtimestamp(end_unix + 86400, tz=timezone.utc).strftime("%Y-%m-%d")
        q_full = f"{query} after:{s_day} before:{e_day}"
        key = q_full
        with self._lock:
            row = self.db.execute("SELECT payload FROM gnews_cache WHERE cache_key=?", (key,)).fetchone()
        if row is not None:
            return json.loads(row[0])

        with self._lock:
            wait = self._gnews_next - monotonic()
            if wait > 0:
                sleep(wait)
            self._gnews_next = monotonic() + 0.15

        params = urllib.parse.urlencode({"q": q_full, "hl": "en-US", "gl": "US", "ceid": "US:en"})
        url = f"https://news.google.com/rss/search?{params}"
        arts = []
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=8) as resp:
                raw = resp.read()
            root = ET.fromstring(raw)
            for item in root.findall("./channel/item")[:40]:
                title = (item.findtext("title") or "").strip()
                link = (item.findtext("link") or "").strip()
                pub = (item.findtext("pubDate") or "").strip()
                src_el = item.find("source")
                src_url = (src_el.attrib.get("url") if src_el is not None else "") or ""
                dom = urllib.parse.urlparse(src_url).netloc.lower().replace("www.", "")
                ts = parse_rss_pubdate(pub)
                if ts and link.startswith("http") and len(title) >= 20:
                    arts.append(
                        {
                            "pub_unix": ts,
                            "url": link,
                            "title": title[:300],
                            "domain": dom,
                            "method": "gnews_rss_first_article_minute",
                        }
                    )
        except Exception:
            pass

        with self._lock:
            with self.db:
                self.db.execute("INSERT OR REPLACE INTO gnews_cache VALUES (?, ?)", (key, json.dumps(arts)))
        return arts

    def verify_wayback(self, url: str, fallback_unix: int) -> tuple[str, bool]:
        with self._lock:
            row = self.db.execute("SELECT archive_url, verified FROM cdx_cache WHERE url=?", (url,)).fetchone()
        if row is not None:
            return row[0], bool(row[1])

        with self._lock:
            wait = self._cdx_next - monotonic()
            if wait > 0:
                sleep(wait)
            self._cdx_next = monotonic() + 0.20

        arch = wayback_url(url, fallback_unix)
        verified = False
        try:
            params = urllib.parse.urlencode(
                {
                    "url": url,
                    "output": "json",
                    "limit": "1",
                    "filter": "statuscode:200",
                    "fl": "timestamp,original",
                }
            )
            cdx_url = f"https://web.archive.org/cdx/search/cdx?{params}"
            req = urllib.request.Request(cdx_url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=6) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="replace"))
            if isinstance(data, list) and len(data) >= 2 and len(data[1]) >= 2:
                ts_str, orig = data[1][0], data[1][1]
                arch = f"https://web.archive.org/web/{ts_str}/{orig}"
                verified = True
        except Exception:
            pass

        with self._lock:
            with self.db:
                self.db.execute("INSERT OR REPLACE INTO cdx_cache VALUES (?, ?, ?)", (url, arch, int(verified)))
        return arch, verified


def match_article(
    art: dict,
    entities: set[str],
    content_stems: set[str],
    win_start: int,
    win_end: int,
    yes_won: int,
    version_tags: dict[str, set[str]] | None = None,
) -> tuple[bool, int]:
    """Strict relevance check. Returns (matched, quality_score)."""
    ts = int(art["pub_unix"])
    if not (win_start <= ts <= win_end):
        return False, 0

    title = art["title"]
    # Reject mostly non-ASCII titles (non-English noise)
    ascii_ratio = sum(1 for ch in title if ord(ch) < 128) / max(1, len(title))
    if ascii_ratio < 0.85:
        return False, 0

    # Exact product/model version match (prevents e.g. GPT-5.7 matching GPT-6)
    if version_tags:
        art_versions = extract_version_tags(title)
        for prefix, q_vers in version_tags.items():
            a_vers = art_versions.get(prefix, set())
            if not (q_vers & a_vers):
                return False, 0

    t_toks = set(tokenize(title))
    t_stems = {stem_token(t) for t in t_toks}

    ent_hits = len(entities & t_toks)
    min_ent = 2 if len(entities) >= 2 else (1 if len(entities) == 1 else 0)
    if ent_hits < min_ent:
        return False, 0

    # Require at least 1 specific non-entity topic stem (prevents generic entity+case overlap)
    ent_stems = {stem_token(e) for e in entities}
    specific_stems = content_stems - ent_stems - GENERIC_TOPIC_STEMS
    if specific_stems:
        spec_hits = len(specific_stems & t_stems)
        if spec_hits < 1:
            return False, 0

    stem_hits = len(content_stems & t_stems)
    min_needed = 3 if len(content_stems) >= 4 else 2
    if stem_hits < min_needed:
        return False, 0

    # For NO-resolved markets, require either a negative/reversal news cue OR strong (>=3) overlap
    if yes_won == 0:
        has_neg = bool(t_toks & NEGATIVE_NEWS_TOKENS)
        if not has_neg and stem_hits < 3:
            return False, 0

    dom = (art.get("domain") or "").lower().replace("www.", "")
    is_reputable = any(dom == rd or dom.endswith("." + rd) for rd in REPUTABLE_DOMAINS)
    score = stem_hits * 10 + ent_hits * 10 + (15 if is_reputable else 0)
    return True, score


def source_event_row(client: NewsClient, question: str, created_unix: int, resolved_unix: int, yes_won: int) -> dict | None:
    q_terms, entities, content_stems = extract_query_terms(question)
    if len(q_terms) < 2:
        return None
    version_tags = extract_version_tags(question)

    # Independent window: strictly bounded by [created_unix, resolved_unix], NEVER price-inferred t_news!
    win_start = max(int(created_unix), int(resolved_unix) - 21 * 86400)
    win_end = int(resolved_unix) + 3600
    if win_end <= win_start:
        win_start = int(resolved_unix) - 14 * 86400

    query = " ".join(q_terms[:4])
    # 1. Prefer GDELT Doc 2.0: direct publisher URLs + true minute-level seendate (YYYYMMDDTHHMMSSZ)
    gdelt_cands = client.search_gdelt(query, win_start, win_end)
    if not gdelt_cands and len(q_terms) >= 3:
        gdelt_cands = client.search_gdelt(" ".join(q_terms[:3]), win_start, win_end)

    verified = []
    for art in gdelt_cands:
        ok, score = match_article(art, entities, content_stems, win_start, win_end, yes_won, version_tags=version_tags)
        if ok:
            verified.append((art["pub_unix"], -score, art))

    if verified:
        verified.sort(key=lambda x: (x[0], x[1]))
        best = verified[0][2]
        arch_url, arch_ok = client.verify_wayback(best["url"], best["pub_unix"])
        return {
            "t_news_unix": int(best["pub_unix"]),
            "t_news_utc": unix_to_iso(int(best["pub_unix"])),
            "t_news_precision": "minute",
            "t_news_method": "gdelt_first_article_minute",
            "t_news_is_inferred": False,
            "t_news_public_at_utc": unix_to_iso(int(best["pub_unix"])),
            "source_url": best["url"],
            "source_url_is_external": True,
            "archive_url": arch_url,
            "archive_verified": arch_ok,
            "news_article_title": best["title"],
        }

    # 2. Fallback to Google News RSS: note historical RSS items often carry day-level 07:00/08:00Z timestamps
    for art in client.search_gnews_rss(query, win_start, win_end):
        ok, score = match_article(art, entities, content_stems, win_start, win_end, yes_won, version_tags=version_tags)
        if ok:
            verified.append((art["pub_unix"], -score, art))

    if not verified:
        return None

    verified.sort(key=lambda x: (x[0], x[1]))
    best = verified[0][2]
    pub_dt = datetime.fromtimestamp(int(best["pub_unix"]), tz=timezone.utc)
    # Google News RSS historical search emits midnight Pacific (07:00Z PDT / 08:00Z PST) as day-level timestamps
    is_day_level = (pub_dt.minute == 0 and pub_dt.hour in (0, 7, 8))
    prec = "day" if is_day_level else "minute"
    method = "gnews_rss_first_article_day" if is_day_level else "gnews_rss_first_article_minute"
    arch_url, arch_ok = client.verify_wayback(best["url"], best["pub_unix"])
    return {
        "t_news_unix": int(best["pub_unix"]),
        "t_news_utc": unix_to_iso(int(best["pub_unix"])),
        "t_news_precision": prec,
        "t_news_method": method,
        "t_news_is_inferred": False,
        "t_news_public_at_utc": unix_to_iso(int(best["pub_unix"])),
        "source_url": best["url"],
        "source_url_is_external": True,
        "archive_url": arch_url,
        "archive_verified": arch_ok,
        "news_article_title": best["title"],
    }


def run() -> None:
    db = open_cache()
    client = NewsClient(db)

    events = pd.read_parquet(V3_DATA_DIR / "events.parquet")
    if "news_article_title" not in events.columns:
        events["news_article_title"] = None
    if "archive_verified" not in events.columns:
        events["archive_verified"] = False

    # 1. Source news timestamps for inferred tier_c Polymarket groups (prioritize validation, then train, then holdout)
    tc_mask = (events["label_tier"] == "tier_c") & (events["t_news_is_inferred"] == True)
    split_order = {"validation": 0, "train": 1, "holdout": 2}
    tc_groups = (
        events[tc_mask]
        .assign(_ord=events.loc[tc_mask, "split"].map(split_order).fillna(3))
        .sort_values(["_ord", "volume_usdc"], ascending=[True, False])
        .drop_duplicates(subset=["event_group_id"])
    )

    print(f"[step1b] Sourcing external news for {len(tc_groups)} Tier C event groups...", flush=True)
    upgraded_tc_groups = 0
    upgraded_tc_rows = 0

    def _work_tc(rec: dict):
        return rec["event_group_id"], source_event_row(
            client,
            str(rec["question"]),
            int(rec["created_unix"]),
            int(rec["resolved_unix"]),
            int(rec["yes_won"]),
        )

    with ThreadPoolExecutor(max_workers=6) as pool:
        futs = [pool.submit(_work_tc, rec) for rec in tc_groups.to_dict("records")]
        for idx, fut in enumerate(as_completed(futs), start=1):
            gid, hit = fut.result()
            if hit is not None:
                m = (events["event_group_id"] == gid) & (events["label_tier"] == "tier_c")
                m_valid = (
                    m
                    & (events["created_unix"] <= hit["t_news_unix"])
                    & (events["resolved_unix"] + 3600 >= hit["t_news_unix"])
                )
                n_upd = int(m_valid.sum())
                if n_upd > 0:
                    for col, val in hit.items():
                        events.loc[m_valid, col] = val
                    upgraded_tc_groups += 1
                    upgraded_tc_rows += n_upd
            if idx % 25 == 0 or idx == len(tc_groups):
                print(
                    f"[step1b] Tier C progress {idx}/{len(tc_groups)}: "
                    f"sourced_groups={upgraded_tc_groups}, sourced_rows={upgraded_tc_rows}",
                    flush=True,
                )

    # 2. Source news timestamps for inferred Kalshi cases (11 distinct cases)
    ka_mask = (events["venue"] == "kalshi") & (events["t_news_is_inferred"] == True)
    ka_cases = events[ka_mask].drop_duplicates(subset=["source_case_id"])
    print(f"[step1b] Sourcing external news for {len(ka_cases)} Kalshi cases...", flush=True)
    upgraded_ka_cases = 0
    upgraded_ka_rows = 0
    for _, krep in ka_cases.iterrows():
        cid = krep["source_case_id"]
        hit = source_event_row(
            client,
            f"Kalshi {krep['question']}",
            int(krep["created_unix"]),
            int(krep["resolved_unix"]),
            int(krep["yes_won"]) if pd.notna(krep["yes_won"]) else 1,
        )
        if hit is not None:
            m = (events["venue"] == "kalshi") & (events["source_case_id"] == cid)
            m_valid = (
                m
                & (events["created_unix"] <= hit["t_news_unix"])
                & (events["resolved_unix"] + 3600 >= hit["t_news_unix"])
            )
            n_upd = int(m_valid.sum())
            if n_upd > 0:
                # Preserve primary enforcement source_url if it is already an external CFTC/Kalshi/news URL
                for col, val in hit.items():
                    if col in ("source_url", "source_url_is_external"):
                        continue
                    events.loc[m_valid, col] = val
                # Only overwrite source_url if the existing one was a kalshi.com/markets/ link
                non_ext = m_valid & (events["source_url_is_external"] == False)
                if non_ext.any():
                    events.loc[non_ext, "source_url"] = hit["source_url"]
                    events.loc[non_ext, "source_url_is_external"] = True
                upgraded_ka_cases += 1
                upgraded_ka_rows += n_upd

    # 3. Verify Wayback CDX snapshots for all direct publisher external source_urls
    direct_urls = events[
        (events["source_url_is_external"] == True)
        & ~events["source_url"].fillna("").str.contains("news.google.com", regex=False)
    ]["source_url"].dropna().unique().tolist()
    for u in direct_urls:
        arch, ok = client.verify_wayback(u, 1767225600)
        if ok:
            m_u = events["source_url"] == u
            events.loc[m_u, "archive_url"] = arch
            events.loc[m_u, "archive_verified"] = True

    # Recompute group-level chronological splits so split isolation stays 100% intact
    grp_max = events.groupby("event_group_id")["t_news_unix"].max()
    grp_split = grp_max.map(
        lambda ts: "train" if ts < TRAIN_END_UNIX else ("validation" if ts < VAL_END_UNIX else "holdout")
    ).to_dict()
    events["split"] = events["event_group_id"].map(grp_split)

    # Save updated events.parquet, kalshi_events.parquet, and splits.parquet
    events.to_parquet(V3_DATA_DIR / "events.parquet", index=False, compression="zstd")
    ke = events[events["venue"] == "kalshi"].copy()
    ke.to_parquet(V3_DATA_DIR / "kalshi_events.parquet", index=False, compression="zstd")

    splits = pd.DataFrame(
        [
            {
                "event_group_id": gid,
                "split": grp_split[gid],
                "is_locked_holdout": grp_split[gid] == "holdout",
                "group_latest_t_news_unix": int(grp_max[gid]),
                "group_latest_t_news_utc": unix_to_iso(int(grp_max[gid])),
                "n_events": int((events["event_group_id"] == gid).sum()),
            }
            for gid in sorted(grp_split)
        ]
    )
    splits.to_parquet(V3_DATA_DIR / "splits.parquet", index=False, compression="zstd")

    db.close()
    print(
        f"[step1b] Done: Tier C upgraded {upgraded_tc_rows} rows ({upgraded_tc_groups} groups) | "
        f"Kalshi upgraded {upgraded_ka_rows} rows ({upgraded_ka_cases} cases) | "
        f"Total sourced rows={int((events['t_news_is_inferred']==False).sum())}/{len(events)}",
        flush=True,
    )


if __name__ == "__main__":
    run()
