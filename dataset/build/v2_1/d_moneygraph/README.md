# Workstream 1d: Money Graph for Labelled Wallets (PMIT v2.1.0, Amendment A74)

> **Disclaimer:** Every label is a public allegation by a named source, not a finding of guilt. No table or text contains personal names of alleged actors. `funding_edges.csv` and `wallet_funding.csv` publish **zero** unflagged third-party addresses (`claimed_links_checked.csv` echoes only the 45 unflagged counterparty addresses already published in `dataset/release/data/edges.parquet`; zero newly discovered third-party addresses are expanded or attributed). **Leakage warning:** `funding_edges.csv` and `wallet_funding.csv` exist only for flagged/labelled wallets and **must never be used as model inputs or fed to any score**.

## What Was Done

All outputs are produced by rerunnable scripts in this folder (`extract_first_buys.py` and `run_moneygraph_v21.py`) and verified by `verify_outputs.py`:

1. **First case-market BUY extraction (`extract_first_buys.py` -> `first_case_buys.csv`)**:
   - Extracted the exact first case-market economic `BUY` trade (A34/A34.1 economic view, deduplicated on `leg_id`) for all **153** labelled `(wallet, case_id)` rows (**152** distinct wallets across **26** independent case groups, `benchmark_group_id`) from `fills_part001..003` (SHA-256 verified against `dataset/release/MANIFEST.json`).
   - Exact timestamp agreement with `wallets.first_case_fill_utc` for **153 / 153** rows (`2023-03-06T15:45:03Z` .. `2026-10-09T20:37:10Z`).
2. **Full-history Polygon ERC-20 USDC / USDC.e scan (`run_moneygraph_v21.py`)**:
   - Used the A74 public Polygon PoS (`chainid=137`) JSON-RPC fallback (`https://polygon.gateway.tenderly.co` for `eth_getLogs`, `https://rpc-mainnet.matic.quiknode.pro` + Tenderly failover for tx, receipt, `eth_call`, and block timestamps) across **63,530,677 blocks** (`35,000,000` on `2022-10-30T20:33:08Z` through `98,530,676` on `2026-12-05T20:11:44Z`) with **0 skipped block ranges** (`coverage.json`).
   - Covered the full A74 flagged union of **170** distinct wallets: all 152 distinct labelled wallets (`label_broad | label_standard | label_strict`) plus 18 additional `L4_cluster_member` wallets (8 `context` safe-owner funders and 10 unconfirmed suspected cluster wallets).
3. **Verified funding edges (`funding_edges.csv`, `coverage.json`)**:
   - Found **19** verified Polygon USDC / USDC.e transfers strictly between flagged wallets across **11** distinct directed pairs (**10** earliest-flagged-inbound edges, `is_direct_funder == True`):
     - **14** native `USDC` transfers in `nobel-peace-2025` (all `unclaimed_onchain` — newly verified direct funding from common funder `0xe20696...` to all 8 Safe proxies).
     - **5** `USDC.e` transfers in `bubblemaps-military-cluster` (`us-iran-strike-2026-02-28`, all 5 `confirmed` 1-to-1 against `ED0303`, `ED0304`, `ED0306`, `ED0307`, `ED0308`).
4. **Claimed-link verification (`claimed_links_checked.csv`, `contradictions_v21.csv`, `coverage.json`)**:
   - Checked all **284** rows in `dataset/release/data/edges.parquet` touching the 170-wallet flagged set (`28` with both endpoints flagged):
     - **`confirmed`: 98** (`68` `tx_receipt_both_endpoints_present`, `14` `tx_receipt_relay_single_leg_partial_on_polygon` [partial Polygon-leg confirmation for cross-chain relays], `8` `safe_getOwners_verified_on_polygon` [ABI-decoded `getOwners()` on Polygon for `ED0080`–`ED0087`], `5` `direct_flagged_transfer_tx_match` [`ED0303`, `ED0304`, `ED0306`, `ED0307`, `ED0308`], `3` `tx_receipt_endpoints_and_transfer_matched`).
     - **`not_found`: 186** (kept reported, never removed — see Null Results below).
     - **`contradicted`: 0** (`contradictions_v21.csv` has 0 rows).
