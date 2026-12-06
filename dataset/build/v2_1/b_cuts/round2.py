"""Reproduce Round 2 counts and optionally inspect the archived SIC revision."""

import argparse
import json
import re
from datetime import datetime, timezone
from urllib.request import urlopen

from build_audit import A71_PATH, HERE, read_csv, read_git_csv, row_key, utc, write


ROUND1 = "f1d575c99477c34a04a0b7791686f93def147c5e"
ROUND2_A71 = "c4535dcaf64a9349e5de1a5488b911e67f402767"
PREFIX = "dataset/build/v2_1/b_cuts"


def compare_counts(output_path):
    key_fields = ("subset", "status", "reason_code")
    metrics = ("market_rows", "distinct_conditions", "cases", "independent_groups")
    rounds = (
        read_git_csv(ROUND1, f"{PREFIX}/audit_counts.csv"),
        read_csv(HERE / "audit_counts.csv"),
    )
    before, after = ({tuple(r[k] for k in key_fields): r for r in rows} for rows in rounds)
    fields = (*key_fields, *(f"{metric}_{suffix}" for metric in metrics
                            for suffix in ("round1", "round2", "delta")))
    rows = []
    for key in sorted(before.keys() | after.keys()):
        row = dict(zip(key_fields, key))
        for metric in metrics:
            old = int(before.get(key, {}).get(metric, 0))
            new = int(after.get(key, {}).get(metric, 0))
            row.update({f"{metric}_round1": old, f"{metric}_round2": new,
                        f"{metric}_delta": new - old})
        rows.append(row)
    write(output_path, fields, rows)


def snowflake_time(post_id):
    ms = (post_id >> 22) + 1288834974657
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat(timespec="milliseconds")


def later_embeds(publication, post_ids):
    return sorted(t for post_id in set(post_ids)
                  if utc(t := snowflake_time(post_id)) > utc(publication))


def read_archive():
    from bs4 import BeautifulSoup

    study = next(r for r in json.loads((HERE / "audit_inputs.json").read_text())["groups"]
                 if r["id"] == "U001")
    source = next(r for r in study["sources"] if r["publisher"] == "SIC Notícias")
    with urlopen(source["url"], timeout=30) as response:
        page = BeautifulSoup(response.read().decode("utf-8", errors="replace"), "html.parser")
    metadata = next(json.loads(s.get_text()) for s in page.select('script[type="application/ld+json"]')
                    if '"datePublished"' in s.get_text())
    print("SIC:", metadata["datePublished"], metadata["dateModified"], metadata["headline"])
    print("SIC byline:", page.select_one('meta[property="impresa:author"]')["content"])
    times = [tag.get_text(strip=True) for tag in page.find_all("time")
             if tag.get("datetime") == metadata["datePublished"]]
    post_ids = [int(post_id) for block in page.select("blockquote.twitter-tweet")
                for post_id in re.findall(r"/status/(\d+)", str(block))]
    later = later_embeds(metadata["datePublished"], post_ids)
    print("SIC visible publication labels:", times)
    print("SIC later embeds:", ", ".join(later))
    assert metadata["datePublished"] == source["time"]
    assert source["quote"] in page.get_text(" ", strip=True)
    assert times == [""] and later
    assert utc(later[-1]) <= utc(metadata["dateModified"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", action="store_true", help="also replay the SIC Wayback page")
    args = parser.parse_args()
    compare_counts(HERE / "round2_counts.csv")
    scope = {row_key(r) for r in read_csv(HERE / "scope.csv")}
    w067 = {row_key(r) for r in read_git_csv(ROUND2_A71, A71_PATH)
            if r["t_news_verification_id"] == "W067"}
    print(f"W067: {len(w067)} A71 row(s), {len(w067 & scope)} A72 keys")
    for post_id in (2114852397130596538, 2114852585723273400, 2114858773101601042,
                    1987730498374828252):
        print(f"X {post_id}: {snowflake_time(post_id)}")
    if args.archive:
        read_archive()


if __name__ == "__main__":
    main()
