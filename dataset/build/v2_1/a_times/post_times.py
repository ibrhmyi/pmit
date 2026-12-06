"""Convert primary publishers' public X and Telegram post times to UTC."""

import argparse
import csv
import sys
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit


def post_time(platform, url, stated_datetime):
    parts = urlsplit(url)
    path = parts.path.strip("/").split("/")
    if parts.scheme != "https":
        raise ValueError("Expected an HTTPS post URL")
    if platform == "x" and parts.hostname in {"x.com", "twitter.com"}:
        if len(path) != 3 or path[1] != "status" or not path[2].isdigit():
            raise ValueError("Expected an X status URL")
        if stated_datetime:
            raise ValueError("X time must come from the Snowflake ID")
        milliseconds = (int(path[2]) >> 22) + 1288834974657
        return path[2], datetime(1970, 1, 1, tzinfo=timezone.utc) + timedelta(
            milliseconds=milliseconds
        )
    if platform == "telegram" and parts.hostname == "t.me":
        if path[0] == "s":
            path = path[1:]
        if len(path) != 2 or not path[1].isdigit():
            raise ValueError("Expected a public Telegram post URL")
        stamp = datetime.fromisoformat(stated_datetime)
        if stamp.utcoffset() is None:
            raise ValueError("Telegram datetime must include an offset")
        return "/".join(path), stamp.astimezone(timezone.utc)
    raise ValueError("Platform and post URL do not match")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=argparse.FileType(encoding="utf-8"))
    args = parser.parse_args()
    rows = csv.DictReader(args.input)
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow([*rows.fieldnames, "post_id", "exact_utc", "minute_utc"])
    for row in rows:
        post_id, stamp = post_time(row["platform"], row["url"], row["stated_datetime"])
        writer.writerow([
            *row.values(), post_id, stamp.isoformat().replace("+00:00", "Z"),
            stamp.strftime("%Y-%m-%dT%H:%M:00Z"),
        ])


if __name__ == "__main__":
    main()