5. **Per-wallet pre-trade funding metrics (`wallet_funding.csv`, `coverage.json`)**:
   - Verified pre-trade inbound `USDC`/`USDC.e` funding for **148 / 153** labelled `(wallet, case_id)` rows (**96.7%**; **23 / 26** independent case groups).

## Cluster Ablations (With and Without Major Clusters)

Sample size is **independent case groups (`benchmark_group_id`)**, reported alongside row counts. Source: `run_moneygraph_v21.py` -> `coverage.json`.

### 1. `funding_edges.csv` and `claimed_links_checked.csv`

| Subset | `funding_edges` transfers (case groups) | `claimed_links_checked` rows (case groups) | `claimed_links` confirmed / not_found |
|---|---:|---:|---:|
| **All** | 19 (2) | 284 (4) | 98 / 186 |
| Excl. `bubblemaps-military-cluster` | 14 (1) | 47 (3) | 47 / 0 |
| Excl. `zachxbt-axiom-2026-02` | 19 (2) | 284 (4) | 98 / 186 |
| **Excl. both major clusters** | 14 (1) | 47 (3) | 47 / 0 |

### 2. `wallet_funding.csv` (Row-Weighted Medians and Median of Case-Group Medians)

| Subset | Case groups (found / all) | Rows (found / all) | Median of group medians: hours | Row-weighted median hours (IQR) | Row-weighted median 1st funding USDC (IQR) | Row-weighted median bet share (IQR) |
|---|---:|---:|---:|---:|---:|---:|
| **All labelled (`label_broad`)** | 23 / 26 | 148 / 153 | **1.00h** | 0.98h (0.07–18.42) | $999.95 ($18.36–$9,995.99) | 0.1468 (0.0117–0.3712) |
| Excl. `bubblemaps-military-cluster` | 22 / 25 | 83 / 88 | **1.15h** | 0.89h (0.06–74.74) | $1,382.33 ($325.04–$18,080.72) | 0.0980 (0.0074–0.4759) |
| Excl. `zachxbt-axiom-2026-02` | 22 / 25 | 137 / 142 | **1.22h** | 1.12h (0.16–21.46) | $648.95 ($14.99–$9,422.76) | 0.1469 (0.0115–0.3273) |
| **Excl. both major clusters** | 21 / 24 | 72 / 77 | **1.45h** | 3.62h (0.09–95.73) | $1,037.48 ($295.73–$11,812.43) | 0.0898 (0.0063–0.4280) |
| `label_standard` | 8 / 10 | 121 / 125 | **4.60h** | 1.00h (0.07–8.51) | $597.99 ($13.49–$9,559.14) | 0.1469 (0.0226–0.3047) |
| `label_standard` excl. both | 6 / 8 | 45 / 49 | **10.24h** | 7.95h (0.11–89.13) | $978.56 ($283.06–$2,821.45) | 0.0674 (0.0067–0.3273) |
| `label_strict` | 7 / 8 | 27 / 30 | **6.26h** | 0.18h (0.04–52.04) | $10,000.00 ($1,977.65–$38,008.38) | 0.1342 (0.0433–0.5300) |
| `label_strict` excl. both | 5 / 6 | 6 / 9 | **99.12h** | 55.58h (3.10–1,335.37) | $735.23 ($97.21–$30,342.61) | 0.0260 (0.0053–0.7062) |

*Key observation on cluster dominance:* Excluding `bubblemaps-military-cluster` and `zachxbt-axiom-2026-02` increases median funding-to-first-trade time from **1.00h -> 1.45h** (median of group medians) and **0.98h -> 3.62h** (row-weighted), and in `label_strict` from **6.26h -> 99.12h** (group medians; only 5 independent case groups remain).

## Not Done

