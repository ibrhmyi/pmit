# Workstream 1d: Money Graph for Labelled Wallets (PMIT v2.1.0, Amendment A74)

> **Disclaimer:** Every label is a public allegation by a named source, not a finding of guilt. No table or text contains personal names of alleged actors, and no unflagged third-party address is expanded, attributed, or published. **Leakage warning:** `funding_edges.csv` and `wallet_funding.csv` exist only for flagged/labelled wallets and **must never be used as model inputs or fed to any score**.

## What Was Done

All outputs are produced by rerunnable scripts in this folder (`extract_first_buys.py` and `run_moneygraph_v21.py`) and verified by `verify_outputs.py`:

1. **First case-market BUY extraction (`extract_first_buys.py` -> `first_case_buys.csv`)**:
   - Extracted the exact first case-market `BUY` trade (A34 economic view, `econ_side == 'BUY'`) for all **153** labelled `(wallet, case_id)` rows (**152** distinct wallets across **26** independent case groups, `benchmark_group_id`) from `fills_part001..003` (SHA-256 verified against `dataset/release/MANIFEST.json`).
   - Exact timestamp agreement with `wallets.first_case_fill_utc` for **153 / 153** rows (`2023-03-06T15:45:03Z` .. `2026-10-09T20:37:10Z`).
2. **Full-history Polygon ERC-20 USDC / USDC.e scan (`run_moneygraph_v21.py`)**:
   - Used the A74 public Polygon PoS (`chainid=137`) JSON-RPC fallback (`https://polygon.gateway.tenderly.co` for `eth_getLogs`, `https://rpc-mainnet.matic.quiknode.pro` + Tenderly failover for tx, receipt, and block timestamps) across **63,530,677 blocks** (`35,000,000` on `2022-10-30T20:33:08Z` through `98,530,676` on `2026-12-05T20:11:44Z`) with **0 skipped block ranges** (`coverage.json`).
   - Covered the full A74 flagged union of **170** distinct wallets: all 152 distinct labelled wallets (`label_broad | label_standard | label_strict`) plus 18 additional `L4_cluster_member` wallets (8 `context` safe-owner funders and 10 unconfirmed suspected cluster wallets).
3. **Verified funding edges (`funding_edges.csv`, `coverage.json`)**:
   - Found **19** verified Polygon USDC / USDC.e transfers strictly between flagged wallets (`14` native `USDC` transfers in `nobel-peace-2025` from common funder `0xe20696...` to all 8 Safe proxies; `5` `USDC.e` transfers between flagged wallets in `zachxbt-axiom-2026-02`), spanning **10** distinct directed pairs (`11` direct-funder edges; `3` matching claimed edges in `edges.parquet`, `16` newly discovered on-chain between already-flagged wallets).
4. **Claimed-link verification (`claimed_links_checked.csv`, `contradictions_v21.csv`, `coverage.json`)**:
   - Checked all **284** rows in `dataset/release/data/edges.parquet` touching the 170-wallet flagged set (`28` with both endpoints flagged):
     - **`confirmed`: 52** (`22` `tx_receipt_both_endpoints_present`, `14` `tx_receipt_relay_leg_endpoint_verified_on_polygon`, `8` `tx_calldata_and_receipt_safe_owner_verified` for `ED0080`–`ED0087`, `5` `direct_flagged_transfer_matched_no_tx_in_edge`, `3` `tx_receipt_endpoints_and_transfer_matched`).
     - **`not_found`: 232** (kept reported, never removed — see Null Results below).
     - **`contradicted`: 0** (`contradictions_v21.csv` has 0 rows).
5. **Per-wallet pre-trade funding metrics (`wallet_funding.csv`, `coverage.json`)**:
   - Verified pre-trade inbound `USDC`/`USDC.e` funding for **148 / 153** labelled `(wallet, case_id)` rows (**96.7%**; **23 / 26** independent case groups).
   - **0** rows have `hours_funding_to_first_trade < 0`; **0** rows have `bet_share_of_deposit > 1.0`.

## Wallet Funding Summary (With and Without Major Clusters)

