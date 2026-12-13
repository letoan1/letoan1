"""Read commit search results in memory. Only four aggregate integers leave this job."""
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ZONE = ZoneInfo("Asia/Ho_Chi_Minh")


def page(token, query, number):
    args = ["gh", "api", "-X", "GET", "search/commits", "-f",
            "q=author:letoan1 " + query, "-f", "per_page=100", "-f",
            f"page={number}", "-f", "sort=author-date", "-f", "order=desc",
            "--jq", "{n:.total_count, partial:.incomplete_results, items:[.items[]|"
            "[.repository.id,.sha,.commit.author.date,.repository.private]]}"]
    for wait in (0, 8, 65):
        time.sleep(wait)
        try:
            result = json.loads(subprocess.check_output(
                args, timeout=50, stderr=subprocess.DEVNULL,
                env={"GH_TOKEN": token, "PATH": os.environ["PATH"], "HOME": os.environ["HOME"]}))
            if result["partial"] is False:
                return result
        except (subprocess.SubprocessError, ValueError):
            continue
    raise RuntimeError("Search incomplete")


def history(token, query="", lo=0, hi=None):
    # Split the date range to stay below the 1,000-result search ceiling.
    if hi is None:
        hi = int(time.time()) + 86400
    first = page(token, query, 1)
    size = first["n"]
    if size > 1000:
        if hi <= lo:
            raise RuntimeError("Search window too dense")
        newest = int(datetime.fromisoformat(first["items"][0][2].replace("Z", "+00:00")).timestamp())
        mid = min(hi-1, newest-180*86400)
        if mid <= lo:
            mid = (lo+hi)//2
        def window(a, b):
            def utc(t):
                return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            return history(token, f"author-date:{utc(a)}..{utc(b)}", a, b)
        entries = window(mid+1, hi) | window(lo, mid)
    else:
        entries = {}
        for i in range(1, (size + 99)//100 + 1):
            batch = first if i == 1 else page(token, query, i)
            for repo, sha, stamp, private in batch["items"]:
                when = datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone(ZONE)
                entries[repo, sha] = (when, private)
    if len(entries) != size:
        raise RuntimeError("Inconsistent pagination")
    return entries


def summarize(entries, day, baseline):
    if not any(private for _, private in entries.values()):
        raise RuntimeError("Missing private access")
    try:
        start = day.replace(year=day.year-1) + timedelta(days=1)
    except ValueError:
        start = day.replace(year=day.year-1, day=28) + timedelta(days=1)
    dates = [t for t, _ in entries.values()]
    recent = sum(start <= d.date() <= day for d in dates)
    if len(dates) < baseline or not recent:
        raise RuntimeError("Commit coverage dropped")
    best = run = 0
    last = None
    for date in sorted({d.date() for d in dates}):
        run = run+1 if last and date-last == timedelta(days=1) else 1
        best = max(best, run)
        last = date
    return [len(dates), recent, best, sum(d.hour < 6 for d in dates)]


def main():
    import re
    tokens = os.environ.pop("PROFILE_STATS_TOKEN", "").split()
    if not tokens:
        with open(os.environ["GITHUB_OUTPUT"], "a") as out:
            print("pending=true", file=out)
        print("No stats secret yet. Using the existing aggregate snapshot.")
        return
    merged = {}
    for token in tokens:
        merged.update(history(token))
    match = re.search(r'(\d+) lifetime commits', Path('status.svg').read_text())
    if not match:
        raise RuntimeError("No reference count")
    result = summarize(merged, datetime.now(ZONE).date(), int(match[1]))
    with open(os.environ["GITHUB_OUTPUT"], "a") as out:
        print("totals=" + json.dumps(result, separators=(",", ":")), file=out)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        sys.exit("Unable to verify full commit coverage. Check token scope, expiration and search quota.")