- **Etherscan V2 API run (`ETHERSCAN_API_KEY`)**: no `ETHERSCAN_API_KEY` or private archive RPC secret is provisioned; `run_moneygraph_v21.py` implements the A74 public Polygon JSON-RPC fallback. Consequently, **unclaimed native-POL-only transfers** (external or internal) between flagged wallets cannot be enumerated by address (native `POL` is verified only for claimed Polygon `tx` hashes in `edges.parquet`).
- **Blocks before `35,000,000` (`2022-10-30T20:33:08Z`)**: not scanned (over 4 months before the earliest labelled trade on `2023-03-06`).
- **Non-Polygon claimed edges (`49` rows in `claimed_links_checked.csv`)**: chains `1` (19), `42161` (11), `8453` (10), `10` (8), `143` (1) are outside Polygon `chainid=137` scope.

## Null Results & Limitations

1. **186 `not_found` claimed edges (`claimed_links_checked.csv`)**:
   - `106` `no_matching_polygon_transfer_found` (Relay order IDs / non-hash labels or unflagged bridge hops).
   - `49` `non_polygon_chain:*` (chains `1`, `10`, `143`, `42161`, `8453`).
   - `30` `tx_not_found_on_polygon_137` (0x64 Relay request IDs tagged Polygon that are not Polygon transactions).
   - `1` `tx_exists_on_polygon_no_a74_token_transfer` (`ED0369`, succeeded Polygon tx carrying no `USDC`/`USDC.e`/`POL` transfer).
   - Per A74, `not_found` links are reported and **never** removed from `edges.parquet`.
2. **14 partial cross-chain relay confirmations**:
   - Tagged `tx_receipt_relay_single_leg_partial_on_polygon` in `claimed_links_checked.csv`; only the Polygon leg (`chainid=137`) is verified on-chain.
3. **5 `covered_no_prior_inbound_usdc` rows (`wallet_funding.csv`)**:
   - `3` in `world-cup-2026-06`, `1` in `eurovision-2027-host-city-0xe9bc`, `1` in `ballon-dor-2026` (June–October 2026) had 0 prior inbound `USDC`/`USDC.e` transfers and carry NULL funding metrics under A74's strict `USDC`/`USDC.e`/`POL` token scope.
4. **Gross inbound USDC denominator & `is_direct_funder` definition**:
   - `total_inbound_usdc_before_first_buy` sums gross non-self Polygon `USDC`/`USDC.e` transfers to the wallet strictly before `first_case_buy_utc` in `[35_000_000, head]`, including prior exchange payouts/redemptions for seasoned wallets (`bet_share_of_deposit` has no upper bound of 1.0 in general; observed max is `1.0000`).
   - `is_direct_funder` in `funding_edges.csv` flags the earliest flagged-set inbound transfer to `wallet_to` (matching `dataset/tools/moneygraph/moneygraph.py`).
5. **Post-cut first fills in 3 descriptive rows**:
   - `first_case_buys.csv` rows 27, 30, and 102 have their earliest case-market fill after the released market cut; this is descriptive only and reinforces that `wallet_funding.csv` must never be used as a model input.
6. **Hostile review**:
   - Reviewed by an independent hostile-reviewer child session; all 3 blocking and 7 major objections were fixed (exact embedded-hash matching on `ED0303`–`ED0308`, ABI-decoded `getOwners()` for `ED0080`–`ED0087`, strict A74 token filter, strict null-RPC handling, `log_index` dedup, A34.1 excess-buy + `leg_id` dedup, cluster ablations & group medians, stronger `verify_outputs.py`, LF line endings, and rebase onto `origin/devin/pmit-v2.1`).

## How to Rerun

```bash
python3 dataset/build/v2_1/d_moneygraph/extract_first_buys.py
python3 dataset/build/v2_1/d_moneygraph/run_moneygraph_v21.py --end-block 98530676
python3 dataset/build/v2_1/d_moneygraph/verify_outputs.py
```