Sample size is **independent case groups (`benchmark_group_id`)**, reported alongside `(wallet, case_id)` row counts. Source: `run_moneygraph_v21.py` -> `coverage.json` and `wallet_funding.csv`.

| Subset | Case groups (found / all) | Rows (found / all) | Median hours funding -> 1st trade (IQR) | Median 1st funding USDC (IQR) | Median 1st bet USDC (IQR) | Median bet share of deposit (IQR) |
|---|---:|---:|---:|---:|---:|---:|
| **All labelled (`label_broad`)** | 23 / 26 | 148 / 153 | 0.98h (0.07–18.42) | $999.95 ($18.36–$9,995.99) | $1,058.40 ($141.68–$2,925.41) | 0.1468 (0.0117–0.3712) |
| Excl. `bubblemaps-military-cluster` | 22 / 25 | 83 / 88 | 0.89h (0.06–74.74) | $1,382.33 ($325.04–$18,080.72) | $317.29 ($97.27–$2,088.23) | 0.0980 (0.0074–0.4759) |
| Excl. `zachxbt-axiom-2026-02` | 22 / 25 | 137 / 142 | 1.12h (0.16–21.46) | $648.95 ($14.99–$9,422.76) | $1,006.18 ($138.99–$2,836.60) | 0.1469 (0.0115–0.3273) |
| **Excl. both major clusters** | 21 / 24 | 72 / 77 | 3.62h (0.09–95.73) | $1,037.48 ($295.73–$11,812.43) | $234.00 ($73.82–$1,280.66) | 0.0898 (0.0063–0.4280) |
| `label_standard` | 8 / 10 | 121 / 125 | 1.00h (0.07–8.51) | $597.99 ($13.49–$9,559.14) | $1,131.80 ($150.20–$2,881.12) | 0.1469 (0.0226–0.3047) |
| `label_standard` excl. both clusters | 6 / 8 | 45 / 49 | 7.95h (0.11–89.13) | $978.56 ($283.06–$2,821.45) | $198.50 ($81.00–$1,080.00) | 0.0674 (0.0067–0.3273) |
| `label_strict` | 7 / 8 | 27 / 30 | 0.18h (0.04–52.04) | $10,000.00 ($1,977.65–$38,008.38) | $2,807.38 ($1,298.47–$7,924.96) | 0.1342 (0.0433–0.5300) |
| `label_strict` excl. both clusters | 5 / 6 | 6 / 9 | 55.58h (3.10–1,335.37) | $735.23 ($97.21–$30,342.61) | $1,238.34 ($251.76–$3,364.76) | 0.0260 (0.0053–0.7062) |

*Key observation on cluster dominance:* Removing `bubblemaps-military-cluster` and `zachxbt-axiom-2026-02` increases median funding-to-first-trade time from **0.98h** to **3.62h** across all labelled wallets (and from **0.18h** to **55.58h** in `label_strict`, where only 5 independent case groups remain with verified funding).

## Not Done

- **Etherscan V2 API run (`ETHERSCAN_API_KEY`)**: no `ETHERSCAN_API_KEY` or private archive RPC secret is provisioned in the build environment. Per A74, the public Polygon JSON-RPC fallback was used instead. Consequently, **unclaimed native-POL-only transfers** (external or internal) between flagged wallets cannot be enumerated by address (native `POL` is verified only for claimed Polygon `tx` hashes in `edges.parquet`).
- **Non-Polygon claimed edges (`49` rows in `claimed_links_checked.csv`)**: edges on Ethereum (`1`, 19 rows), Arbitrum (`42161`, 11 rows), Base (`8453`, 10 rows), Optimism (`10`, 8 rows), and Monad/chain `143` (1 row) are outside Polygon `chainid=137` scope.
- **Polymarket USD (`pUSD`, `0xc011a7e12a19f7b1f670d46f03b03f3342e82dfb`)**: excluded under A74's explicit token scope (`USDC`, `USDC.e`, `POL`).

## Null Results & Limitations

