# A76: Polymarket handle resolution

On 2026-12-05, [`resolve_handles_v21.py`](resolve_handles_v21.py) ran one Gamma public-search query for each in-scope queue row and checked public Data API v2 activity where the inputs could support verification. Labels in PMIT are public allegations, not findings.

## Results

[`handle_checks_v21.csv`](handle_checks_v21.csv) records the five checks. A dash means a check was not applicable or no activity query was made; it does not mean zero fills. No API errors were recorded.

| Handle | Name candidates | Match tier | Trade fills | Decision |
|---|---:|---|---:|---|
| `ricosuave666` | 1 | Exact | 0 | `no_fills` |
| `rundeep` | 1 | Case-insensitive | — | `no_claimed_market_side` |
| `AlphaRaccoon` | 0 | — | — | `no_name_match` |
| `Burdensome-Mix` | 0 | — | — | `no_name_match` |
| `OnlyBibi2026` | 0 | — | — | `no_name_match` |

[`summary_v21.json`](summary_v21.json) reports rows and independent A37 `benchmark_group_id` groups, both before and after dropping `bubblemaps-military-cluster` and `zachxbt-axiom-2026-02`:

| Result | All (rows / groups) | Excluding both (rows / groups) |
|---|---:|---:|
| Retried | 5 / 4 | 5 / 4 |
| Unresolved | 5 / 4 | 5 / 4 |
| Resolved | 0 / 0 | 0 / 0 |
| Net-new wallets | 0 / 0 | 0 / 0 |

[`resolved_wallets_v21.csv`](resolved_wallets_v21.csv) and [`queue_updates_v21.csv`](queue_updates_v21.csv) are intentionally header-only. No shared wallet, queue, label, or release table was changed. The lead has no A76 inserts, queue changes, or Gamma snapshot extensions to apply from this run.

## Not done and limitations

- The retry used profile names only. It did not match pseudonyms, reuse older audit results as live evidence, or revisit items whose input status started with `resolved`. The historical audit already matched `rundeep` and `Burdensome-Mix` to wallet rows in their respective cases; those existing rows are unaffected. These historical references are in [`logs/handle_checks_run7.csv`](../../../logs/handle_checks_run7.csv) and [`release/data/wallets.csv`](../../../release/data/wallets.csv).
- `rundeep` has no A35 market/side row linked to a claim naming the handle in its subject, so the resolver did not query its activity or borrow a side from another claim. `OnlyBibi2026` also has no case market in [`data/markets.csv`](../../../data/markets.csv); the earlier name-match gate is the decision recorded in its output row. The resolver uses [`data/claims.csv`](../../../data/claims.csv) and [`release/data/claim_positions.csv`](../../../release/data/claim_positions.csv) for the claim-side gate.
- A zero-profile-match or zero-fill result describes the observed API response, not proof that a profile or trade never existed. The live API can change. The acceptance rules and proposed protocol clarifications are in [`DECISIONS.md`](DECISIONS.md) and [`PROTOCOL_NOTES.md`](PROTOCOL_NOTES.md).
- Independent hostile review was not available in this session. This folder was checked locally for the scripted decisions, output consistency, unresolved addresses, and withheld-name hashes.

## Reproduction

From the repository root, with Python 3.13:

```bash
python dataset/build/v2_1/f_handles/resolve_handles_v21.py --dry-run
python -m pytest -q dataset/build/v2_1/f_handles/test_resolve_handles_v21.py
# Explicit new live run: overwrites the checked-in observation with current API results.
python dataset/build/v2_1/f_handles/resolve_handles_v21.py
```
