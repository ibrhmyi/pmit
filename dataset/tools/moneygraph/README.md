# PMITC Money-Graph Verification Tool

`moneygraph.py` independently checks Polygon PoS (`chainid=137`) USDC, USDC.e, and POL/MATIC transfers strictly **between flagged PMITC wallets** (plus direct funders that are themselves in the flagged set), and verifies claimed Polygon links from `dataset/release/data/edges.parquet`.

It **never** expands to unflagged third parties, exchanges, or attribution, and it **never** modifies any file under `dataset/release/`.

---

## Exact input wallet counts (from `dataset/release/data/`)

| Subset | Exact count | How identified |
|---|---:|---|
| Cluster / money-flow wallets (`label_standard = True`) | **87** | `wallets.parquet` where `label_tier == 'L4_cluster_member'` and `label_standard == True` (`trade_confirmed == True`) |
| All `L4_cluster_member` wallets | **107** | 87 `label_standard` + 12 unconfirmed suspected + 8 `context` safe-owner funders (`nobel-peace-2025`) |
| `link_only` wallets (`label_standard = True`, no direct `claim_wallet_links` row) | **90** | 86 `L4_cluster_member` + 4 `L3` wallets without a `claim_wallet_links` row (1 `L4_cluster_member` is in `claim_wallet_links`) |
| Alleged-position wallets | **82** | Distinct wallets with `is_alleged_position == True` in `episodes.parquet` |
| **Combined flagged set (default)** | **132** | `L4_cluster_member` (all 107) $\cup$ `link_only` (90) $\cup$ alleged-position (82) |
| Combined flagged set (`--standard-only`) | **112** | `L4_cluster_member` (`label_standard`, 87) $\cup$ `link_only` (90) $\cup$ alleged-position (82) |

Claimed links in `edges.parquet` touching the 132-wallet set: **284** rows (28 with both endpoints in the 132-wallet set; 206 touching the 112-wallet `--standard-only` set).

---

## 1. Get a free Etherscan API V2 key (owner action)

Polygonscan is served through the unified **Etherscan API V2** (`https://api.etherscan.io/v2/api?chainid=137`). One free Etherscan account key works across Polygon PoS (`chainid=137`).

1. Go to [https://etherscan.io/register](https://etherscan.io/register) and create a free account (or sign in).
2. Open **API-KEYs** in your account dashboard ([https://etherscan.io/myapikey](https://etherscan.io/myapikey)).
3. Click **Add**, name the key (e.g., `pmitc-moneygraph`), and copy the generated key.
4. Set it in your local shell session — **never** commit it to git, store it in a repo file, or paste it into chat:

```bash
export ETHERSCAN_API_KEY="paste-your-key-here"
```

Alternatively, if you have an archive-capable Polygon JSON-RPC endpoint, set:

```bash
export POLYGON_RPC_URL="https://your-polygon-archive-rpc-endpoint"
```

*(Note: `ETHERSCAN_API_KEY` is recommended because Etherscan API V2 returns both ERC-20 USDC/USDC.e transfers and native POL/MATIC + internal transfers across all blocks. A raw JSON-RPC endpoint only scans ERC-20 `Transfer` logs over a block range.)*

---

## 2. How to run

First, verify the wallet counts locally with no API calls:

```bash
python3 dataset/tools/moneygraph/moneygraph.py --dry-run
```

Then run the full verification with your environment variable set:

```bash
python3 dataset/tools/moneygraph/moneygraph.py \
  --out-dir dataset/tools/moneygraph/output \
  --cache-dir dataset/tools/moneygraph/cache
```

Options:
- `--standard-only`: restrict cluster wallets to the 87 `label_standard` wallets + alleged-position wallets (112 total).
- `--rate-limit 2.5`: requests per second (default `2.5` to stay comfortably within the Etherscan free tier).
- Responses are cached on disk under `--cache-dir` (git-ignored or kept local), so interrupted runs resume without repeating API calls.

---

## 3. Outputs

Written under `--out-dir` (default `dataset/tools/moneygraph/output/`):

1. **`edges_checked.csv`**: every observed Polygon transfer (`USDC`, `USDC.e`, or `POL`) strictly between two flagged wallets:
   - `wallet_a, wallet_b, tx_hash, block_time, amount, token, is_direct_funder`
2. **`claimed_links_checked.csv`**: one row per claimed link in `edges.parquet` touching the flagged set, with:
   - `status`: `confirmed`, `not_found`, or `contradicted`
   - `status_detail`: specific reason (e.g., `direct_flagged_transfer_tx_match`, `tx_receipt_both_endpoints_present`, `non_polygon_chain:42161`, `tx_not_found_on_polygon_137`, `tx_reverted_on_polygon`, `tx_exists_on_polygon_but_endpoints_not_present`, `amount_mismatch_direct_tx`).
3. **`summary.json`**: run timestamp, backend, input counts, transfer count, and claimed-link status breakdown.

---

## 4. What the results mean for PMITC labels (governance rule)

- **`confirmed`**: the claimed on-chain Polygon transfer or transaction is independently verified on chainid 137. Strengthens provenance of the cluster/money-flow link.
- **`not_found`**: **reported, NEVER automatically removed.** A link may be `not_found` on Polygon `chainid=137` for valid technical reasons:
  - The claimed link occurred on another chain (e.g., Ethereum `1`, Arbitrum `42161`, Base `8453`, Optimism `10`, BSC `56`, Solana).
  - The claimed link went through an off-chain exchange or cross-chain relay/bridge whose intermediate hop is outside the flagged set.
  - The claimed link is a shared Gnosis Safe owner / contract deployment rather than a direct USDC/POL transfer.
- **`contradicted`**: the claimed Polygon transaction hash exists on-chain on chainid 137, but reverted (`status = 0x0`), does not involve the claimed addresses, or shows an irreconcilable USDC amount mismatch. Record this in `contradictions` and review the source claim.
- **No silent edits:** Any change to a wallet's label (`label_standard`, `label_broad`, `polarity`) or edge status **must** be written as a dated **amendment proposal** in `PROTOCOL.md` (with the owner's explicit decision) and logged in `CHANGELOG.md` — never edited silently in place.
