#!/usr/bin/env python3
"""PMITC Money-Graph Verification Tool (Polygon PoS, chainid 137).

Checks on-chain USDC, USDC.e, and POL/MATIC transfers strictly BETWEEN flagged
PMITC wallets (and direct funders that are themselves in the flagged set), plus
verifies claimed Polygon links in dataset/release/data/edges.parquet.

Hard constraints:
  - Reads ETHERSCAN_API_KEY (Etherscan API V2, chainid=137) or POLYGON_RPC_URL
    from environment variables only. Never asks for, prints, logs, or stores keys.
  - Exits cleanly with a message if neither environment variable is set
    (unless --dry-run is passed to inspect input wallet counts locally).
  - Never expands to unflagged third parties, exchanges, or attribution.
  - Rate-limits to the API's free tier and caches all responses on disk.
  - Never edits dataset/release/ tables; outputs verification tables only.

Usage:
  export ETHERSCAN_API_KEY="your-key-here"
  python3 dataset/tools/moneygraph/moneygraph.py --out-dir dataset/tools/moneygraph/output
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET_DIR = os.path.abspath(os.path.join(HERE, "..", ".."))
DEFAULT_RELEASE_DATA = os.path.join(DATASET_DIR, "release", "data")
DEFAULT_CACHE_DIR = os.path.join(HERE, "cache")
DEFAULT_OUT_DIR = os.path.join(HERE, "output")

ETHERSCAN_V2_URL = "https://api.etherscan.io/v2/api"
POLYGON_CHAIN_ID = "137"

# Polygon PoS USDC contracts (6 decimals)
TOKEN_CONTRACTS = {
    "0x2791bca1f2de4661ed88a30c99a7a9449aa84174": ("USDC.e", 6),
    "0x3c499c542cef5e3811e1192ce70d8cc03d5c3359": ("USDC", 6),
}
ERC20_TRANSFER_TOPIC = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"

POLYGON_CHAIN_TAGS = {"137", "137->137", "polygon", "polygon-solana-polygon", "137->56", "56->137"}


def sanitize_error(msg: str) -> str:
    """Strip any API key or URL credentials before printing/logging."""
    msg = re.sub(r"(apikey=)[^&\s]+", r"\1[REDACTED]", msg, flags=re.IGNORECASE)
    msg = re.sub(r"(https?://[^/\s]+/)[^\s\"']+", r"\1[REDACTED_PATH]", msg)
    return msg


def read_table(release_data_dir: str, stem: str) -> list[dict[str, Any]]:
    """Read <stem>.parquet if pyarrow or duckdb is installed; fall back to <stem>.csv."""
    pq_path = os.path.join(release_data_dir, f"{stem}.parquet")
    csv_path = os.path.join(release_data_dir, f"{stem}.csv")

    if os.path.exists(pq_path):
        try:
            import pyarrow.parquet as pq  # type: ignore

            return pq.read_table(pq_path).to_pylist()
        except ImportError:
            pass
        try:
            import duckdb  # type: ignore

            rel = duckdb.sql(f"SELECT * FROM read_parquet('{pq_path}')")
            cols = rel.columns
            return [dict(zip(cols, row)) for row in rel.fetchall()]
        except ImportError:
            pass

    if os.path.exists(csv_path):
        with open(csv_path, newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))

    raise FileNotFoundError(f"Could not find {pq_path} or {csv_path}")


def is_truthy(val: Any) -> bool:
    if isinstance(val, bool):
        return val
    return str(val or "").strip().lower() in ("true", "1", "yes")


def norm_addr(addr: Any) -> str:
    s = str(addr or "").strip().lower()
    return s if re.fullmatch(r"0x[0-9a-f]{40}", s) else ""


def iso_utc(ts: int | float | None) -> str:
    if ts is None:
        return ""
    return dt.datetime.fromtimestamp(int(ts), tz=dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_flagged_inputs(
    release_data_dir: str,
    include_unconfirmed_cluster: bool = True,
) -> dict[str, Any]:
    """Identify cluster/money-flow wallets and alleged-position wallets from release/data/."""
    wallets = read_table(release_data_dir, "wallets")
    cwl = read_table(release_data_dir, "claim_wallet_links")
    edges = read_table(release_data_dir, "edges")
    episodes = read_table(release_data_dir, "episodes")

    cwl_wallets = {norm_addr(r.get("wallet")) for r in cwl if norm_addr(r.get("wallet"))}
    edge_addrs = set()
    for e in edges:
        for k in ("src", "dst"):
            a = norm_addr(e.get(k))
            if a:
                edge_addrs.add(a)

    # Exact subset counts
    cluster_std: set[str] = set()
    cluster_all: set[str] = set()
    link_only_std: set[str] = set()
    suspected_edge_wallets: set[str] = set()
    wallet_meta: dict[str, dict[str, Any]] = {}

    for w in wallets:
        addr = norm_addr(w.get("wallet"))
        if not addr:
            continue
        wallet_meta[addr] = w
        tier = str(w.get("label_tier") or "")
        pol = str(w.get("polarity") or "")
        wgrade = str(w.get("wallet_grade") or "").strip()
        is_std = is_truthy(w.get("label_standard"))

        if tier == "L4_cluster_member":
            cluster_all.add(addr)
            if is_std:
                cluster_std.add(addr)
        if is_std and (not wgrade or addr not in cwl_wallets):
            link_only_std.add(addr)
        if pol == "suspected" and addr in edge_addrs:
            suspected_edge_wallets.add(addr)

    alleged_wallets = {
        norm_addr(r.get("wallet"))
        for r in episodes
        if is_truthy(r.get("is_alleged_position")) and norm_addr(r.get("wallet"))
    }

    if include_unconfirmed_cluster:
        flagged = cluster_all | link_only_std | alleged_wallets
    else:
        flagged = cluster_std | link_only_std | alleged_wallets

    claimed_edges_touching = [
        e for e in edges if norm_addr(e.get("src")) in flagged or norm_addr(e.get("dst")) in flagged
    ]
    claimed_edges_both = [
        e for e in edges if norm_addr(e.get("src")) in flagged and norm_addr(e.get("dst")) in flagged
    ]

    return {
        "counts": {
            "total_wallets_table": len(wallet_meta),
            "l4_cluster_label_standard": len(cluster_std),
            "l4_cluster_all": len(cluster_all),
            "link_only_label_standard": len(link_only_std),
            "suspected_in_edges": len(suspected_edge_wallets),
            "alleged_position_wallets": len(alleged_wallets),
            "union_standard_and_alleged": len(cluster_std | link_only_std | alleged_wallets),
            "flagged_target_set": len(flagged),
            "claimed_edges_total": len(edges),
            "claimed_edges_touching_flagged": len(claimed_edges_touching),
            "claimed_edges_both_flagged": len(claimed_edges_both),
        },
        "flagged": sorted(flagged),
        "flagged_set": flagged,
        "wallet_meta": wallet_meta,
        "claimed_edges": claimed_edges_touching,
    }


class RateLimiter:
    def __init__(self, calls_per_sec: float) -> None:
        self.min_interval = 1.0 / max(calls_per_sec, 0.1)
        self._last = 0.0

    def wait(self) -> None:
        now = time.monotonic()
        delta = self.min_interval - (now - self._last)
        if delta > 0:
            time.sleep(delta)
        self._last = time.monotonic()


class DiskCache:
    def __init__(self, cache_dir: str) -> None:
        self.cache_dir = cache_dir
        os.makedirs(cache_dir, exist_ok=True)

    def _path(self, namespace: str, key: str) -> str:
        sub = os.path.join(self.cache_dir, namespace)
        os.makedirs(sub, exist_ok=True)
        h = hashlib.sha256(key.encode("utf-8")).hexdigest()[:24]
        safe = re.sub(r"[^a-zA-Z0-9_.-]+", "_", key)[:60]
        return os.path.join(sub, f"{safe}_{h}.json")

    def get(self, namespace: str, key: str) -> Any | None:
        p = self._path(namespace, key)
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                return json.load(f)
        return None

    def set(self, namespace: str, key: str, value: Any) -> None:
        p = self._path(namespace, key)
        tmp = p + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(value, f)
        os.replace(tmp, p)


class EtherscanV2Client:
    """Etherscan API V2 client for Polygon PoS (chainid=137)."""

    def __init__(self, api_key: str, cache: DiskCache, limiter: RateLimiter) -> None:
        self._api_key = api_key
        self.cache = cache
        self.limiter = limiter
        self._block_ts_cache: dict[int, int] = {}

    def _call(self, params: dict[str, str], cache_ns: str, cache_key: str, retries: int = 6) -> Any:
        cached = self.cache.get(cache_ns, cache_key)
        if cached is not None:
            return cached

        full_params = {"chainid": POLYGON_CHAIN_ID, **params, "apikey": self._api_key}
        url = ETHERSCAN_V2_URL + "?" + urllib.parse.urlencode(full_params)

        for attempt in range(retries):
            self.limiter.wait()
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "PMITC-MoneyGraph/1.0"})
                with urllib.request.urlopen(req, timeout=45) as resp:
                    payload = json.loads(resp.read().decode("utf-8"))
            except urllib.error.HTTPError as e:
                if e.code in (429, 500, 502, 503, 504) and attempt < retries - 1:
                    time.sleep(min(60.0, 2.0 ** (attempt + 1)))
                    continue
                raise RuntimeError(f"Etherscan HTTP {e.code} for {cache_key}") from None
            except Exception as e:
                if attempt < retries - 1:
                    time.sleep(min(60.0, 2.0 ** (attempt + 1)))
                    continue
                raise RuntimeError(f"Etherscan request failed for {cache_key}: {sanitize_error(str(e))}") from None

            # JSON-RPC proxy endpoints return {"jsonrpc": "2.0", "result": ...}
            if "jsonrpc" in payload:
                if "error" in payload:
                    err_msg = sanitize_error(str(payload["error"]))
                    if "rate limit" in err_msg.lower() and attempt < retries - 1:
                        time.sleep(min(60.0, 2.0 ** (attempt + 1)))
                        continue
                    raise RuntimeError(f"Etherscan proxy error for {cache_key}: {err_msg}")
                result = payload.get("result")
                self.cache.set(cache_ns, cache_key, result)
                return result

            status = str(payload.get("status", ""))
            message = str(payload.get("message", ""))
            result = payload.get("result")

            # "No transactions found" returns status=0, message="No transactions found", result=[]
            if status == "0" and ("no transactions found" in message.lower() or result == []):
                self.cache.set(cache_ns, cache_key, [])
                return []

            if status == "0" and isinstance(result, str) and "rate limit" in result.lower():
                if attempt < retries - 1:
                    time.sleep(min(60.0, 2.0 ** (attempt + 1)))
                    continue
                raise RuntimeError(f"Etherscan rate limit exceeded for {cache_key}")

            if status == "0" and isinstance(result, str) and "invalid api key" in result.lower():
                raise RuntimeError("Etherscan rejected ETHERSCAN_API_KEY (invalid API key).")

            if status == "1" or isinstance(result, list):
                self.cache.set(cache_ns, cache_key, result)
                return result

            if attempt < retries - 1:
                time.sleep(min(60.0, 2.0 ** (attempt + 1)))
                continue
            raise RuntimeError(f"Unexpected Etherscan response for {cache_key}: status={status} message={message}")

        raise RuntimeError(f"Exhausted retries for {cache_key}")

    def _paginated_account(self, action: str, addr: str, extra: dict[str, str] | None = None) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        page = 1
        offset = 10000
        while True:
            params = {
                "module": "account",
                "action": action,
                "address": addr,
                "startblock": "0",
                "endblock": "99999999",
                "page": str(page),
                "offset": str(offset),
                "sort": "asc",
            }
            if extra:
                params.update(extra)
            tag = "_".join(f"{k}-{v}" for k, v in sorted((extra or {}).items()))
            ckey = f"{action}_{addr}_{tag}_p{page}"
            batch = self._call(params, f"etherscan_{action}", ckey)
            if not batch:
                break
            out.extend(batch)
            if len(batch) < offset or page >= 5:
                break
            page += 1
        return out

    def fetch_wallet_transfers(self, addr: str) -> list[dict[str, Any]]:
        """Return normalized USDC, USDC.e, and POL/MATIC transfers involving addr."""
        transfers: list[dict[str, Any]] = []

        # 1. ERC-20 USDC.e and USDC
        for contract, (sym, dec) in TOKEN_CONTRACTS.items():
            rows = self._paginated_account("tokentx", addr, {"contractaddress": contract})
            for r in rows:
                src = norm_addr(r.get("from"))
                dst = norm_addr(r.get("to"))
                if not src or not dst:
                    continue
                raw_val = int(r.get("value") or 0)
                if raw_val <= 0:
                    continue
                transfers.append(
                    {
                        "wallet_a": src,
                        "wallet_b": dst,
                        "tx_hash": str(r.get("hash") or "").lower(),
                        "block_number": int(r.get("blockNumber") or 0),
                        "block_time": iso_utc(int(r.get("timeStamp") or 0)),
                        "timestamp": int(r.get("timeStamp") or 0),
                        "amount": round(raw_val / (10 ** dec), 6),
                        "token": sym,
                    }
                )

        # 2. Native POL/MATIC external transactions
        for r in self._paginated_account("txlist", addr):
            if str(r.get("isError", "0")) != "0":
                continue
            raw_val = int(r.get("value") or 0)
            if raw_val <= 0:
                continue
            src = norm_addr(r.get("from"))
            dst = norm_addr(r.get("to"))
            if not src or not dst:
                continue
            transfers.append(
                {
                    "wallet_a": src,
                    "wallet_b": dst,
                    "tx_hash": str(r.get("hash") or "").lower(),
                    "block_number": int(r.get("blockNumber") or 0),
                    "block_time": iso_utc(int(r.get("timeStamp") or 0)),
                    "timestamp": int(r.get("timeStamp") or 0),
                    "amount": round(raw_val / 1e18, 8),
                    "token": "POL",
                }
            )

        # 3. Native POL/MATIC internal transactions
        for r in self._paginated_account("txlistinternal", addr):
            if str(r.get("isError", "0")) != "0":
                continue
            raw_val = int(r.get("value") or 0)
            if raw_val <= 0:
                continue
            src = norm_addr(r.get("from"))
            dst = norm_addr(r.get("to"))
            if not src or not dst:
                continue
            transfers.append(
                {
                    "wallet_a": src,
                    "wallet_b": dst,
                    "tx_hash": str(r.get("hash") or "").lower(),
                    "block_number": int(r.get("blockNumber") or 0),
                    "block_time": iso_utc(int(r.get("timeStamp") or 0)),
                    "timestamp": int(r.get("timeStamp") or 0),
                    "amount": round(raw_val / 1e18, 8),
                    "token": "POL",
                }
            )

        return transfers

    def get_tx_and_receipt(self, tx_hash: str) -> tuple[dict[str, Any] | None, dict[str, Any] | None, int | None]:
        tx_hash = tx_hash.lower().strip()
        if not re.fullmatch(r"0x[0-9a-f]{64}", tx_hash):
            return (None, None, None)
        tx = self._call(
            {"module": "proxy", "action": "eth_getTransactionByHash", "txhash": tx_hash},
            "etherscan_tx",
            f"tx_{tx_hash}",
        )
        rcpt = self._call(
            {"module": "proxy", "action": "eth_getTransactionReceipt", "txhash": tx_hash},
            "etherscan_rcpt",
            f"rcpt_{tx_hash}",
        )
        ts = None
        if isinstance(rcpt, dict) and rcpt.get("blockNumber"):
            bn = int(rcpt["blockNumber"], 16)
            if bn in self._block_ts_cache:
                ts = self._block_ts_cache[bn]
            else:
                blk = self._call(
                    {"module": "proxy", "action": "eth_getBlockByNumber", "tag": hex(bn), "boolean": "false"},
                    "etherscan_block",
                    f"blk_{bn}",
                )
                if isinstance(blk, dict) and blk.get("timestamp"):
                    ts = int(blk["timestamp"], 16)
                    self._block_ts_cache[bn] = ts
        return (tx if isinstance(tx, dict) else None, rcpt if isinstance(rcpt, dict) else None, ts)


class PolygonRpcClient:
    """Fallback Polygon JSON-RPC client using POLYGON_RPC_URL."""

    def __init__(self, rpc_url: str, cache: DiskCache, limiter: RateLimiter, chunk_blocks: int = 10000) -> None:
        self._rpc_url = rpc_url
        self.cache = cache
        self.limiter = limiter
        self.chunk_blocks = chunk_blocks
        self._block_ts: dict[int, int] = {}

    def _rpc(self, method: str, params: list[Any], cache_ns: str | None = None, cache_key: str | None = None, retries: int = 6) -> Any:
        if cache_ns and cache_key:
            cached = self.cache.get(cache_ns, cache_key)
            if cached is not None:
                return cached
        body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode("utf-8")
        for attempt in range(retries):
            self.limiter.wait()
            try:
                req = urllib.request.Request(
                    self._rpc_url,
                    data=body,
                    headers={"content-type": "application/json", "User-Agent": "PMITC-MoneyGraph/1.0"},
                )
                with urllib.request.urlopen(req, timeout=60) as resp:
                    payload = json.loads(resp.read().decode("utf-8"))
                if "error" in payload:
                    raise RuntimeError(sanitize_error(str(payload["error"])))
                result = payload.get("result")
                if cache_ns and cache_key:
                    self.cache.set(cache_ns, cache_key, result)
                return result
            except Exception as e:
                if attempt < retries - 1:
                    time.sleep(min(60.0, 2.0 ** (attempt + 1)))
                    continue
                raise RuntimeError(f"Polygon RPC {method} failed: {sanitize_error(str(e))}") from None
        raise RuntimeError(f"Polygon RPC {method} exhausted retries")

    def head_block(self) -> int:
        return int(self._rpc("eth_blockNumber", []), 16)

    def block_timestamp(self, bn: int) -> int:
        if bn not in self._block_ts:
            blk = self._rpc("eth_getBlockByNumber", [hex(bn), False], "rpc_block", f"blk_{bn}")
            self._block_ts[bn] = int(blk["timestamp"], 16) if isinstance(blk, dict) and blk.get("timestamp") else 0
        return self._block_ts[bn]

    def fetch_wallet_transfers(self, addr: str, start_block: int, end_block: int) -> list[dict[str, Any]]:
        """Fetch ERC-20 USDC/USDC.e Transfer logs for addr in [start_block, end_block].

        Note: Standard JSON-RPC does not index historical native POL transfers by address;
        use ETHERSCAN_API_KEY for complete native POL + internal transfer coverage.
        """
        pad = "0x" + "0" * 24 + addr[2:].lower()
        out: list[dict[str, Any]] = []
        contracts = list(TOKEN_CONTRACTS.keys())
        b = start_block
        while b <= end_block:
            hi = min(b + self.chunk_blocks - 1, end_block)
            for direction, topics in (
                ("out", [ERC20_TRANSFER_TOPIC, pad, None]),
                ("in", [ERC20_TRANSFER_TOPIC, None, pad]),
            ):
                logs = self._rpc(
                    "eth_getLogs",
                    [{"fromBlock": hex(b), "toBlock": hex(hi), "address": contracts, "topics": topics}],
                    "rpc_logs",
                    f"{addr}_{direction}_{b}_{hi}",
                )
                for lg in logs or []:
                    caddr = norm_addr(lg.get("address"))
                    if caddr not in TOKEN_CONTRACTS:
                        continue
                    sym, dec = TOKEN_CONTRACTS[caddr]
                    t = lg.get("topics") or []
                    if len(t) < 3:
                        continue
                    src = norm_addr("0x" + t[1][-40:])
                    dst = norm_addr("0x" + t[2][-40:])
                    val = int(lg.get("data") or "0x0", 16)
                    if not src or not dst or val <= 0:
                        continue
                    bn = int(lg["blockNumber"], 16)
                    ts = self.block_timestamp(bn)
                    out.append(
                        {
                            "wallet_a": src,
                            "wallet_b": dst,
                            "tx_hash": str(lg.get("transactionHash") or "").lower(),
                            "block_number": bn,
                            "block_time": iso_utc(ts),
                            "timestamp": ts,
                            "amount": round(val / (10 ** dec), 6),
                            "token": sym,
                        }
                    )
            b = hi + 1
        return out

    def get_tx_and_receipt(self, tx_hash: str) -> tuple[dict[str, Any] | None, dict[str, Any] | None, int | None]:
        tx_hash = tx_hash.lower().strip()
        if not re.fullmatch(r"0x[0-9a-f]{64}", tx_hash):
            return (None, None, None)
        tx = self._rpc("eth_getTransactionByHash", [tx_hash], "rpc_tx", f"tx_{tx_hash}")
        rcpt = self._rpc("eth_getTransactionReceipt", [tx_hash], "rpc_rcpt", f"rcpt_{tx_hash}")
        ts = None
        if isinstance(rcpt, dict) and rcpt.get("blockNumber"):
            ts = self.block_timestamp(int(rcpt["blockNumber"], 16))
        return (tx if isinstance(tx, dict) else None, rcpt if isinstance(rcpt, dict) else None, ts)


def parse_receipt_transfers(
    tx: dict[str, Any] | None,
    rcpt: dict[str, Any] | None,
) -> list[dict[str, Any]]:
    """Extract USDC, USDC.e, and native POL transfers from a tx + receipt."""
    found: list[dict[str, Any]] = []
    if isinstance(tx, dict):
        src = norm_addr(tx.get("from"))
        dst = norm_addr(tx.get("to"))
        val = int(tx.get("value") or "0x0", 16) if isinstance(tx.get("value"), str) else int(tx.get("value") or 0)
        if src and dst and val > 0:
            found.append({"src": src, "dst": dst, "amount": round(val / 1e18, 8), "token": "POL"})
    if isinstance(rcpt, dict):
        for lg in rcpt.get("logs") or []:
            caddr = norm_addr(lg.get("address"))
            topics = lg.get("topics") or []
            if len(topics) >= 3 and str(topics[0]).lower() == ERC20_TRANSFER_TOPIC:
                src = norm_addr("0x" + str(topics[1])[-40:])
                dst = norm_addr("0x" + str(topics[2])[-40:])
                raw = int(lg.get("data") or "0x0", 16)
                if caddr in TOKEN_CONTRACTS:
                    sym, dec = TOKEN_CONTRACTS[caddr]
                    found.append({"src": src, "dst": dst, "amount": round(raw / (10 ** dec), 6), "token": sym})
                else:
                    found.append({"src": src, "dst": dst, "amount": raw, "token": f"ERC20:{caddr}"})
    return found


def verify_claimed_edge(
    edge: dict[str, Any],
    flagged_transfers_by_pair: dict[tuple[str, str], list[dict[str, Any]]],
    client: EtherscanV2Client | PolygonRpcClient,
) -> dict[str, Any]:
    """Classify a claimed link from edges.parquet as confirmed / not_found / contradicted."""
    src = norm_addr(edge.get("src"))
    dst = norm_addr(edge.get("dst"))
    chain = str(edge.get("chain") or "").strip().lower()
    tx_hash = str(edge.get("tx") or "").strip().lower()
    claimed_amt_raw = str(edge.get("amount_usd") or "").strip()
    claimed_amt = float(claimed_amt_raw) if claimed_amt_raw else None

    base = {
        "edge_id": edge.get("edge_id", ""),
        "case_id": edge.get("case_id", ""),
        "src": src,
        "dst": dst,
        "kind": edge.get("kind", ""),
        "chain": edge.get("chain", ""),
        "claimed_tx": tx_hash,
        "claimed_amount_usd": claimed_amt_raw,
        "status": "not_found",
        "status_detail": "",
        "matched_tx_hash": "",
        "observed_amount": "",
        "observed_token": "",
        "block_time": "",
    }

    # Non-Polygon chains cannot be verified on chainid 137
    if chain and chain not in POLYGON_CHAIN_TAGS:
        base["status"] = "not_found"
        base["status_detail"] = f"non_polygon_chain:{chain} (chainid 137 scope only)"
        return base

    # 1. Check direct flagged-to-flagged transfers first
    direct = flagged_transfers_by_pair.get((src, dst), []) + flagged_transfers_by_pair.get((dst, src), [])
    if tx_hash:
        exact_tx = [t for t in direct if t["tx_hash"] == tx_hash]
        if exact_tx:
            t = exact_tx[0]
            if claimed_amt and t["token"] in ("USDC", "USDC.e"):
                rel = abs(t["amount"] - claimed_amt) / max(claimed_amt, 1e-9)
                if rel > 0.25:
                    base.update(
                        status="contradicted",
                        status_detail=f"amount_mismatch_direct_tx (rel_diff={rel:.2%})",
                        matched_tx_hash=t["tx_hash"],
                        observed_amount=str(t["amount"]),
                        observed_token=t["token"],
                        block_time=t["block_time"],
                    )
                    return base
            base.update(
                status="confirmed",
                status_detail="direct_flagged_transfer_tx_match",
                matched_tx_hash=t["tx_hash"],
                observed_amount=str(t["amount"]),
                observed_token=t["token"],
                block_time=t["block_time"],
            )
            return base

    # 2. Verify claimed Polygon tx hash directly (does not expand to unflagged histories)
    if tx_hash and re.fullmatch(r"0x[0-9a-f]{64}", tx_hash):
        tx, rcpt, ts = client.get_tx_and_receipt(tx_hash)
        if tx is None and rcpt is None:
            if direct:
                t = direct[0]
                base.update(
                    status="confirmed",
                    status_detail="direct_flagged_transfer_pair_match_different_tx",
                    matched_tx_hash=t["tx_hash"],
                    observed_amount=str(t["amount"]),
                    observed_token=t["token"],
                    block_time=t["block_time"],
                )
                return base
            base["status"] = "not_found"
            base["status_detail"] = "tx_not_found_on_polygon_137"
            return base

        # Transaction exists on Polygon
        if isinstance(rcpt, dict) and str(rcpt.get("status", "0x1")).lower() == "0x0":
            base.update(
                status="contradicted",
                status_detail="tx_reverted_on_polygon",
                matched_tx_hash=tx_hash,
                block_time=iso_utc(ts),
            )
            return base

        parsed = parse_receipt_transfers(tx, rcpt)
        tx_from = norm_addr(tx.get("from")) if isinstance(tx, dict) else ""
        tx_to = norm_addr(tx.get("to")) if isinstance(tx, dict) else ""
        involved_addrs = {tx_from, tx_to}
        for p in parsed:
            involved_addrs.add(p["src"])
            involved_addrs.add(p["dst"])
        involved_addrs.discard("")

        # Check whether claimed endpoints appear in tx/logs
        pair_match = [p for p in parsed if {p["src"], p["dst"]} == {src, dst}]
        if pair_match:
            p = pair_match[0]
            if claimed_amt and p["token"] in ("USDC", "USDC.e"):
                rel = abs(float(p["amount"]) - claimed_amt) / max(claimed_amt, 1e-9)
                if rel > 0.25:
                    base.update(
                        status="contradicted",
                        status_detail=f"tx_found_but_amount_mismatch (rel_diff={rel:.2%})",
                        matched_tx_hash=tx_hash,
                        observed_amount=str(p["amount"]),
                        observed_token=p["token"],
                        block_time=iso_utc(ts),
                    )
                    return base
            base.update(
                status="confirmed",
                status_detail="tx_receipt_endpoints_and_transfer_matched",
                matched_tx_hash=tx_hash,
                observed_amount=str(p["amount"]),
                observed_token=p["token"],
                block_time=iso_utc(ts),
            )
            return base

        # Both endpoints present in tx logs (e.g. safe_owner / router / relay contract call)
        if src in involved_addrs and dst in involved_addrs:
            usdc_legs = [p for p in parsed if p["token"] in ("USDC", "USDC.e", "POL")]
            obs_amt = str(usdc_legs[0]["amount"]) if usdc_legs else ""
            obs_tok = usdc_legs[0]["token"] if usdc_legs else ""
            base.update(
                status="confirmed",
                status_detail="tx_receipt_both_endpoints_present",
                matched_tx_hash=tx_hash,
                observed_amount=obs_amt,
                observed_token=obs_tok,
                block_time=iso_utc(ts),
            )
            return base

        # Cross-chain relay handoff where Polygon tx only touches one leg (e.g. polygon-solana-polygon)
        if (src in involved_addrs or dst in involved_addrs) and ("relay" in str(edge.get("kind", "")).lower() or "solana" in chain or "->" in chain):
            usdc_legs = [p for p in parsed if p["token"] in ("USDC", "USDC.e", "POL")]
            obs_amt = str(usdc_legs[0]["amount"]) if usdc_legs else ""
            obs_tok = usdc_legs[0]["token"] if usdc_legs else ""
            base.update(
                status="confirmed",
                status_detail="tx_receipt_relay_leg_endpoint_verified_on_polygon",
                matched_tx_hash=tx_hash,
                observed_amount=obs_amt,
                observed_token=obs_tok,
                block_time=iso_utc(ts),
            )
            return base

        # Tx exists on Polygon, succeeded, but neither endpoint matches (or wrong counterparty)
        base.update(
            status="contradicted",
            status_detail="tx_exists_on_polygon_but_endpoints_not_present",
            matched_tx_hash=tx_hash,
            block_time=iso_utc(ts),
        )
        return base

    # 3. No tx hash provided, check pair-level flagged transfer
    if direct:
        t = direct[0]
        base.update(
            status="confirmed",
            status_detail="direct_flagged_transfer_matched_no_tx_in_edge",
            matched_tx_hash=t["tx_hash"],
            observed_amount=str(t["amount"]),
            observed_token=t["token"],
            block_time=t["block_time"],
        )
        return base

    base["status"] = "not_found"
    base["status_detail"] = "no_matching_polygon_transfer_found"
    return base


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Verify Polygon USDC/USDC.e/POL transfers between flagged PMITC wallets."
    )
    ap.add_argument("--release-data", default=DEFAULT_RELEASE_DATA, help="Path to dataset/release/data")
    ap.add_argument("--cache-dir", default=DEFAULT_CACHE_DIR, help="Disk cache directory")
    ap.add_argument("--out-dir", default=DEFAULT_OUT_DIR, help="Output directory for CSV/JSON results")
    ap.add_argument(
        "--standard-only",
        action="store_true",
        help="Restrict cluster wallets to label_standard=True (87 cluster + alleged = 112) instead of all L4_cluster_member (132)",
    )
    ap.add_argument(
        "--rate-limit",
        type=float,
        default=2.5,
        help="Max API/RPC requests per second (default: 2.5 for Etherscan free tier)",
    )
    ap.add_argument(
        "--rpc-start-block",
        type=int,
        default=50000000,
        help="Start block when using POLYGON_RPC_URL fallback (default: 50000000, ~Nov 2023)",
    )
    ap.add_argument(
        "--rpc-end-block",
        type=int,
        default=0,
        help="End block when using POLYGON_RPC_URL fallback (0 = latest head block)",
    )
    ap.add_argument(
        "--dry-run",
        action="store_true",
        help="Inspect input wallet and claimed-edge counts without making any API/RPC calls",
    )
    args = ap.parse_args()

    inputs = load_flagged_inputs(
        args.release_data,
        include_unconfirmed_cluster=not args.standard_only,
    )
    counts = inputs["counts"]
    print("PMITC Money-Graph Input Summary:")
    print(f"  Total wallets in wallets.parquet           : {counts['total_wallets_table']}")
    print(f"  L4_cluster_member (label_standard=True)    : {counts['l4_cluster_label_standard']}")
    print(f"  L4_cluster_member (all, incl. context/unc.): {counts['l4_cluster_all']}")
    print(f"  link_only (label_standard, no direct claim): {counts['link_only_label_standard']}")
    print(f"  Alleged-position wallets (episodes)        : {counts['alleged_position_wallets']}")
    print(f"  Union (standard cluster + alleged)         : {counts['union_standard_and_alleged']}")
    print(f"  Selected flagged target set                : {counts['flagged_target_set']}")
    print(f"  Claimed edges touching flagged set         : {counts['claimed_edges_touching_flagged']} ({counts['claimed_edges_both_flagged']} with both endpoints flagged)")

    if args.dry_run:
        print("\n[dry-run] Exiting before API/RPC check. No network requests made.")
        return 0

    etherscan_key = os.environ.get("ETHERSCAN_API_KEY", "").strip()
    polygon_rpc = os.environ.get("POLYGON_RPC_URL", "").strip()

    if not etherscan_key and not polygon_rpc:
        print(
            "\nERROR: Neither ETHERSCAN_API_KEY nor POLYGON_RPC_URL is set in the environment.\n"
            "Set one of them in your shell before running (never paste keys into files or chat):\n"
            "  export ETHERSCAN_API_KEY='<your-free-etherscan-v2-key>'\n"
            "  # or:\n"
            "  export POLYGON_RPC_URL='<your-polygon-archive-rpc-url>'\n"
            "See dataset/tools/moneygraph/README.md for setup instructions.",
            file=sys.stderr,
        )
        return 2

    cache = DiskCache(args.cache_dir)
    limiter = RateLimiter(args.rate_limit)
    backend = "etherscan_v2" if etherscan_key else "polygon_rpc"
    print(f"\nBackend: {backend} (rate limit: {args.rate_limit} req/s, cache: {args.cache_dir})")

    if etherscan_key:
        client: EtherscanV2Client | PolygonRpcClient = EtherscanV2Client(etherscan_key, cache, limiter)
        rpc_end = 0
    else:
        client = PolygonRpcClient(polygon_rpc, cache, limiter)
        rpc_end = args.rpc_end_block or client.head_block()
        print(
            f"NOTE: POLYGON_RPC_URL scans ERC-20 USDC/USDC.e logs in blocks [{args.rpc_start_block}, {rpc_end}]. "
            "For native POL/MATIC history across all blocks, use ETHERSCAN_API_KEY."
        )

    flagged = inputs["flagged"]
    flagged_set = inputs["flagged_set"]

    # 1. Fetch transfers for each flagged wallet and keep ONLY flagged <-> flagged transfers
    seen_tx_keys: set[tuple[str, str, str, str, float]] = set()
    flagged_transfers: list[dict[str, Any]] = []
    earliest_inbound_ts: dict[str, int] = {}

    for idx, addr in enumerate(flagged, start=1):
        if isinstance(client, EtherscanV2Client):
            rows = client.fetch_wallet_transfers(addr)
        else:
            rows = client.fetch_wallet_transfers(addr, args.rpc_start_block, rpc_end)

        n_kept = 0
        for t in rows:
            a, b = t["wallet_a"], t["wallet_b"]
            # Hard rule: strictly between flagged wallets only (never expand to third parties)
            if a not in flagged_set or b not in flagged_set or a == b:
                continue
            dedup_key = (a, b, t["tx_hash"], t["token"], float(t["amount"]))
            if dedup_key in seen_tx_keys:
                continue
            seen_tx_keys.add(dedup_key)
            flagged_transfers.append(t)
            n_kept += 1
            if b not in earliest_inbound_ts or t["timestamp"] < earliest_inbound_ts[b]:
                earliest_inbound_ts[b] = t["timestamp"]

        if idx % 10 == 0 or idx == len(flagged):
            print(f"  [{idx}/{len(flagged)}] scanned {addr} -> {n_kept} new flagged-to-flagged transfers", flush=True)

    flagged_transfers.sort(key=lambda r: (r["timestamp"], r["tx_hash"], r["wallet_a"], r["wallet_b"]))

    # Index flagged transfers by (src, dst) for claimed-link verification
    by_pair: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for t in flagged_transfers:
        # Tag direct funders (earliest flagged-set inbound transfer to wallet_b)
        t["is_direct_funder"] = str(t["timestamp"] == earliest_inbound_ts.get(t["wallet_b"]))
        by_pair.setdefault((t["wallet_a"], t["wallet_b"]), []).append(t)

    # 2. Verify every claimed link touching the flagged set
    claimed_results: list[dict[str, Any]] = []
    status_counts = {"confirmed": 0, "not_found": 0, "contradicted": 0}
    for idx, edge in enumerate(inputs["claimed_edges"], start=1):
        res = verify_claimed_edge(edge, by_pair, client)
        claimed_results.append(res)
        status_counts[res["status"]] = status_counts.get(res["status"], 0) + 1
        if idx % 25 == 0 or idx == len(inputs["claimed_edges"]):
            print(f"  [edges {idx}/{len(inputs['claimed_edges'])}] {status_counts}", flush=True)

    # 3. Write outputs
    os.makedirs(args.out_dir, exist_ok=True)
    edges_checked_path = os.path.join(args.out_dir, "edges_checked.csv")
    claimed_checked_path = os.path.join(args.out_dir, "claimed_links_checked.csv")
    summary_path = os.path.join(args.out_dir, "summary.json")

    with open(edges_checked_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(
            f,
            fieldnames=["wallet_a", "wallet_b", "tx_hash", "block_time", "amount", "token", "is_direct_funder"],
        )
        w.writeheader()
        for t in flagged_transfers:
            w.writerow(
                {
                    "wallet_a": t["wallet_a"],
                    "wallet_b": t["wallet_b"],
                    "tx_hash": t["tx_hash"],
                    "block_time": t["block_time"],
                    "amount": t["amount"],
                    "token": t["token"],
                    "is_direct_funder": t["is_direct_funder"],
                }
            )

    with open(claimed_checked_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(
            f,
            fieldnames=[
                "edge_id", "case_id", "src", "dst", "kind", "chain",
                "claimed_tx", "claimed_amount_usd", "status", "status_detail",
                "matched_tx_hash", "observed_amount", "observed_token", "block_time",
            ],
        )
        w.writeheader()
        w.writerows(claimed_results)

    summary = {
        "run_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "backend": backend,
        "chain_id": POLYGON_CHAIN_ID,
        "input_counts": counts,
        "flagged_to_flagged_transfers_found": len(flagged_transfers),
        "claimed_links_status": status_counts,
        "outputs": {
            "edges_checked": edges_checked_path,
            "claimed_links_checked": claimed_checked_path,
        },
    }
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print("\nDone.")
    print(f"  Flagged-to-flagged transfers : {len(flagged_transfers)} -> {edges_checked_path}")
    print(f"  Claimed links status         : {status_counts} -> {claimed_checked_path}")
    print(f"  Summary JSON                 : {summary_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
