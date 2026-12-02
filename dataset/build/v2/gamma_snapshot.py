"""A69: frozen Gamma profile snapshot. Consolidates every cached Gamma profile look-up (logs/gamma_raw/profiles_created_run7.csv and
logs/gamma_raw/profile_<address>.json) into logs/gamma_profiles_snapshot_v2.csv (address, created_at, error, fetched_utc, source_file;
no names, pseudonyms or user ids) and out/v2/gamma_profiles_snapshot_v2.parquet. With --fetch <address list file>, addresses not yet
in the snapshot are looked up ONCE (public endpoint, 4 threads) and appended with their fetch time; this is run before the build,
never during it. Readers (build/v1/coordinated.py, build/v1/hard_negatives.py with PMITC_GAMMA_SNAPSHOT set) read only the snapshot.
Usage: python3 build/v2/gamma_snapshot.py [--fetch <file>] [--dry-run]   (--dry-run: consolidate caches into out/v2 only, no fetch)"""
import concurrent.futures as cf, csv, datetime, glob, hashlib, json, os, sys, time, urllib.error, urllib.parse, urllib.request
import pandas as pd

D = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RAW = os.path.join(D, "logs", "gamma_raw"); DRY = "--dry-run" in sys.argv
SNAP = os.path.join(D, "out", "v2", "gamma_profiles_snapshot_v2_dryrun.csv") if DRY else os.path.join(D, "logs", "gamma_profiles_snapshot_v2.csv")
COLS = ["address", "created_at", "error", "fetched_utc", "source_file"]
if os.path.exists(SNAP):
    snap = pd.read_csv(SNAP, dtype=str, keep_default_na=False)
else:
    pc = pd.read_csv(os.path.join(RAW, "profiles_created_run7.csv"), dtype=str, keep_default_na=False)
    rows = [dict(address=a.lower(), created_at=c, error=e, fetched_utc="", source_file="logs/gamma_raw/profiles_created_run7.csv") for a, c, e in pc[["address", "created_at", "error"]].values]
    seen = {r["address"] for r in rows}
    for p in sorted(glob.glob(os.path.join(RAW, "profile_*.json"))):
        a = os.path.basename(p)[8:-5].lower()
        if a in seen:
            continue
        d = json.load(open(p))
        rows.append(dict(address=a, created_at=(d.get("createdAt") or "") if isinstance(d, dict) else "",
                         error=(d.get("error") or "") if isinstance(d, dict) and not d.get("createdAt") else "",
                         fetched_utc=datetime.datetime.fromtimestamp(os.path.getmtime(p), datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                         source_file="logs/gamma_raw/" + os.path.basename(p)))
    snap = pd.DataFrame(rows, columns=COLS)
if "--fetch" in sys.argv and not DRY:
    want = sorted({x.strip().lower() for x in open(sys.argv[sys.argv.index("--fetch") + 1]) if x.strip()} - set(snap.address))
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    def look(a):
        for i in range(5):
            try:
                d = json.load(urllib.request.urlopen(urllib.request.Request("https://gamma-api.polymarket.com/public-profile?" + urllib.parse.urlencode({"address": a}),
                                                                            headers={"User-Agent": "curl/8.5.0"}), timeout=60))
                return dict(address=a, created_at=d.get("createdAt") or "", error="", fetched_utc=now, source_file="A69 fetch")
            except urllib.error.HTTPError as ex:
                if ex.code == 404:
                    return dict(address=a, created_at="", error="not_found", fetched_utc=now, source_file="A69 fetch")
                time.sleep(2 ** i)
            except Exception:
                time.sleep(2 ** i)
        return dict(address=a, created_at="", error="fetch_failed", fetched_utc=now, source_file="A69 fetch")
    with cf.ThreadPoolExecutor(4) as ex:
        new = list(ex.map(look, want))
    snap = pd.concat([snap, pd.DataFrame(new, columns=COLS)], ignore_index=True)
    print("fetched", len(new), pd.DataFrame(new, columns=COLS).error.value_counts().to_dict() if new else {})
snap = snap.drop_duplicates("address", keep="first").sort_values("address")
_ok = snap.address.str.match(r"^0x[0-9a-f]{40}$")  # the run-7 cache holds 2 corrupted rows (two addresses joined, fetch_failed): dropped and counted
print("malformed cache rows dropped:", int((~_ok).sum())); snap = snap[_ok]
os.makedirs(os.path.dirname(SNAP), exist_ok=True); snap.to_csv(SNAP, index=False)
os.makedirs(os.path.join(D, "out", "v2"), exist_ok=True)
if not DRY:
    snap.to_parquet(os.path.join(D, "out", "v2", "gamma_profiles_snapshot_v2.parquet"), index=False)
print(len(snap), "addresses;", (snap.created_at != "").sum(), "with created_at; sha256", hashlib.sha256(open(SNAP, "rb").read()).hexdigest())
