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
   - Checked all **284** rows in `dataset/release/data/edges.parquet` touching the 170-wallet flagged set (`28` with both endpoints flagged), including Round 2 multi-chain public RPC verification across Ethereum (`1`), Optimism (`10`), BSC (`56`), Polygon (`137`), Monad (`143`), Base (`8453`), and Arbitrum (`42161`):
     - **`confirmed`: 283 / 284 (99.6%)** — **268 full both-endpoint on-chain confirmations** + **15 partial single-leg on-chain confirmations**:
       - `172` `relay_intent_both_legs_verified_onchain` (origin + destination receipts both `status=0x1` with `src`/`dst` verified on-chain across chains `1`, `10`, `56`, `137`, `143`, `8453`, `42161`)
       - `68` `tx_receipt_both_endpoints_present` (Polygon)
       - `12` `relay_intent_same_chain_atomic_verified_onchain` (both `src` and `dst` verified in the same atomic `137->137` Polygon tx)
       - `8` `safe_getOwners_verified_on_polygon` (ABI-decoded Gnosis Safe `getOwners()` on Polygon for `ED0080`–`ED0087`)
       - `5` `direct_flagged_transfer_tx_match` (`ED0303`, `ED0304`, `ED0306`, `ED0307`, `ED0308`)
       - `3` `tx_receipt_endpoints_and_transfer_matched` (Polygon)
       - `14` `tx_receipt_relay_single_leg_partial_on_polygon` (partial Polygon origin leg for `polygon-solana-polygon` `relay_handoff` rows `ED0088`–`ED0101`; no Solana tx hash or Relay `requestId` is stored in `edges.parquet`)
       - `1` `relay_intent_single_leg_partial_onchain` (partial origin-leg confirmation on `137->137` `relay_order`)
     - **`not_found`: 1 / 284 (0.4%)** (`ED0369`: succeeded Polygon tx carrying no A74-scoped `USDC`/`USDC.e`/`POL` transfer).
     - **`contradicted`: 0** (`contradictions_v21.csv` has 0 rows).
5. **Per-wallet pre-trade funding metrics (`wallet_funding.csv`, `coverage.json`)**:
   - Verified pre-trade inbound `USDC`/`USDC.e` funding for **148 / 153** labelled `(wallet, case_id)` rows (**96.7%**; **23 / 26** independent case groups).

## Round 2 Audit Findings (All 4 Items)

1. **49 non-Polygon claimed links (`1`, `10`, `143`, `8453`, `42161`) & 14 relay off-Polygon legs**:
   - All **49 / 49** non-Polygon `relay_deposit` rows stored Relay Protocol `requestId` hashes (`originChainId` in `{1, 10, 143, 8453, 42161}` -> `destinationChainId = 137`). Resolving each `requestId` via `api.relay.link/intents/status/v3` and verifying BOTH `inTxHashes` (origin chain public RPC) and `txHashes` (Polygon RPC) confirmed **49 / 49** on both legs (`relay_intent_both_legs_verified_onchain`).
   - For the **14** `polygon-solana-polygon` `relay_handoff` rows (`ED0088`–`ED0101`), `edges.parquet` stores only the Polygon origin tx hash (sending `USDC.e` to Relay Solver contracts `0xf70da978...` on 13 rows and `0x4cd00e38...` on `ED0101`), with no Relay `requestId` or Solana tx hash; they remain conservatively tagged `tx_receipt_relay_single_leg_partial_on_polygon`.
2. **30 `tx_not_found_on_polygon_137` rows (`ED0001`–`ED0079` subset)**:
   - All **30 / 30** were valid 66-character `0x64` hashes that were Relay Protocol `requestId`s (not Polygon tx hashes), all with `originChainId = 137`, `destinationChainId = 137`. Resolving via Relay's API and independently verifying both `inTxHashes` and `txHashes` on Polygon confirmed **30 / 30** (`relay_intent_both_legs_verified_onchain`).
3. **106 `no_matching_polygon_transfer_found` rows (`relay_order`)**:
   - All **106 / 106** (`89` `137->137`, `15` `137->56`, `2` `56->137`) had `tx = 'relay 0x<64-hex-requestId>; in 0x...'` (truncated in `edges.parquet` at 80 chars, cutting off the `in` tx hash while leaving the full 64-hex `requestId` intact). Resolving via Relay's API and independently verifying explicit `status == 0x1`, route match, and directional endpoints on Polygon (`137`) and BSC (`56`) public RPCs confirmed **106 / 106** (`93` both-leg, `12` atomic same-chain Polygon, `1` single-leg partial: `ED0402`, whose Polygon destination credit is USDT outside A74's allowlist). Note: on BSC destination legs where the output token is non-USDC (e.g., `ED0329`/`ED0330` BTCB), `observed_amount`/`observed_token` reports the verified Polygon `USDC.e` origin leg.