1. **232 `not_found` claimed edges (`claimed_links_checked.csv`)**:
   - `153` `no_matching_polygon_transfer_found`: mostly `relay_order` / `direct_withdrawal` rows whose `tx` field is a non-hash label or Relay request ID rather than a Polygon transaction hash, or whose intermediate hop is an unflagged bridge/exchange address.
   - `49` `non_polygon_chain:*`: claimed links on chains `1`, `10`, `143`, `42161`, `8453`.
   - `30` `tx_not_found_on_polygon_137`: 0x64 hashes tagged Polygon (`relay_deposit` / Relay request IDs) that do not exist as Polygon transactions on `chainid=137`.
   - Per A74 and `moneygraph` governance rules, `not_found` links are reported and **never** removed from `edges.parquet`.
2. **5 `covered_no_prior_inbound_usdc` rows (`wallet_funding.csv`)**:
   - All 5 (`3` in `world-cup-2026-06`, `1` in `eurovision-2027-host-city-0xe9bc`, `1` in `ballon-dor-2026`, first trades in June–October 2026) had 0 inbound `USDC`/`USDC.e` transfers before their first case-market buy (their earliest `USDC.e` transfers occurred 3 hours to 18 days *after* their first buy). Direct receipt inspection of their first case-market buy transactions confirmed they traded using Polymarket's 2026 collateral token **`Polymarket USD` (`pUSD`, `0xc011a7e12a19f7b1f670d46f03b03f3342e82dfb`)**, which is outside A74's `USDC`/`USDC.e`/`POL` scope.
3. **`safe_owner` verification note**:
   - Shipped `dataset/tools/moneygraph/moneygraph.py` only inspects `tx.from`, `tx.to`, and ERC-20 `Transfer` logs, which falsely flags the 8 `nobel-peace-2025` Gnosis Safe creation edges (`ED0080`–`ED0087`) as `contradicted`. `run_moneygraph_v21.py` (`verify_claimed_edge_v21`) checks `rcpt.status == '0x1'` and endpoint presence in `tx.input` / receipt logs for `kind == 'safe_owner'`, confirming all 8 (`tx_calldata_and_receipt_safe_owner_verified`).
4. **Total inbound USDC denominator**:
   - `total_inbound_usdc_before_first_buy` sums all non-self Polygon `USDC`/`USDC.e` transfers to the wallet strictly before `first_case_buy_utc` in blocks `[35,000,000, head]`. For seasoned wallets with prior Polymarket trading, this includes prior exchange payouts/redemptions as well as external deposits, which lowers `bet_share_of_deposit` relative to net external deposits alone (conservative choice avoiding unflagged-counterparty heuristics).
5. **No model input / label-only scope**:
   - These tables are strictly descriptive and cover labelled/flagged wallets only; using them as model inputs would leak the label.

## Files in This Folder

| File | Description |
|---|---|
| `DECISIONS.md` | Pre-registered conservative decisions and post-inspection notes |
| `PROTOCOL_NOTES.md` | Proposed dated notes to A74 (for lead review in A78–A85) |
| `extract_first_buys.py` | Rerunnable script extracting `first_case_buys.csv` from `fills_part001..003` |
| `first_case_buys.csv` | Exact first case-market `econ_side == 'BUY'` trades for all 153 labelled rows |
| `run_moneygraph_v21.py` | Rerunnable Polygon RPC scanner & A74 table builder |
| `funding_edges.csv` | 19 verified Polygon transfers strictly between flagged wallets |
| `wallet_funding.csv` | Per-`(wallet, case_id)` pre-trade funding metrics for all 153 labelled rows |
| `claimed_links_checked.csv` | Verification results for all 284 claimed edges touching the 170-wallet set |
| `contradictions_v21.csv` | Schema-ready contradictions table (0 rows) |
| `coverage.json` | Full machine-readable coverage, block range, and cluster-ablated summaries |
| `verify_outputs.py` | Automated integrity, privacy, and consistency checks for all outputs |

## How to Rerun

```bash
python3 dataset/build/v2_1/d_moneygraph/extract_first_buys.py
python3 dataset/build/v2_1/d_moneygraph/run_moneygraph_v21.py --end-block 98530676
python3 dataset/build/v2_1/d_moneygraph/verify_outputs.py
```
