"""Coverage diagnostics for the audited tape; these are not canonical positions."""

from collections import Counter, defaultdict

from .ingest import LEGACY, V3, parquet


def legacy_position_coverage(market_rows):
    proxies = [r for r in market_rows if r["candidates"] and r["venue"] == "polymarket"]
    claims = defaultdict(set)
    for link in parquet(LEGACY, "claim_wallet_links", "claim_id case_id wallet"):
        if link["wallet"]:
            claims[link["case_id"], link["claim_id"]].add(link["wallet"].lower())
    tape = defaultdict(list)
    for file in sorted((V3 / "fills").glob("month=*/condition=*.parquet")):
        tape[file.stem.removeprefix("condition=")].append(file)
    diagnostics = []
    for row in proxies:
        market = row["market_id"]
        wallets = defaultdict(set)
        for candidate in row["candidates"]:
            for wallet in claims[row["case_id"], candidate["claim_id"]]:
                wallets[wallet].add(candidate["side"])
        pre_fills = Counter()
        fills = 0
        for file in tape[market]:
            part = parquet(file.parent, file.stem, "wallet block_timestamp")
            fills += len(part)
            for fill in part:
                wallet = (fill["wallet"] or "").lower()
                if wallet in wallets and row["legacy_open_at"] <= fill["block_timestamp"] < row["legacy_cutoff_at"]:
                    pre_fills[wallet] += 1
        diagnostics.append({
            "market_id": market, "case_id": row["case_id"], "known_at": row["known_at"],
            "legacy_taker_fill_count": fills, "order_filled_count": None, "wallets": [
                {"wallet": wallet, "alleged_sides": sorted(sides), "complete": False,
                 "legacy_pre_cutoff_taker_fills": pre_fills[wallet],
                 "reason": ("NO_LEGACY_TAKER_TAPE" if not fills else
                            "NO_MAKER_TRANSFER_AND_OPENING_BALANCE_RECONCILIATION")}
                for wallet, sides in sorted(wallets.items())
            ],
        })
    return diagnostics