4. **5 June–October 2026 rows with no prior `USDC`/`USDC.e` inbound (`wallet_funding.csv`)**:
   - All **5 / 5** (`0xa8e64a...` in `ballon-dor-2026`, `0xe9bcfe...` in `eurovision-2027-host-city-0xe9bc`, and `0x3f87d5...`, `0x5e4c3b...`, `0x96cfcb...` in `world-cup-2026-06`) reflect **Polymarket's 2026 collateral and deposit-path migration to `pUSD` (`0xc011a7e12a19f7b1f670d46f03b03f3342e82dfb`)**: incoming `USDC.e` from the Relay Solver (`0xf70da978...`) routes through Polymarket's deposit wrapper (`0xb92fe925...` -> `0xc8a6871d...`) into the `pUSD` contract, which mints `pUSD` directly from `0x0000...0000` to the user wallet (verified e.g. in `0x3cd7757a...`, 2,200 `pUSD` minted 28 blocks before first buy). Because no inbound `USDC`/`USDC.e` `Transfer` log targeted these wallets in the scanned window `[35_000_000, head]` and A74 restricts scanning to `USDC`, `USDC.e`, and `POL`, these 5 rows conservatively remain `covered_no_prior_inbound_usdc` with NULL metrics.

## Cluster Ablations (With and Without Major Clusters)

Sample size is **independent case groups (`benchmark_group_id`)**, reported alongside row counts. Source: `run_moneygraph_v21.py` -> `coverage.json`.

### 1. `funding_edges.csv` and `claimed_links_checked.csv`

| Subset | `funding_edges` transfers (case groups) | `claimed_links_checked` rows (case groups) | `claimed_links` confirmed / not_found |
|---|---:|---:|---:|
| **All** | 19 (2) | 284 (4) | 283 / 1 |
| Excl. `bubblemaps-military-cluster` | 14 (1) | 47 (3) | 47 / 0 |
| Excl. `zachxbt-axiom-2026-02` | 19 (2) | 284 (4) | 283 / 1 |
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
- **Off-Polygon legs of 14 `polygon-solana-polygon` `relay_handoff` rows (`ED0088`–`ED0101`)**: `edges.parquet` stores only the Polygon origin tx hash (no Solana tx hash or Relay `requestId`), so only the Polygon origin leg is verified on-chain.

## Null Results & Limitations

1. **1 `not_found` claimed edge (`claimed_links_checked.csv`)**:
   - `ED0369` (`tx_exists_on_polygon_no_a74_token_transfer`): succeeded Polygon tx (`status=0x1`) carrying no `USDC`, `USDC.e`, or `POL` transfer (outside A74's token allowlist). Per A74, `not_found` links are reported and **never** removed from `edges.parquet`.
2. **15 partial single-leg relay confirmations**:
   - `14` `tx_receipt_relay_single_leg_partial_on_polygon` (`ED0088`–`ED0101`, Polygon origin leg verified; Solana/destination leg has no tx hash or Relay `requestId` in `edges.parquet`) + `1` `relay_intent_single_leg_partial_onchain` (`ED0402`, `137->137` atomic tx where the Polygon destination credit is USDT outside A74's allowlist, so only the Polygon `USDC.e` origin leg is verified).
3. **5 `covered_no_prior_inbound_usdc` rows (`wallet_funding.csv`)**:
   - `3` in `world-cup-2026-06`, `1` in `eurovision-2027-host-city-0xe9bc`, `1` in `ballon-dor-2026` (June–October 2026) were funded via Polymarket's 2026 `pUSD` deposit wrapper (`0xc011a7e12a19f7b1f670d46f03b03f3342e82dfb`), which mints `pUSD` from `0x0000...0000` to the user wallet without an inbound `USDC`/`USDC.e` `Transfer` to the wallet in the scanned window `[35_000_000, head]`; they remain NULL under A74's strict `USDC`/`USDC.e`/`POL` token scope.
4. **Gross inbound USDC denominator & `is_direct_funder` definition**:
   - `total_inbound_usdc_before_first_buy` sums gross non-self Polygon `USDC`/`USDC.e` transfers to the wallet strictly before `first_case_buy_utc` in `[35_000_000, head]`, including prior exchange payouts/redemptions for seasoned wallets (`bet_share_of_deposit` has no upper bound of 1.0 in general; observed max is `1.0000`).
   - `is_direct_funder` in `funding_edges.csv` flags the earliest flagged-set inbound transfer to `wallet_to` (matching `dataset/tools/moneygraph/moneygraph.py`).
5. **Post-cut first fills in 3 descriptive rows**:
   - `first_case_buys.csv` rows 27, 30, and 102 have their earliest case-market fill after the released market cut; this is descriptive only and reinforces that `wallet_funding.csv` must never be used as a model input.
6. **Hostile reviews**:
   - Round 1 (PR #9): reviewed by an independent hostile-reviewer child session; all 3 blocking and 7 major objections were fixed.
   - Round 2 (PR #15): reviewed by an independent hostile-reviewer child session + Devin Review; all 2 blocking and 3 major objections fixed (rebased onto latest `origin/devin/pmit-v2.1` preserving A80, explicit `intent.status == 'success'` and `rcpt.status == '0x1'`, claimed-chain route check, directional `src`->`dst` role check, safe ERC-721 `0x` data skip + Polygon allowlist before decoding, A74-only `observed_token` + aligned `block_time`, and exact `ED0402`/`ED0101`/`pUSD` counts & qualifiers).

## How to Rerun

```bash
python3 dataset/build/v2_1/d_moneygraph/extract_first_buys.py
python3 dataset/build/v2_1/d_moneygraph/run_moneygraph_v21.py --end-block 98530676
python3 dataset/build/v2_1/d_moneygraph/verify_outputs.py
```
