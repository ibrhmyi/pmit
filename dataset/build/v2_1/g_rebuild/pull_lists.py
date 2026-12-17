"""A77: the Data API v2 pull lists for a rebuild, split for 3 parallel pullers.
Case and twin markets: exactly the condition ids of logs/data_api_snapshot_*.csv (pull = case* / twin*), the v2.0.0 pull
lists (build/v1/fills.py takes every post-HF_END row of every file in the pull dir, so pulling more markets would add rows
v2.0.0 never had). Markets of data/markets.csv / data/twin_markets.csv outside those lists are only counted (stdout).
Wallets: every address in data/wallet_labels.csv.
Pullers skip files that already exist, so a rerun only fetches what is new.
Usage: python3 pull_lists.py <dataset_dir> <out_dir>"""
import csv, glob, os, sys

DS, OUT = sys.argv[1:3]
os.makedirs(OUT, exist_ok=True)
case, twin = set(), set()
for p in sorted(glob.glob(os.path.join(DS, "logs", "data_api_snapshot_*.csv"))):
    for r in csv.DictReader(open(p)):
        (case if r["pull"].startswith("case") else twin if r["pull"].startswith("twin") else set()).add(r["condition_id"].lower())
mk = {r["condition_id"].lower() for r in csv.DictReader(open(os.path.join(DS, "data", "markets.csv"))) if r.get("condition_id", "").startswith("0x")}
print("markets.csv condition ids not in a pull list (tape only):", len(mk - case))
tp = os.path.join(DS, "data", "twin_markets.csv")
if os.path.exists(tp):
    tw = {r["twin_condition_id"].lower() for r in csv.DictReader(open(tp)) if r.get("twin_condition_id", "").startswith("0x")}
    print("twin_markets.csv condition ids not in a pull list:", len(tw - twin))
wal = {r["address"].lower() for r in csv.DictReader(open(os.path.join(DS, "data", "wallet_labels.csv"))) if r.get("address", "").startswith("0x")}
for name, s in (("case", case), ("twin", twin), ("wallets", wal)):
    s = sorted(s)
    for k in range(3):
        open(os.path.join(OUT, f"{name}_{k}.txt"), "w").write("".join(x + "\n" for x in s[k::3]))
    print(name, len(s))
