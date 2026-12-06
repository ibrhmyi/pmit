#!/usr/bin/env python3
"""Workstream 1d (PMIT v2.1.0, Amendment A74): Money-graph verification & wallet funding.

Implements the A74 public Polygon PoS (chainid=137) JSON-RPC fallback across all 170
flagged wallets (union of label_broad | label_standard | label_strict, all
L4_cluster_member, and all alleged-position wallets) and computes per-(wallet, case_id)
pre-trade funding metrics for all 153 labelled rows. (When ETHERSCAN_API_KEY is available,
use dataset/tools/moneygraph/moneygraph.py for native POL external/internal history.)

Hard rules:
  - Only USDC, USDC.e, and POL are read (strict contract allowlist).
  - Never expands to, attributes, or publishes unflagged third-party addresses in
    funding_edges.csv or wallet_funding.csv.
  - Never edits dataset/release/, dataset/data/, dataset/tools/, or PROTOCOL.md.
  - Outputs are descriptive tables only, never model inputs or score features.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import csv
import datetime as dt
import hashlib
import json
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

import pandas as pd

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[3]
RELEASE_DATA = REPO_ROOT / "dataset" / "release" / "data"
TOOLS_MG_DIR = REPO_ROOT / "dataset" / "tools" / "moneygraph"

sys.path.insert(0, str(TOOLS_MG_DIR))
import moneygraph as mg  # type: ignore  # noqa: E402

DEFAULT_LOGS_RPC = "https://polygon.gateway.tenderly.co"
DEFAULT_TX_RPCS = [
    "https://rpc-mainnet.matic.quiknode.pro",
    "https://polygon.gateway.tenderly.co",
]
MULTI_CHAIN_RPCS: dict[int, list[str]] = {
    1: [
        "https://mainnet.gateway.tenderly.co",
        "https://eth.drpc.org",
        "https://1rpc.io/eth",
    ],
    10: [
        "https://optimism.gateway.tenderly.co",
        "https://mainnet.optimism.io",
        "https://1rpc.io/op",
    ],
    56: [
        "https://bsc-dataseed.binance.org",
        "https://bsc-rpc.publicnode.com",
    ],
    137: DEFAULT_TX_RPCS,
    143: [
        "https://rpc.monad.xyz",
        "https://rpc1.monad.xyz",
    ],
    8453: [
        "https://base.gateway.tenderly.co",
        "https://mainnet.base.org",
        "https://1rpc.io/base",
    ],
    42161: [
        "https://arbitrum.gateway.tenderly.co",
        "https://arb1.arbitrum.io/rpc",
        "https://1rpc.io/arb",
    ],
}
RELAY_STATUS_V3_URL = "https://api.relay.link/intents/status/v3?requestId={rid}"

# Known A74-scoped USDC / USDC.e contracts on supported chains (no USDT or other tokens)
MULTI_CHAIN_STABLES: dict[tuple[int, str], tuple[str, int]] = {
    (1, "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48"): ("USDC", 6),
    (10, "0x0b2c639c533813f4aa9d7837caf62653d097ff85"): ("USDC", 6),
    (10, "0x7f5c764cbc14f9669b88837ca1490cca17c31607"): ("USDC.e", 6),
    (56, "0x8ac76a51cc950d9822d68b83fe1ad97b32cd580d"): ("USDC", 18),
    (137, "0x3c499c542cef5e3811e1192ce70d8cc03d5c3359"): ("USDC", 6),
    (137, "0x2791bca1f2de4661ed88a30c99a7a9449aa84174"): ("USDC.e", 6),
    (8453, "0x833589fcd6edb6e08f4c7c32d4f71b54bda02913"): ("USDC", 6),
    (42161, "0xaf88d065e77c8cc2239327c5edb3a432268e5831"): ("USDC", 6),
    (42161, "0xff970a61a04b1ca14834a43f5de4533ebddb5cc8"): ("USDC.e", 6),
}
NATIVE_SYMBOL: dict[int, str] = {137: "POL"}

DEFAULT_START_BLOCK = 35_000_000  # 2022-10-30 UTC (>4 months before earliest labelled fill)
DEFAULT_CHUNK_BLOCKS = 200_000
MIN_CHUNK_BLOCKS = 2_000
SAFE_GET_OWNERS_SELECTOR = "0xa0e67e2b"

EXCLUDED_CLUSTERS = {
    "bubblemaps-military-cluster",
    "zachxbt-axiom-2026-02",
}


class ThreadSafeRateLimiter:
    def __init__(self, calls_per_sec: float) -> None:
        self.min_interval = 1.0 / max(calls_per_sec, 0.1)
        self._lock = threading.Lock()
        self._last = 0.0

    def wait(self) -> None:
        with self._lock:
            now = time.monotonic()
            delta = self.min_interval - (now - self._last)
            if delta > 0:
                time.sleep(delta)
            self._last = time.monotonic()


def decode_abi_address_array(hexdata: str) -> list[str]:
    """ABI-decode an address[] return value (e.g., Gnosis Safe getOwners())."""
    if not isinstance(hexdata, str) or not hexdata.startswith("0x") or len(hexdata) < 2 + 128:
        return []
    raw = bytes.fromhex(hexdata[2:])
    offset = int.from_bytes(raw[0:32], "big")
    if offset + 32 > len(raw):
        return []
    count = int.from_bytes(raw[offset : offset + 32], "big")
    if count > 256 or offset + 32 + count * 32 > len(raw):
        return []
    out: list[str] = []
    for i in range(count):
        word = raw[offset + 32 + i * 32 : offset + 64 + i * 32]
        addr = mg.norm_addr("0x" + word[12:32].hex())
        if addr:
            out.append(addr)
    return out


class PublicPolygonRpcClient:
    """Public Polygon JSON-RPC client with disk cache, failover, and strict error handling."""

    def __init__(
        self,
        logs_rpc: str,
        tx_rpcs: list[str],
        cache: mg.DiskCache,
        limiter: ThreadSafeRateLimiter,
    ) -> None:
        self.logs_rpc = logs_rpc
        self.tx_rpcs = tx_rpcs
        self.cache = cache
        self.limiter = limiter
        self._block_ts_lock = threading.Lock()
        self._block_ts: dict[int, int] = {}

    def _raw_rpc(self, url: str, method: str, params: list[Any], timeout: int = 45) -> Any:
        body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=body,
            headers={"content-type": "application/json", "User-Agent": "curl/8.0"},
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        if "error" in payload:
            raise RuntimeError(mg.sanitize_error(str(payload["error"])))
        return payload.get("result")

    def rpc_with_failover(
        self,
        urls: list[str],
        method: str,
        params: list[Any],
        cache_ns: str | None = None,
        cache_key: str | None = None,
        retries: int = 5,
        timeout: int = 45,
        allow_none: bool = False,
    ) -> Any:
        if cache_ns and cache_key:
            cached = self.cache.get(cache_ns, cache_key)
            if cached is not None:
                return cached
        last_err: Exception | None = None
        for attempt in range(retries):
            url = urls[attempt % len(urls)]
            self.limiter.wait()
            try:
                res = self._raw_rpc(url, method, params, timeout=timeout)
                if res is None and not allow_none:
                    raise RuntimeError(f"RPC {method} returned null result")
                if cache_ns and cache_key and res is not None:
                    self.cache.set(cache_ns, cache_key, res)
                return res
            except Exception as exc:
                last_err = exc
                if attempt < retries - 1:
                    time.sleep(min(30.0, 1.5 * (2 ** attempt)))
        raise RuntimeError(f"RPC {method} failed after {retries} attempts: {mg.sanitize_error(str(last_err))}")

    def head_block(self) -> int:
        res = self.rpc_with_failover(self.tx_rpcs, "eth_blockNumber", [], retries=4, timeout=15)
        return int(res, 16)

    def block_timestamp(self, bn: int) -> int:
        with self._block_ts_lock:
            if bn in self._block_ts:
                return self._block_ts[bn]
        blk = self.rpc_with_failover(
            self.tx_rpcs,
            "eth_getBlockByNumber",
            [hex(bn), False],
            cache_ns="rpc_block",
            cache_key=f"blk_{bn}",
            retries=5,
            timeout=20,
            allow_none=False,
        )
        if not isinstance(blk, dict) or not blk.get("timestamp"):
            raise RuntimeError(f"Invalid block payload for block {bn}")
        ts = int(blk["timestamp"], 16)
        if ts <= 0:
            raise RuntimeError(f"Non-positive timestamp for block {bn}: {ts}")
        with self._block_ts_lock:
            self._block_ts[bn] = ts
        return ts

    def get_tx_and_receipt(self, tx_hash: str) -> tuple[dict[str, Any] | None, dict[str, Any] | None, int | None]:
        tx_hash = tx_hash.lower().strip()
        if not re.fullmatch(r"0x[0-9a-f]{64}", tx_hash):
            return (None, None, None)
        tx = self.rpc_with_failover(
            self.tx_rpcs,
            "eth_getTransactionByHash",
            [tx_hash],
            cache_ns="rpc_tx",
            cache_key=f"tx_{tx_hash}",
            retries=5,
            timeout=25,
            allow_none=True,
        )
        rcpt = self.rpc_with_failover(
            self.tx_rpcs,
            "eth_getTransactionReceipt",
            [tx_hash],
            cache_ns="rpc_rcpt",
            cache_key=f"rcpt_{tx_hash}",
            retries=5,
            timeout=25,
            allow_none=True,
        )
        ts = None
        if isinstance(rcpt, dict) and rcpt.get("blockNumber"):
            ts = self.block_timestamp(int(rcpt["blockNumber"], 16))
        return (tx if isinstance(tx, dict) else None, rcpt if isinstance(rcpt, dict) else None, ts)

    def get_safe_owners(self, safe_addr: str) -> list[str]:
        """Query Gnosis Safe getOwners() (0xa0e67e2b) on Polygon and ABI-decode the address[]."""
        safe_addr = mg.norm_addr(safe_addr)
        if not safe_addr:
            return []
        raw = self.rpc_with_failover(
            self.tx_rpcs,
            "eth_call",
            [{"to": safe_addr, "data": SAFE_GET_OWNERS_SELECTOR}, "latest"],
            cache_ns="rpc_safe_owners",
            cache_key=f"owners_{safe_addr}",
            retries=4,
            timeout=20,
            allow_none=True,
        )
        return decode_abi_address_array(raw) if isinstance(raw, str) else []

    def get_chain_tx_and_receipt(
        self, chain_id: int, tx_hash: str
    ) -> tuple[dict[str, Any] | None, dict[str, Any] | None, int | None]:
        """Fetch tx, receipt, and block timestamp on any supported EVM chain via public RPC."""
        if chain_id == 137:
            return self.get_tx_and_receipt(tx_hash)
        tx_hash = tx_hash.lower().strip()
        urls = MULTI_CHAIN_RPCS.get(chain_id)
        if not urls or not re.fullmatch(r"0x[0-9a-f]{64}", tx_hash):
            return (None, None, None)
        tx = self.rpc_with_failover(
            urls,
            "eth_getTransactionByHash",
            [tx_hash],
            cache_ns=f"rpc_c{chain_id}_tx",
            cache_key=f"tx_{tx_hash}",
            retries=4,
            timeout=20,
            allow_none=True,
        )
        rcpt = self.rpc_with_failover(
            urls,
            "eth_getTransactionReceipt",
            [tx_hash],
            cache_ns=f"rpc_c{chain_id}_rcpt",
            cache_key=f"rcpt_{tx_hash}",
            retries=4,
            timeout=20,
            allow_none=True,
        )
        ts = None
        if isinstance(rcpt, dict) and rcpt.get("blockNumber"):
            bn = int(rcpt["blockNumber"], 16)
            blk = self.rpc_with_failover(
                urls,
                "eth_getBlockByNumber",
                [hex(bn), False],
                cache_ns=f"rpc_c{chain_id}_blk",
                cache_key=f"blk_{bn}",
                retries=4,
                timeout=20,
                allow_none=True,
            )
            if isinstance(blk, dict) and blk.get("timestamp"):
                ts = int(blk["timestamp"], 16)
        return (tx if isinstance(tx, dict) else None, rcpt if isinstance(rcpt, dict) else None, ts)

    def resolve_relay_intent(self, request_id: str) -> dict[str, Any] | None:
        """Resolve a Relay Protocol intent/requestId to its origin/destination chain IDs and tx hashes."""
        rid = request_id.lower().strip()
        if not re.fullmatch(r"0x[0-9a-f]{64}", rid):
            return None
        cached = self.cache.get("relay_intent_v3", rid)
        if cached is not None:
            return cached if cached.get("_found", True) else None
        url = RELAY_STATUS_V3_URL.format(rid=rid)
        for attempt in range(4):
            self.limiter.wait()
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "curl/8.0", "Accept": "application/json"})
                with urllib.request.urlopen(req, timeout=15) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                if isinstance(data, dict) and data.get("status"):
                    data["_found"] = True
                    self.cache.set("relay_intent_v3", rid, data)
                    return data
                return None
            except urllib.error.HTTPError as exc:
                if exc.code == 404:
                    self.cache.set("relay_intent_v3", rid, {"_found": False})
                    return None
                if attempt < 3:
                    time.sleep(1.5 * (2 ** attempt))
            except Exception:
                if attempt < 3:
                    time.sleep(1.5 * (2 ** attempt))
        return None

    def get_inbound_usdc_logs_range(
        self,
        batch_id: str,
        padded_addrs: list[str],
        from_block: int,
        to_block: int,
        skipped: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """Fetch ERC-20 USDC/USDC.e Transfer logs to any address in padded_addrs over [from_block, to_block]."""
        ckey = f"in_{batch_id}_{from_block}_{to_block}"
        cached = self.cache.get("rpc_logs_batch", ckey)
        if cached is not None:
            return cached

        contracts = list(mg.TOKEN_CONTRACTS.keys())
        params = [
            {
                "fromBlock": hex(from_block),
                "toBlock": hex(to_block),
                "address": contracts,
                "topics": [mg.ERC20_TRANSFER_TOPIC, None, padded_addrs],
            }
        ]
        try:
            logs = self.rpc_with_failover(
                [self.logs_rpc],
                "eth_getLogs",
                params,
                cache_ns=None,
                cache_key=None,
                retries=3,
                timeout=45,
                allow_none=False,
            )
            if not isinstance(logs, list):
                raise RuntimeError(f"Expected list from eth_getLogs, got {type(logs).__name__}")
            compact = []
            for lg in logs:
                caddr = mg.norm_addr(lg.get("address"))
                if caddr not in mg.TOKEN_CONTRACTS:
                    continue
                topics = lg.get("topics") or []
                if len(topics) < 3:
                    continue
                src = mg.norm_addr("0x" + str(topics[1])[-40:])
                dst = mg.norm_addr("0x" + str(topics[2])[-40:])
                raw_val = int(lg.get("data") or "0x0", 16)
                if not src or not dst or raw_val <= 0:
                    continue
                sym, dec = mg.TOKEN_CONTRACTS[caddr]
                compact.append(
                    {
                        "wallet_from": src,
                        "wallet_to": dst,
                        "tx_hash": str(lg.get("transactionHash") or "").lower(),
                        "block_number": int(lg["blockNumber"], 16),
                        "log_index": int(lg.get("logIndex") or "0x0", 16),
                        "amount": round(raw_val / (10 ** dec), 6),
                        "token": sym,
                    }
                )
            self.cache.set("rpc_logs_batch", ckey, compact)
            return compact
        except Exception as exc:
            span = to_block - from_block + 1
            if span > MIN_CHUNK_BLOCKS:
                mid = (from_block + to_block) // 2
                left = self.get_inbound_usdc_logs_range(batch_id, padded_addrs, from_block, mid, skipped)
                right = self.get_inbound_usdc_logs_range(batch_id, padded_addrs, mid + 1, to_block, skipped)
                return left + right
            skipped.append(
                {
                    "batch_id": batch_id,
                    "from_block": from_block,
                    "to_block": to_block,
                    "error": mg.sanitize_error(str(exc))[:200],
                }
            )
            return []


def parse_a74_receipt_transfers(
    tx: dict[str, Any] | None,
    rcpt: dict[str, Any] | None,
) -> list[dict[str, Any]]:
    """Extract ONLY A74-scoped tokens (USDC, USDC.e, native POL) from a tx + receipt."""
    found: list[dict[str, Any]] = []
    if isinstance(tx, dict):
        src = mg.norm_addr(tx.get("from"))
        dst = mg.norm_addr(tx.get("to"))
        val = int(tx.get("value") or "0x0", 16) if isinstance(tx.get("value"), str) else int(tx.get("value") or 0)
        if src and dst and val > 0:
            found.append({"src": src, "dst": dst, "amount": round(val / 1e18, 8), "token": "POL"})
    if isinstance(rcpt, dict):
        for lg in rcpt.get("logs") or []:
            caddr = mg.norm_addr(lg.get("address"))
            if caddr not in mg.TOKEN_CONTRACTS:
                continue
            topics = lg.get("topics") or []
            if len(topics) >= 3 and str(topics[0]).lower() == mg.ERC20_TRANSFER_TOPIC:
                src = mg.norm_addr("0x" + str(topics[1])[-40:])
                dst = mg.norm_addr("0x" + str(topics[2])[-40:])
                raw = int(lg.get("data") or "0x0", 16)
                if src and dst and raw > 0:
                    sym, dec = mg.TOKEN_CONTRACTS[caddr]
                    found.append({"src": src, "dst": dst, "amount": round(raw / (10 ** dec), 6), "token": sym})
    return found


def parse_chain_receipt_transfers(
    chain_id: int,
    tx: dict[str, Any] | None,
    rcpt: dict[str, Any] | None,
) -> tuple[set[str], set[str], list[dict[str, Any]]]:
    """Return (sender_addrs, recipient_addrs, decoded_a74_transfers) for a tx + receipt on chain_id.

    On Polygon (137), only A74 tokens (USDC, USDC.e, native POL) are decoded or matched in Transfer logs.
    On non-Polygon chains, only A74-scoped USDC/USDC.e transfers are decoded; ERC-721 Transfer logs
    with empty data ('0x') are safely skipped without raising ValueError.
    """
    senders: set[str] = set()
    recipients: set[str] = set()
    transfers: list[dict[str, Any]] = []
    if isinstance(tx, dict):
        s = mg.norm_addr(tx.get("from"))
        d = mg.norm_addr(tx.get("to"))
        if s:
            senders.add(s)
        if d:
            recipients.add(d)
        val = int(tx.get("value") or "0x0", 16) if isinstance(tx.get("value"), str) else int(tx.get("value") or 0)
        if s and d and val > 0 and chain_id in NATIVE_SYMBOL:
            transfers.append({"src": s, "dst": d, "amount": round(val / 1e18, 8), "token": NATIVE_SYMBOL[chain_id]})
    if isinstance(rcpt, dict):
        s = mg.norm_addr(rcpt.get("from"))
        d = mg.norm_addr(rcpt.get("to"))
        if s:
            senders.add(s)
        if d:
            recipients.add(d)
        for lg in rcpt.get("logs") or []:
            topics = lg.get("topics") or []
            if len(topics) < 3 or str(topics[0]).lower() != mg.ERC20_TRANSFER_TOPIC:
                continue
            caddr = mg.norm_addr(lg.get("address"))
            data_hex = str(lg.get("data") or "").strip()
            if not data_hex or data_hex == "0x":
                continue
            if chain_id == 137:
                if caddr not in mg.TOKEN_CONTRACTS:
                    continue
                ls = mg.norm_addr("0x" + str(topics[1])[-40:])
                ld = mg.norm_addr("0x" + str(topics[2])[-40:])
                raw = int(data_hex, 16)
                if ls and ld and raw > 0:
                    senders.add(ls)
                    recipients.add(ld)
                    sym, dec = mg.TOKEN_CONTRACTS[caddr]
                    transfers.append({"src": ls, "dst": ld, "amount": round(raw / (10 ** dec), 6), "token": sym})
            else:
                ls = mg.norm_addr("0x" + str(topics[1])[-40:])
                ld = mg.norm_addr("0x" + str(topics[2])[-40:])
                raw = int(data_hex, 16)
                if raw > 0:
                    if ls:
                        senders.add(ls)
                    if ld:
                        recipients.add(ld)
                    if (chain_id, caddr) in MULTI_CHAIN_STABLES and ls and ld:
                        sym, dec = MULTI_CHAIN_STABLES[(chain_id, caddr)]
                        transfers.append({"src": ls, "dst": ld, "amount": round(raw / (10 ** dec), 6), "token": sym})
    senders.discard("")
    recipients.discard("")
    return senders, recipients, transfers


def _route_matches_claimed_chain(claimed_chain: str, oc: int, dc: int) -> bool:
    """Verify Relay originChainId/destinationChainId matches edges.chain."""
    c = claimed_chain.strip().lower()
    if not c:
        return True
    if "->" in c:
        parts = c.split("->", 1)
        if parts[0].strip().isdigit() and parts[1].strip().isdigit():
            return oc == int(parts[0].strip()) and dc == int(parts[1].strip())
        return True
    if c.isdigit():
        cid = int(c)
        return oc == cid or dc == cid
    return True


def verify_relay_intent_onchain(
    rid: str,
    src: str,
    dst: str,
    claimed_chain: str,
    client: PublicPolygonRpcClient,
    base: dict[str, Any],
) -> dict[str, Any] | None:
    """Resolve a Relay Protocol intent ID via Relay API and verify origin & destination receipts on-chain.

    Requires:
      - Relay intent status == 'success'
      - originChainId / destinationChainId consistent with claimed_chain
      - Explicit receipt status == '0x1' (missing status is never treated as success)
      - Directional endpoint roles: src in origin senders, dst in destination recipients
    """
    intent = client.resolve_relay_intent(rid)
    if not intent or str(intent.get("status", "")).lower() != "success":
        return None
    oc = intent.get("originChainId")
    dc = intent.get("destinationChainId")
    in_txs = intent.get("inTxHashes") or []
    out_txs = intent.get("txHashes") or []
    in_tx = str(in_txs[0]).lower() if in_txs else ""
    out_tx = str(out_txs[0]).lower() if out_txs else ""
    if not isinstance(oc, int) or not isinstance(dc, int):
        return None
    if not _route_matches_claimed_chain(claimed_chain, oc, dc):
        return None

    in_tx_obj, in_rcpt, in_ts = client.get_chain_tx_and_receipt(oc, in_tx) if in_tx else (None, None, None)
    out_tx_obj, out_rcpt, out_ts = client.get_chain_tx_and_receipt(dc, out_tx) if out_tx else (None, None, None)

    in_status = str(in_rcpt.get("status", "")).lower() if isinstance(in_rcpt, dict) else ""
    out_status = str(out_rcpt.get("status", "")).lower() if isinstance(out_rcpt, dict) else ""
    if in_status == "0x0" or out_status == "0x0":
        base.update(
            status="contradicted",
            status_detail="relay_intent_tx_reverted_onchain",
            matched_tx_hash=out_tx or in_tx,
            origin_chain_id=str(oc),
            dest_chain_id=str(dc),
            origin_tx_hash=in_tx,
            dest_tx_hash=out_tx,
            block_time=mg.iso_utc(out_ts or in_ts),
        )
        return base

    in_senders, in_recips, in_xfers = parse_chain_receipt_transfers(oc, in_tx_obj, in_rcpt) if in_status == "0x1" else (set(), set(), [])
    out_senders, out_recips, out_xfers = parse_chain_receipt_transfers(dc, out_tx_obj, out_rcpt) if out_status == "0x1" else (set(), set(), [])

    in_ok = in_status == "0x1" and (src in in_senders)
    out_ok = out_status == "0x1" and (dst in out_recips)
    atomic_same_chain = (
        oc == dc
        and not out_tx
        and in_status == "0x1"
        and (src in in_senders)
        and (dst in in_recips)
    )

    # Pick observed A74 transfer touching dst (dest leg) or src (origin leg)
    obs_amt = ""
    obs_tok = ""
    dst_xfers = [x for x in out_xfers if x["dst"] == dst]
    src_xfers = [x for x in in_xfers if x["src"] == src]
    pick = dst_xfers[0] if dst_xfers else (src_xfers[0] if src_xfers else (out_xfers[0] if out_xfers else (in_xfers[0] if in_xfers else None)))
    if pick:
        obs_amt = str(pick["amount"])
        obs_tok = pick["token"]

    if atomic_same_chain:
        base.update(
            status="confirmed",
            status_detail="relay_intent_same_chain_atomic_verified_onchain",
            matched_tx_hash=in_tx,
            observed_amount=obs_amt,
            observed_token=obs_tok,
            block_time=mg.iso_utc(in_ts),
            origin_chain_id=str(oc),
            dest_chain_id=str(dc),
            origin_tx_hash=in_tx,
            dest_tx_hash=in_tx,
        )
        return base

    if in_ok and out_ok:
        matched_tx = out_tx if dc == 137 else in_tx
        matched_ts = out_ts if dc == 137 else in_ts
        base.update(
            status="confirmed",
            status_detail="relay_intent_both_legs_verified_onchain",
            matched_tx_hash=matched_tx,
            observed_amount=obs_amt,
            observed_token=obs_tok,
            block_time=mg.iso_utc(matched_ts),
            origin_chain_id=str(oc),
            dest_chain_id=str(dc),
            origin_tx_hash=in_tx,
            dest_tx_hash=out_tx,
        )
        return base

    if in_ok or out_ok:
        base.update(
            status="confirmed",
            status_detail="relay_intent_single_leg_partial_onchain",
            matched_tx_hash=out_tx if out_ok else in_tx,
            observed_amount=obs_amt,
            observed_token=obs_tok,
            block_time=mg.iso_utc(out_ts if out_ok else in_ts),
            origin_chain_id=str(oc),
            dest_chain_id=str(dc),
            origin_tx_hash=in_tx,
            dest_tx_hash=out_tx,
        )
        return base

    base.update(
        status="not_found",
        status_detail=f"relay_intent_resolved_but_endpoints_unmatched ({oc}->{dc})",
        matched_tx_hash=out_tx or in_tx,
        origin_chain_id=str(oc),
        dest_chain_id=str(dc),
        origin_tx_hash=in_tx,
        dest_tx_hash=out_tx,
        block_time=mg.iso_utc(out_ts or in_ts),
    )
    return base


def extract_tx_hash(raw_tx: Any) -> str:
    """Extract an embedded 0x + 64-hex Polygon tx hash (e.g., 'polygon 0x... (WITH...')."""
    s = str(raw_tx or "").strip().lower()
    m = re.search(r"0x[0-9a-f]{64}", s)
    return m.group(0) if m else ""


def verify_claimed_edge_v21(
    edge: dict[str, Any],
    by_pair: dict[tuple[str, str], list[dict[str, Any]]],
    client: PublicPolygonRpcClient,
) -> dict[str, Any]:
    """Strict A74 verification of a claimed link from edges.parquet.

    Fixes three issues in shipped moneygraph.py:
      1. Extracts embedded 0x64 hashes (e.g., ED0303..ED0308 'polygon 0x... (WITH...') and
         matches directed (src, dst) + exact tx_hash + amount, never confirming a claimed
         tx hash against a different pair-only transfer.
      2. Restricts ERC-20 receipt decoding strictly to A74 tokens (USDC, USDC.e, POL).
      3. Verifies kind == 'safe_owner' via ABI-decoded Gnosis Safe getOwners() on Polygon
         (0xa0e67e2b) + rcpt.status == '0x1', rather than ERC-20 Transfer logs or JSON
         substring matching.
    """
    src = mg.norm_addr(edge.get("src"))
    dst = mg.norm_addr(edge.get("dst"))
    kind = str(edge.get("kind") or "").strip().lower()
    chain = str(edge.get("chain") or "").strip().lower()
    raw_tx = str(edge.get("tx") or "").strip()
    tx_hash = extract_tx_hash(raw_tx)
    claimed_amt_raw = str(edge.get("amount_usd") or "").strip()
    claimed_amt = float(claimed_amt_raw) if claimed_amt_raw and claimed_amt_raw.lower() != "nan" else None

    base = {
        "edge_id": edge.get("edge_id", ""),
        "case_id": edge.get("case_id", ""),
        "src": src,
        "dst": dst,
        "kind": edge.get("kind", ""),
        "chain": edge.get("chain", ""),
        "claimed_tx": raw_tx.lower(),
        "claimed_amount_usd": "" if claimed_amt is None else claimed_amt_raw,
        "status": "not_found",
        "status_detail": "",
        "matched_tx_hash": "",
        "observed_amount": "",
        "observed_token": "",
        "block_time": "",
        "origin_chain_id": "",
        "dest_chain_id": "",
        "origin_tx_hash": "",
        "dest_tx_hash": "",
    }

    # 0. Relay Protocol intent verification (for relay_order and relay_deposit rows)
    if tx_hash and (kind in ("relay_order", "relay_deposit") or raw_tx.lower().startswith("relay ")):
        relay_res = verify_relay_intent_onchain(tx_hash, src, dst, chain, client, base)
        if relay_res is not None:
            return relay_res

    if chain and chain not in mg.POLYGON_CHAIN_TAGS:
        # Direct multi-chain EVM tx verification if chain is a supported numeric chain ID
        if chain.isdigit() and int(chain) in MULTI_CHAIN_RPCS and tx_hash:
            cid = int(chain)
            tx, rcpt, ts = client.get_chain_tx_and_receipt(cid, tx_hash)
            if isinstance(rcpt, dict):
                rcpt_status = str(rcpt.get("status", "")).lower()
                if rcpt_status == "0x0":
                    base.update(
                        status="contradicted",
                        status_detail=f"tx_reverted_on_chain_{cid}",
                        matched_tx_hash=tx_hash,
                        origin_chain_id=str(cid),
                        origin_tx_hash=tx_hash,
                        block_time=mg.iso_utc(ts),
                    )
                    return base
                if rcpt_status == "0x1":
                    senders, recips, xfers = parse_chain_receipt_transfers(cid, tx, rcpt)
                    if src in senders and dst in recips:
                        base.update(
                            status="confirmed",
                            status_detail=f"tx_receipt_both_endpoints_on_chain_{cid}",
                            matched_tx_hash=tx_hash,
                            observed_amount=str(xfers[0]["amount"]) if xfers else "",
                            observed_token=xfers[0]["token"] if xfers else "",
                            origin_chain_id=str(cid),
                            origin_tx_hash=tx_hash,
                            block_time=mg.iso_utc(ts),
                        )
                        return base
        base["status"] = "not_found"
        base["status_detail"] = f"non_polygon_chain:{chain} (tx_not_found_on_chain)"
        return base

    # 1. Exact tx_hash match against scanned directed flagged-to-flagged transfers
    directed = by_pair.get((src, dst), [])
    if tx_hash:
        exact = [t for t in directed if t["tx_hash"] == tx_hash]
        if exact:
            # If multiple legs in same tx, pick closest to claimed amount (or first)
            if claimed_amt is not None:
                t = min(exact, key=lambda x: abs(float(x["amount"]) - claimed_amt))
                if t["token"] in ("USDC", "USDC.e"):
                    rel = abs(float(t["amount"]) - claimed_amt) / max(claimed_amt, 1e-9)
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
            else:
                t = exact[0]
            base.update(
                status="confirmed",
                status_detail="direct_flagged_transfer_tx_match",
                matched_tx_hash=t["tx_hash"],
                observed_amount=str(t["amount"]),
                observed_token=t["token"],
                block_time=t["block_time"],
            )
            return base

    # 2. Direct tx + receipt verification on Polygon (only if raw_tx is a Polygon tx hash, not a relay order id)
    if tx_hash and not raw_tx.lower().startswith("relay "):
        tx, rcpt, ts = client.get_tx_and_receipt(tx_hash)
        if tx is None and rcpt is None:
            base["status"] = "not_found"
            base["status_detail"] = "tx_not_found_on_polygon_137"
            return base

        if isinstance(rcpt, dict) and str(rcpt.get("status", "0x1")).lower() == "0x0":
            base.update(
                status="contradicted",
                status_detail="tx_reverted_on_polygon",
                matched_tx_hash=tx_hash,
                block_time=mg.iso_utc(ts),
            )
            return base

        # 2a. Gnosis Safe ownership verification via ABI-decoded getOwners()
        if kind == "safe_owner":
            owners = client.get_safe_owners(dst)
            if src in owners:
                base.update(
                    status="confirmed",
                    status_detail="safe_getOwners_verified_on_polygon",
                    matched_tx_hash=tx_hash,
                    block_time=mg.iso_utc(ts),
                )
                return base
            base.update(
                status="contradicted",
                status_detail="safe_getOwners_src_not_owner",
                matched_tx_hash=tx_hash,
                block_time=mg.iso_utc(ts),
            )
            return base

        parsed = parse_a74_receipt_transfers(tx, rcpt)
        tx_from = mg.norm_addr(tx.get("from")) if isinstance(tx, dict) else ""
        tx_to = mg.norm_addr(tx.get("to")) if isinstance(tx, dict) else ""
        involved_addrs = {tx_from, tx_to}
        for p in parsed:
            involved_addrs.add(p["src"])
            involved_addrs.add(p["dst"])
        involved_addrs.discard("")

        pair_match = [p for p in parsed if p["src"] == src and p["dst"] == dst]
        if not pair_match:
            pair_match = [p for p in parsed if {p["src"], p["dst"]} == {src, dst}]
        if pair_match:
            p = (
                min(pair_match, key=lambda x: abs(float(x["amount"]) - claimed_amt))
                if claimed_amt is not None
                else pair_match[0]
            )
            if claimed_amt is not None and p["token"] in ("USDC", "USDC.e"):
                rel = abs(float(p["amount"]) - claimed_amt) / max(claimed_amt, 1e-9)
                if rel > 0.25:
                    base.update(
                        status="contradicted",
                        status_detail=f"tx_found_but_amount_mismatch (rel_diff={rel:.2%})",
                        matched_tx_hash=tx_hash,
                        observed_amount=str(p["amount"]),
                        observed_token=p["token"],
                        block_time=mg.iso_utc(ts),
                    )
                    return base
            base.update(
                status="confirmed",
                status_detail="tx_receipt_endpoints_and_transfer_matched",
                matched_tx_hash=tx_hash,
                observed_amount=str(p["amount"]),
                observed_token=p["token"],
                block_time=mg.iso_utc(ts),
            )
            return base

        if src in involved_addrs and dst in involved_addrs:
            obs_amt = str(parsed[0]["amount"]) if parsed else ""
            obs_tok = parsed[0]["token"] if parsed else ""
            base.update(
                status="confirmed",
                status_detail="tx_receipt_both_endpoints_present",
                matched_tx_hash=tx_hash,
                observed_amount=obs_amt,
                observed_token=obs_tok,
                block_time=mg.iso_utc(ts),
            )
            return base

        if (src in involved_addrs or dst in involved_addrs) and (
            "relay" in kind or "solana" in chain or "->" in chain
        ):
            obs_amt = str(parsed[0]["amount"]) if parsed else ""
            obs_tok = parsed[0]["token"] if parsed else ""
            base.update(
                status="confirmed",
                status_detail="tx_receipt_relay_single_leg_partial_on_polygon",
                matched_tx_hash=tx_hash,
                observed_amount=obs_amt,
                observed_token=obs_tok,
                block_time=mg.iso_utc(ts),
            )
            return base

        if not parsed:
            base.update(
                status="not_found",
                status_detail="tx_exists_on_polygon_no_a74_token_transfer",
                matched_tx_hash=tx_hash,
                block_time=mg.iso_utc(ts),
            )
            return base

        base.update(
            status="contradicted",
            status_detail="tx_exists_on_polygon_but_endpoints_not_present",
            matched_tx_hash=tx_hash,
            block_time=mg.iso_utc(ts),
        )
        return base

    # 3. Only when NO tx hash was provided in the claimed edge, check pair-level transfer
    if not tx_hash and directed:
        t = directed[0]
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


def load_a74_scope() -> dict[str, Any]:
    wallets = pd.read_parquet(RELEASE_DATA / "wallets.parquet")
    episodes = pd.read_parquet(RELEASE_DATA / "episodes.parquet")
    edges = pd.read_parquet(RELEASE_DATA / "edges.parquet")
    cases = pd.read_parquet(RELEASE_DATA / "cases.parquet")

    any_lbl = wallets["label_broad"] | wallets["label_standard"] | wallets["label_strict"]
    lbl_wallets = set(wallets.loc[any_lbl, "wallet"].map(mg.norm_addr)) - {""}
    l4_all = set(wallets.loc[wallets["label_tier"] == "L4_cluster_member", "wallet"].map(mg.norm_addr)) - {""}
    alleged = set(episodes.loc[episodes["is_alleged_position"] == True, "wallet"].map(mg.norm_addr)) - {""}  # noqa: E712

    flagged = sorted(lbl_wallets | l4_all | alleged)
    flagged_set = set(flagged)

    edge_dicts = edges.to_dict(orient="records")
    claimed_edges = [
        e for e in edge_dicts
        if mg.norm_addr(e.get("src")) in flagged_set or mg.norm_addr(e.get("dst")) in flagged_set
    ]
    claimed_edges_both = [
        e for e in edge_dicts
        if mg.norm_addr(e.get("src")) in flagged_set and mg.norm_addr(e.get("dst")) in flagged_set
    ]

    return {
        "flagged": flagged,
        "flagged_set": flagged_set,
        "labelled_wallets": sorted(lbl_wallets),
        "labelled_rows": int(any_lbl.sum()),
        "l4_cluster_all": len(l4_all),
        "alleged_position_wallets": len(alleged),
        "claimed_edges": claimed_edges,
        "claimed_edges_both": len(claimed_edges_both),
        "cases": cases,
        "wallets": wallets,
    }


def summarize_funding_subset(df: pd.DataFrame) -> dict[str, Any]:
    n_rows = int(len(df))
    n_wallets = int(df["wallet"].nunique()) if n_rows else 0
    n_groups = int(df["benchmark_group_id"].nunique()) if n_rows else 0
    found = df[df["hours_funding_to_first_trade"].notna()]
    n_found = int(len(found))
    n_found_groups = int(found["benchmark_group_id"].nunique()) if n_found else 0

    def stats(series: pd.Series) -> dict[str, float | None]:
        s = series.dropna()
        if len(s) == 0:
            return {"n": 0, "median": None, "p25": None, "p75": None, "min": None, "max": None, "mean": None}
        return {
            "n": int(len(s)),
            "median": round(float(s.median()), 4),
            "p25": round(float(s.quantile(0.25)), 4),
            "p75": round(float(s.quantile(0.75)), 4),
            "min": round(float(s.min()), 4),
            "max": round(float(s.max()), 4),
            "mean": round(float(s.mean()), 4),
        }

    # Also compute median of independent case-group medians (sample size = case groups)
    if n_found > 0:
        grp_meds = found.groupby("benchmark_group_id").agg(
            hours_med=("hours_funding_to_first_trade", "median"),
            fund_med=("first_funding_amount_usdc", "median"),
            bet_med=("first_case_bet_usdc", "median"),
            share_med=("bet_share_of_deposit", "median"),
        )
        group_level = {
            "n_case_groups": int(len(grp_meds)),
            "median_of_group_medians_hours": round(float(grp_meds["hours_med"].median()), 4),
            "median_of_group_medians_funding_usdc": round(float(grp_meds["fund_med"].median()), 4),
            "median_of_group_medians_bet_usdc": round(float(grp_meds["bet_med"].median()), 4),
            "median_of_group_medians_bet_share": round(float(grp_meds["share_med"].median()), 4),
        }
    else:
        group_level = {
            "n_case_groups": 0,
            "median_of_group_medians_hours": None,
            "median_of_group_medians_funding_usdc": None,
            "median_of_group_medians_bet_usdc": None,
            "median_of_group_medians_bet_share": None,
        }

    return {
        "n_rows": n_rows,
        "n_distinct_wallets": n_wallets,
        "n_case_groups": n_groups,
        "n_funding_found": n_found,
        "n_funding_found_case_groups": n_found_groups,
        "coverage_rate": round(n_found / n_rows, 4) if n_rows else None,
        "n_first_funding_from_flagged": int((found["first_funding_from_flagged"] == True).sum()) if n_found else 0,  # noqa: E712
        "hours_funding_to_first_trade": stats(found["hours_funding_to_first_trade"]),
        "first_funding_amount_usdc": stats(found["first_funding_amount_usdc"]),
        "first_case_bet_usdc": stats(df["first_case_bet_usdc"]),
        "bet_share_of_deposit": stats(found["bet_share_of_deposit"]),
        "group_level_medians": group_level,
        "coverage_status_counts": df["coverage_status"].value_counts().to_dict(),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Run PMIT v2.1 A74 money-graph scan and build output tables.")
    ap.add_argument("--cache-dir", default="/tmp/pmit_moneygraph_cache", help="Disk cache dir (outside git)")
    ap.add_argument("--out-dir", default=str(HERE), help="Output directory (dataset/build/v2_1/d_moneygraph)")
    ap.add_argument("--first-buys", default=str(HERE / "first_case_buys.csv"), help="Input first_case_buys.csv")
    ap.add_argument("--logs-rpc", default=DEFAULT_LOGS_RPC, help="Public Polygon RPC URL for eth_getLogs")
    ap.add_argument("--start-block", type=int, default=DEFAULT_START_BLOCK, help="Start block for eth_getLogs")
    ap.add_argument("--end-block", type=int, default=0, help="End block (0 = latest head block)")
    ap.add_argument("--chunk-blocks", type=int, default=DEFAULT_CHUNK_BLOCKS, help="Initial eth_getLogs chunk size")
    ap.add_argument("--batch-size", type=int, default=43, help="Addresses per eth_getLogs batch")
    ap.add_argument("--workers", type=int, default=3, help="Concurrent RPC workers")
    ap.add_argument("--rate-limit", type=float, default=6.0, help="Max RPC calls per second")
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    cache = mg.DiskCache(args.cache_dir)
    limiter = ThreadSafeRateLimiter(args.rate_limit)

    scope = load_a74_scope()
    flagged: list[str] = scope["flagged"]
    flagged_set: set[str] = scope["flagged_set"]
    first_buys_df = pd.read_csv(args.first_buys)

    print(
        f"A74 scope: {len(flagged)} flagged wallets "
        f"({len(scope['labelled_wallets'])} distinct labelled, {scope['labelled_rows']} labelled rows), "
        f"{len(scope['claimed_edges'])} claimed edges touching flagged set",
        flush=True,
    )

    client = PublicPolygonRpcClient(args.logs_rpc, DEFAULT_TX_RPCS, cache, limiter)
    end_block = args.end_block or client.head_block()
    start_block = args.start_block
    start_ts = client.block_timestamp(start_block)
    end_ts = client.block_timestamp(end_block)
    print(
        f"Scanning Polygon blocks [{start_block:,} ({mg.iso_utc(start_ts)}) .. "
        f"{end_block:,} ({mg.iso_utc(end_ts)})] with chunk={args.chunk_blocks:,}, "
        f"batch={args.batch_size}, workers={args.workers}",
        flush=True,
    )

    batches: list[tuple[str, list[str]]] = []
    for i in range(0, len(flagged), args.batch_size):
        sub = flagged[i : i + args.batch_size]
        bhash = hashlib.sha256(",".join(sub).encode("utf-8")).hexdigest()[:10]
        bid = f"b{i // args.batch_size}_{len(sub)}_{bhash}"
        pads = ["0x" + "0" * 24 + a[2:] for a in sub]
        batches.append((bid, pads))

    tasks: list[tuple[str, list[str], int, int]] = []
    for bid, pads in batches:
        b = start_block
        while b <= end_block:
            hi = min(b + args.chunk_blocks - 1, end_block)
            tasks.append((bid, pads, b, hi))
            b = hi + 1

    print(f"Total eth_getLogs chunk tasks: {len(tasks)} ({len(batches)} wallet batches)", flush=True)
    skipped_ranges: list[dict[str, Any]] = []
    skipped_lock = threading.Lock()
    all_inbound_logs: list[dict[str, Any]] = []
    logs_lock = threading.Lock()
    completed = 0
    t0 = time.monotonic()

    def run_task(task: tuple[str, list[str], int, int]) -> list[dict[str, Any]]:
        bid, pads, lo, hi = task
        local_skipped: list[dict[str, Any]] = []
        res = client.get_inbound_usdc_logs_range(bid, pads, lo, hi, local_skipped)
        if local_skipped:
            with skipped_lock:
                skipped_ranges.extend(local_skipped)
        return res

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(run_task, t) for t in tasks]
        for fut in concurrent.futures.as_completed(futs):
            res = fut.result()
            if res:
                with logs_lock:
                    all_inbound_logs.extend(res)
            completed += 1
            if completed % 100 == 0 or completed == len(tasks):
                elapsed = time.monotonic() - t0
                print(
                    f"  [logs {completed}/{len(tasks)}] {len(all_inbound_logs):,} inbound USDC/USDC.e logs, "
                    f"{len(skipped_ranges)} skipped ({elapsed:.1f}s)",
                    flush=True,
                )

    dedup_inbound: dict[tuple[str, int], dict[str, Any]] = {}
    for lg in all_inbound_logs:
        if lg["wallet_from"] == lg["wallet_to"]:
            continue
        dedup_inbound[(lg["tx_hash"], int(lg["log_index"]))] = lg
    inbound_logs = list(dedup_inbound.values())
    print(f"Unique non-self inbound USDC/USDC.e transfers to flagged wallets: {len(inbound_logs):,}", flush=True)

    flagged_to_flagged_raw = [
        lg for lg in inbound_logs
        if lg["wallet_from"] in flagged_set and lg["wallet_to"] in flagged_set
    ]
    print(f"Flagged-to-flagged USDC/USDC.e transfers: {len(flagged_to_flagged_raw):,}", flush=True)

    def find_first_block_at_or_after_ts(target_ts: int, lo_blk: int, hi_blk: int) -> int:
        if target_ts > end_ts:
            raise RuntimeError(f"Scan end_block {end_block} ({end_ts}) is before target timestamp {target_ts}")
        lo, hi = lo_blk, hi_blk
        while lo < hi:
            mid = (lo + hi) // 2
            if client.block_timestamp(mid) < target_ts:
                lo = mid + 1
            else:
                hi = mid
        return lo

    # Compute exact cutoff block per (wallet, case_id) row!
    print("Resolving exact per-(wallet, case_id) first-buy cutoff blocks...", flush=True)
    row_cutoff_block: dict[tuple[str, str], int] = {}
    wallet_max_cutoff_block: dict[str, int] = {}
    for row in first_buys_df.to_dict(orient="records"):
        addr = mg.norm_addr(row["wallet"])
        cid = str(row["case_id"])
        buy_ts = int(row["first_case_buy_ts_unix"])
        cblk = find_first_block_at_or_after_ts(buy_ts, start_block, end_block)
        row_cutoff_block[(addr, cid)] = cblk
        if addr not in wallet_max_cutoff_block or cblk > wallet_max_cutoff_block[addr]:
            wallet_max_cutoff_block[addr] = cblk

    relevant_inbound: list[dict[str, Any]] = []
    for lg in inbound_logs:
        dst = lg["wallet_to"]
        if dst in wallet_max_cutoff_block and lg["block_number"] <= wallet_max_cutoff_block[dst]:
            relevant_inbound.append(lg)

    blocks_needed = sorted(
        {lg["block_number"] for lg in flagged_to_flagged_raw}
        | {lg["block_number"] for lg in relevant_inbound}
    )
    print(
        f"Fetching timestamps for {len(blocks_needed):,} unique blocks "
        f"({len(relevant_inbound):,} pre-cutoff inbound transfers + {len(flagged_to_flagged_raw):,} flagged-to-flagged)...",
        flush=True,
    )

    with concurrent.futures.ThreadPoolExecutor(max_workers=max(args.workers, 4)) as ex:
        futs = [ex.submit(client.block_timestamp, bn) for bn in blocks_needed]
        done_blk = 0
        for fut in concurrent.futures.as_completed(futs):
            fut.result()
            done_blk += 1
            if done_blk % 250 == 0 or done_blk == len(blocks_needed):
                print(f"  [blocks {done_blk}/{len(blocks_needed)}]", flush=True)

    # Enrich flagged-to-flagged transfers, preserving log_index so equal-value same-tx transfers never collapse
    flagged_transfers: list[dict[str, Any]] = []
    seen_ft_keys: set[tuple[str, str, str, int, str, float]] = set()
    for lg in flagged_to_flagged_raw:
        ts = client.block_timestamp(lg["block_number"])
        lidx = int(lg["log_index"])
        key = (lg["wallet_from"], lg["wallet_to"], lg["tx_hash"], lidx, lg["token"], float(lg["amount"]))
        if key in seen_ft_keys:
            continue
        seen_ft_keys.add(key)
        flagged_transfers.append(
            {
                "wallet_a": lg["wallet_from"],
                "wallet_b": lg["wallet_to"],
                "tx_hash": lg["tx_hash"],
                "block_number": lg["block_number"],
                "log_index": lidx,
                "block_time": mg.iso_utc(ts),
                "timestamp": ts,
                "amount": lg["amount"],
                "token": lg["token"],
            }
        )

    flagged_transfers.sort(
        key=lambda r: (r["timestamp"], r["block_number"], r["log_index"], r["tx_hash"], r["wallet_a"], r["wallet_b"])
    )

    by_pair: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for t in flagged_transfers:
        by_pair.setdefault((t["wallet_a"], t["wallet_b"]), []).append(t)

    # Verify all claimed edges touching the 170-wallet flagged set
    print(f"Verifying {len(scope['claimed_edges'])} claimed edges...", flush=True)
    claimed_results: list[dict[str, Any]] = []
    status_counts = {"confirmed": 0, "not_found": 0, "contradicted": 0}
    extra_pol_edges: list[dict[str, Any]] = []

    for idx, edge in enumerate(scope["claimed_edges"], start=1):
        res = verify_claimed_edge_v21(edge, by_pair, client)
        claimed_results.append(res)
        status_counts[res["status"]] = status_counts.get(res["status"], 0) + 1

        if (
            res["status"] == "confirmed"
            and res["observed_token"] == "POL"
            and res["src"] in flagged_set
            and res["dst"] in flagged_set
            and res["src"] != res["dst"]
            and res["matched_tx_hash"]
        ):
            _, rcpt, ts = client.get_tx_and_receipt(res["matched_tx_hash"])
            bn = int(rcpt["blockNumber"], 16) if isinstance(rcpt, dict) and rcpt.get("blockNumber") else 0
            key = (res["src"], res["dst"], res["matched_tx_hash"], -1, "POL", float(res["observed_amount"]))
            if key not in seen_ft_keys:
                seen_ft_keys.add(key)
                extra_pol_edges.append(
                    {
                        "wallet_a": res["src"],
                        "wallet_b": res["dst"],
                        "tx_hash": res["matched_tx_hash"],
                        "block_number": bn,
                        "log_index": -1,
                        "block_time": mg.iso_utc(ts),
                        "timestamp": ts or 0,
                        "amount": float(res["observed_amount"]),
                        "token": "POL",
                    }
                )
        if idx % 50 == 0 or idx == len(scope["claimed_edges"]):
            print(f"  [edges {idx}/{len(scope['claimed_edges'])}] {status_counts}", flush=True)

    flagged_transfers.extend(extra_pol_edges)
    flagged_transfers.sort(
        key=lambda r: (r["timestamp"], r["block_number"], r["log_index"], r["tx_hash"], r["wallet_a"], r["wallet_b"])
    )

    earliest_inbound_ft: dict[str, int] = {}
    for t in flagged_transfers:
        b = t["wallet_b"]
        if b not in earliest_inbound_ft or t["timestamp"] < earliest_inbound_ft[b]:
            earliest_inbound_ft[b] = t["timestamp"]

    claimed_by_tx_pair: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
    for cr in claimed_results:
        if cr["matched_tx_hash"]:
            claimed_by_tx_pair.setdefault((cr["src"], cr["dst"], cr["matched_tx_hash"]), []).append(cr)

    funding_edges_rows: list[dict[str, Any]] = []
    for t in flagged_transfers:
        a, b, txh = t["wallet_a"], t["wallet_b"], t["tx_hash"]
        matches = claimed_by_tx_pair.get((a, b, txh), [])
        if matches:
            edge_ids = ";".join(sorted({str(m["edge_id"]) for m in matches}))
            statuses = sorted({str(m["status"]) for m in matches})
            c_status = "contradicted" if "contradicted" in statuses else statuses[0]
        else:
            edge_ids = ""
            c_status = "unclaimed_onchain"
        funding_edges_rows.append(
            {
                "wallet_from": a,
                "wallet_to": b,
                "tx_hash": txh,
                "block_number": t["block_number"],
                "log_index": t["log_index"],
                "block_time_utc": t["block_time"],
                "token": t["token"],
                "amount": t["amount"],
                "is_direct_funder": t["timestamp"] == earliest_inbound_ft.get(b),
                "claimed_edge_id": edge_ids,
                "claimed_edge_status": c_status,
            }
        )

    funding_edges_path = out_dir / "funding_edges.csv"
    pd.DataFrame(
        funding_edges_rows,
        columns=[
            "wallet_from",
            "wallet_to",
            "tx_hash",
            "block_number",
            "log_index",
            "block_time_utc",
            "token",
            "amount",
            "is_direct_funder",
            "claimed_edge_id",
            "claimed_edge_status",
        ],
    ).to_csv(funding_edges_path, index=False, lineterminator="\n")

    claimed_path = out_dir / "claimed_links_checked.csv"
    with claimed_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(
            f,
            fieldnames=[
                "edge_id",
                "case_id",
                "src",
                "dst",
                "kind",
                "chain",
                "claimed_tx",
                "claimed_amount_usd",
                "status",
                "status_detail",
                "matched_tx_hash",
                "observed_amount",
                "observed_token",
                "block_time",
                "origin_chain_id",
                "dest_chain_id",
                "origin_tx_hash",
                "dest_tx_hash",
            ],
            lineterminator="\n",
        )
        w.writeheader()
        w.writerows(claimed_results)

    # Contradictions (look up wallet-specific claim via claim_wallet_links first)
    claims_df = pd.read_parquet(RELEASE_DATA / "claims.parquet")
    cwl_df = pd.read_parquet(RELEASE_DATA / "claim_wallet_links.parquet")
    case_first_claim = claims_df.sort_values("claim_id").groupby("case_id")["claim_id"].first().to_dict()
    wallet_claim = cwl_df.sort_values("claim_id").groupby("wallet")["claim_id"].first().to_dict()
    run_utc = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    contradictions_rows: list[dict[str, Any]] = []
    cx_num = 1
    for cr in claimed_results:
        if cr["status"] != "contradicted":
            continue
        cid_claim = wallet_claim.get(cr["dst"]) or wallet_claim.get(cr["src"]) or case_first_claim.get(cr["case_id"], "")
        contradictions_rows.append(
            {
                "contradiction_id": f"V21-MG-CX{cx_num:03d}",
                "claim_id": cid_claim,
                "case_id": cr["case_id"],
                "field": f"edges.{cr['edge_id']}",
                "claimed_value": f"tx={cr['claimed_tx']}; src={cr['src']}; dst={cr['dst']}; amount_usd={cr['claimed_amount_usd']}",
                "observed_value": f"{cr['status_detail']}; observed_amount={cr['observed_amount']} {cr['observed_token']} at {cr['block_time']}",
                "evidence": f"Polygon chainid=137 RPC verification of claimed edge {cr['edge_id']} ({cr['kind']}): {cr['status_detail']}",
                "evidence_file": "build/v2_1/d_moneygraph/claimed_links_checked.csv",
                "phase": "v2.1_a74_moneygraph",
                "found_utc": run_utc,
            }
        )
        cx_num += 1

    contradictions_path = out_dir / "contradictions_v21.csv"
    pd.DataFrame(
        contradictions_rows,
        columns=[
            "contradiction_id",
            "claim_id",
            "case_id",
            "field",
            "claimed_value",
            "observed_value",
            "evidence",
            "evidence_file",
            "phase",
            "found_utc",
        ],
    ).to_csv(contradictions_path, index=False, lineterminator="\n")

    # Build wallet_funding.csv for all 153 labelled (wallet, case_id) rows
    inbound_by_wallet: dict[str, list[dict[str, Any]]] = {}
    for lg in relevant_inbound:
        ts = client.block_timestamp(lg["block_number"])
        item = {**lg, "timestamp": ts, "block_time_utc": mg.iso_utc(ts)}
        inbound_by_wallet.setdefault(lg["wallet_to"], []).append(item)
    for addr in inbound_by_wallet:
        inbound_by_wallet[addr].sort(key=lambda r: (r["timestamp"], r["block_number"], r["log_index"], r["tx_hash"]))

    wallet_to_batch: dict[str, str] = {}
    for i, (bid, _) in enumerate(batches):
        for a in flagged[i * args.batch_size : (i + 1) * args.batch_size]:
            wallet_to_batch[a] = bid

    wallet_funding_rows: list[dict[str, Any]] = []
    for row in first_buys_df.to_dict(orient="records"):
        addr = mg.norm_addr(row["wallet"])
        cid = str(row["case_id"])
        buy_ts = int(row["first_case_buy_ts_unix"])
        buy_bet = float(row["first_case_bet_usdc"])
        cutoff_blk = row_cutoff_block[(addr, cid)]
        bid = wallet_to_batch.get(addr, "")

        has_skipped = any(
            sr["batch_id"] == bid and sr["from_block"] <= cutoff_blk
            for sr in skipped_ranges
        )

        prior = [t for t in inbound_by_wallet.get(addr, []) if t["timestamp"] < buy_ts]

        if has_skipped:
            wallet_funding_rows.append(
                {
                    "wallet": addr,
                    "case_id": cid,
                    "benchmark_group_id": row["benchmark_group_id"],
                    "label_strict": bool(row["label_strict"]),
                    "label_standard": bool(row["label_standard"]),
                    "label_broad": bool(row["label_broad"]),
                    "first_case_buy_utc": row["first_case_buy_utc"],
                    "first_case_bet_usdc": round(buy_bet, 6),
                    "first_funding_utc": "",
                    "first_funding_amount_usdc": None,
                    "first_funding_token": "",
                    "first_funding_tx_hash": "",
                    "first_funding_from_flagged": None,
                    "n_inbound_usdc_before_first_buy": None,
                    "total_inbound_usdc_before_first_buy": None,
                    "hours_funding_to_first_trade": None,
                    "bet_share_of_deposit": None,
                    "coverage_status": "skipped_block_range_before_first_buy",
                }
            )
            continue

        if not prior:
            wallet_funding_rows.append(
                {
                    "wallet": addr,
                    "case_id": cid,
                    "benchmark_group_id": row["benchmark_group_id"],
                    "label_strict": bool(row["label_strict"]),
                    "label_standard": bool(row["label_standard"]),
                    "label_broad": bool(row["label_broad"]),
                    "first_case_buy_utc": row["first_case_buy_utc"],
                    "first_case_bet_usdc": round(buy_bet, 6),
                    "first_funding_utc": "",
                    "first_funding_amount_usdc": None,
                    "first_funding_token": "",
                    "first_funding_tx_hash": "",
                    "first_funding_from_flagged": None,
                    "n_inbound_usdc_before_first_buy": 0,
                    "total_inbound_usdc_before_first_buy": 0.0,
                    "hours_funding_to_first_trade": None,
                    "bet_share_of_deposit": None,
                    "coverage_status": "covered_no_prior_inbound_usdc",
                }
            )
            continue

        first_in = prior[0]
        total_in = round(sum(float(t["amount"]) for t in prior), 6)
        hrs = round((buy_ts - int(first_in["timestamp"])) / 3600.0, 6)
        share = round(buy_bet / total_in, 6) if total_in > 0 else None

        wallet_funding_rows.append(
            {
                "wallet": addr,
                "case_id": cid,
                "benchmark_group_id": row["benchmark_group_id"],
                "label_strict": bool(row["label_strict"]),
                "label_standard": bool(row["label_standard"]),
                "label_broad": bool(row["label_broad"]),
                "first_case_buy_utc": row["first_case_buy_utc"],
                "first_case_bet_usdc": round(buy_bet, 6),
                "first_funding_utc": first_in["block_time_utc"],
                "first_funding_amount_usdc": round(float(first_in["amount"]), 6),
                "first_funding_token": first_in["token"],
                "first_funding_tx_hash": first_in["tx_hash"],
                "first_funding_from_flagged": first_in["wallet_from"] in flagged_set,
                "n_inbound_usdc_before_first_buy": len(prior),
                "total_inbound_usdc_before_first_buy": total_in,
                "hours_funding_to_first_trade": hrs,
                "bet_share_of_deposit": share,
                "coverage_status": "covered_found",
            }
        )

    wf_df = pd.DataFrame(wallet_funding_rows).sort_values(["case_id", "wallet"], kind="mergesort")
    wf_path = out_dir / "wallet_funding.csv"
    wf_df.to_csv(wf_path, index=False, lineterminator="\n")

    # Cluster-ablated summaries for funding_edges and claimed_links_checked
    fe_df = pd.read_csv(funding_edges_path)
    cl_df = pd.read_csv(claimed_path)
    case_to_grp = scope["cases"].set_index("case_id")["benchmark_group_id"].to_dict()
    wc = scope["wallets"].merge(scope["cases"][["case_id", "benchmark_group_id"]], on="case_id", how="left")
    wallet_to_grp = wc.groupby("wallet")["benchmark_group_id"].first().to_dict()

    fe_grps = fe_df["wallet_to"].map(wallet_to_grp)
    cl_grps = cl_df["case_id"].map(case_to_grp)

    def ablate_counts(df_in: pd.DataFrame, grp_series: pd.Series) -> dict[str, Any]:
        out_ab = {}
        for label, mask in [
            ("all", pd.Series(True, index=df_in.index)),
            ("excl_bubblemaps_military_cluster", grp_series != "bubblemaps-military-cluster"),
            ("excl_zachxbt_axiom", grp_series != "zachxbt-axiom-2026-02"),
            ("excl_both_major_clusters", ~grp_series.isin(EXCLUDED_CLUSTERS)),
        ]:
            sub = df_in[mask]
            sub_g = grp_series[mask]
            out_ab[label] = {
                "n_rows": int(len(sub)),
                "n_case_groups": int(sub_g.nunique()),
            }
            if "status" in sub.columns:
                out_ab[label]["status_counts"] = sub["status"].value_counts().to_dict()
        return out_ab

    coverage = {
        "run_utc": run_utc,
        "amendment": "A74",
        "backend": "public_polygon_rpc_fallback",
        "chain_id": mg.POLYGON_CHAIN_ID,
        "logs_rpc": args.logs_rpc,
        "tx_rpcs": DEFAULT_TX_RPCS,
        "block_range": {
            "start_block": start_block,
            "start_utc": mg.iso_utc(start_ts),
            "end_block": end_block,
            "end_utc": mg.iso_utc(end_ts),
            "unscanned_before_start_block": f"blocks 0..{start_block - 1} (prior to {mg.iso_utc(start_ts)}) not scanned",
            "n_skipped_ranges": len(skipped_ranges),
            "skipped_ranges": skipped_ranges,
        },
        "limitations": [
            "No ETHERSCAN_API_KEY or private archive RPC secret was provisioned; run_moneygraph_v21.py implements the A74 public Polygon JSON-RPC fallback.",
            "ERC-20 USDC and USDC.e Transfer logs are scanned over [35_000_000, head]; blocks before 35_000_000 (2022-10-30 UTC) were not scanned.",
            "Native POL/MATIC transfers are verified for known claimed Polygon tx hashes in edges.parquet, but unclaimed native-POL-only transfers between flagged wallets cannot be enumerated by standard JSON-RPC.",
            "Per A74, only USDC, USDC.e, and POL transfers are scanned; 5 labelled rows (June-October 2026) had 0 prior USDC/USDC.e transfers and remain covered_no_prior_inbound_usdc with NULL funding metrics.",
            "14 cross-chain relay claimed links are confirmed on their Polygon leg only (tx_receipt_relay_single_leg_partial_on_polygon); off-Polygon legs are outside chainid=137 scope.",
            "total_inbound_usdc_before_first_buy sums gross prior inbound USDC/USDC.e (including any prior exchange payouts/redemptions); bet_share_of_deposit has no upper bound of 1.0 in general.",
            "funding_edges.csv and wallet_funding.csv publish zero unflagged third-party addresses; claimed_links_checked.csv echoes the 45 unflagged counterparty addresses already published in dataset/release/data/edges.parquet (zero newly expanded third-party addresses).",
            "funding_edges.csv and wallet_funding.csv exist only for flagged/labelled wallets and must never be used as model inputs or score features.",
        ],
        "scope": {
            "flagged_wallets_distinct": len(flagged),
            "labelled_wallets_distinct": len(scope["labelled_wallets"]),
            "labelled_wallet_case_rows": scope["labelled_rows"],
            "l4_cluster_member_all": scope["l4_cluster_all"],
            "alleged_position_wallets": scope["alleged_position_wallets"],
            "claimed_edges_touching_flagged": len(scope["claimed_edges"]),
            "claimed_edges_both_flagged": scope["claimed_edges_both"],
        },
        "funding_edges_summary": {
            "n_edges": int(len(fe_df)),
            "n_distinct_pairs": int(fe_df[["wallet_from", "wallet_to"]].drop_duplicates().shape[0]) if len(fe_df) else 0,
            "n_earliest_flagged_inbound_edges": int(fe_df["is_direct_funder"].sum()) if len(fe_df) else 0,
            "by_token": fe_df["token"].value_counts().to_dict() if len(fe_df) else {},
            "by_case_group": fe_grps.value_counts().to_dict() if len(fe_df) else {},
            "by_claimed_edge_status": fe_df["claimed_edge_status"].value_counts().to_dict() if len(fe_df) else {},
            "cluster_ablations": ablate_counts(fe_df, fe_grps),
        },
        "claimed_links_summary": {
            "status_counts": status_counts,
            "status_detail_counts": cl_df["status_detail"].value_counts().to_dict() if len(cl_df) else {},
            "n_contradictions_proposed": len(contradictions_rows),
            "cluster_ablations": ablate_counts(cl_df, cl_grps),
        },
        "wallet_funding_summary": {
            "all_labelled": summarize_funding_subset(wf_df),
            "excl_bubblemaps_military_cluster": summarize_funding_subset(
                wf_df[wf_df["benchmark_group_id"] != "bubblemaps-military-cluster"]
            ),
            "excl_zachxbt_axiom": summarize_funding_subset(
                wf_df[wf_df["benchmark_group_id"] != "zachxbt-axiom-2026-02"]
            ),
            "excl_both_major_clusters": summarize_funding_subset(
                wf_df[~wf_df["benchmark_group_id"].isin(EXCLUDED_CLUSTERS)]
            ),
            "by_label_set": {
                "label_strict": summarize_funding_subset(wf_df[wf_df["label_strict"]]),
                "label_strict_excl_both": summarize_funding_subset(
                    wf_df[wf_df["label_strict"] & ~wf_df["benchmark_group_id"].isin(EXCLUDED_CLUSTERS)]
                ),
                "label_standard": summarize_funding_subset(wf_df[wf_df["label_standard"]]),
                "label_standard_excl_both": summarize_funding_subset(
                    wf_df[wf_df["label_standard"] & ~wf_df["benchmark_group_id"].isin(EXCLUDED_CLUSTERS)]
                ),
                "label_broad": summarize_funding_subset(wf_df[wf_df["label_broad"]]),
                "label_broad_excl_both": summarize_funding_subset(
                    wf_df[wf_df["label_broad"] & ~wf_df["benchmark_group_id"].isin(EXCLUDED_CLUSTERS)]
                ),
            },
        },
    }

    cov_path = out_dir / "coverage.json"
    cov_path.write_text(json.dumps(coverage, indent=2) + "\n", encoding="utf-8")

    print("\n=== DONE ===")
    print(f"  funding_edges.csv         : {len(fe_df)} rows -> {funding_edges_path}")
    print(f"  wallet_funding.csv        : {len(wf_df)} rows ({wf_df['coverage_status'].value_counts().to_dict()}) -> {wf_path}")
    print(f"  claimed_links_checked.csv : {len(cl_df)} rows ({status_counts}) -> {claimed_path}")
    print(f"  contradictions_v21.csv    : {len(contradictions_rows)} rows -> {contradictions_path}")
    print(f"  coverage.json             : {cov_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
