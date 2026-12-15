"""Configuration, constants, category mappings, and Polygon address tags for PMIT v3."""

from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
V2_DATA_DIR = REPO_ROOT / "dataset" / "release" / "data"
V3_ROOT = REPO_ROOT / "dataset" / "v3"
V3_DATA_DIR = V3_ROOT / "data"
V3_FILLS_DIR = V3_DATA_DIR / "fills"
V3_L2_DIR = V3_DATA_DIR / "l2_snapshots"
V3_BENCH_DIR = V3_ROOT / "benchmarks"
V3_CACHE_DIR = REPO_ROOT / "dataset" / "build" / "v3" / "_cache"
NAME_HASHES_PATH = REPO_ROOT / "dataset" / "tests" / "name_hashes.txt"

GAMMA_API = "https://gamma-api.polymarket.com"
DATA_API_V2 = "https://data-api.polymarket.com/v2"
CLOB_WS_URL = "wss://ws-subscriptions-clob.polymarket.com/ws/market"
ETHERSCAN_V2_API = "https://api.etherscan.io/v2/api"
KALSHI_API = "https://api.elections.kalshi.com/trade-api/v2"
USER_AGENT = "pmit-v3/1.0 (public academic dataset build)"

# Fixed chronological split cutoffs (by event_group_id latest t_news_utc)
# Aligned with insider_predict/quant_research locked holdout >= 2026-09-01.
TRAIN_END_UTC = datetime(2026, 5, 1, 0, 0, 0, tzinfo=timezone.utc)
VAL_END_UTC = datetime(2026, 9, 1, 0, 0, 0, tzinfo=timezone.utc)
TRAIN_END_UNIX = int(TRAIN_END_UTC.timestamp())
VAL_END_UNIX = int(VAL_END_UTC.timestamp())

# Polymarket Gamma tag IDs for insider-prone + control categories
GAMMA_TAG_IDS = {
    "geopolitics": 100265,
    "politics": 2,
    "elections": 144,
    "economics": 100328,
    "corporate": 1096,
    "tech": 1401,
    "regulatory": 757,
    "legal": 405,
    "awards": 18,
    "crypto": 21,
    "sports": 1,
    "weather": 84,
}

INSIDER_PRONE_CATEGORIES = (
    "geopolitics",
    "politics",
    "elections",
    "corporate",
    "regulatory",
    "economics",
    "tech",
    "legal",
)

# Normalize v2 category names into canonical v3 categories
V2_CATEGORY_MAP = {
    "military_geopolitics": "geopolitics",
    "political_election": "elections",
    "political_decision": "politics",
    "corporate_disclosure": "corporate",
    "regulatory_decision": "regulatory",
    "investigation_leak": "legal",
    "award_leak": "awards",
    "weather_science": "weather",
    "sports_adjacent": "sports",
    "sports": "sports",
    "crypto": "crypto",
    "celebrity": "entertainment",
    "entertainment": "entertainment",
    "resolution_dispute": "other",
    "aggregate": "other",
    "multi": "other",
    "other": "other",
}

# Polygon PoS USDC token contracts (chainid=137)
POLYGON_USDC_NATIVE = "0x3c499c542cef5e3811e1192ce70d8cc03d5c3359"
POLYGON_USDC_BRIDGED = "0x2791bca1f2de4661ed88a30c99a7a9449aa84174"
POLYGON_USDC_TOKENS = (POLYGON_USDC_NATIVE, POLYGON_USDC_BRIDGED)

# Curated Polygon PoS exchange, bridge, and Polymarket protocol address tags (lowercase)
KNOWN_POLYGON_TAGS: dict[str, tuple[str, str]] = {
    # Polymarket core contracts
    "0x4bfb41d5b3570defd03c39a9a4d8de6bd8b8982e": ("polymarket_ctf_exchange", "polymarket_contract"),
    "0xc5d563a36ae78145c45a50134d48a1215220f80a": ("polymarket_negrisk_ctf_exchange", "polymarket_contract"),
    "0xd91e80cf2e7be2e162c6513ced06f1dd0da35296": ("polymarket_negrisk_adapter", "polymarket_contract"),
    "0x4d97dcd97ec945f40cf65f87097ace5ea0476045": ("polymarket_conditional_tokens", "polymarket_contract"),
    "0xaacfeea03eb1561c4e67d661e40682bd20e3541b": ("polymarket_proxy_factory", "polymarket_contract"),
    "0xe3f18acc55091e2c48d883fc8c8413319d4ab7b0": ("polymarket_relayer", "polymarket_contract"),
    # Major centralized exchanges on Polygon PoS
    "0xf977814e90da44bfa03b6295a0616a897441acec": ("binance_hot_8", "exchange"),
    "0xe7804c37c13166ff0b37f5ae0bb07a3aebb6e245": ("binance_hot_polygon", "exchange"),
    "0x28c6c06298d514db089934071355e5743bf21d60": ("binance_14", "exchange"),
    "0xba12222222228d8ba445958a75a0704d566bf2c8": ("balancer_vault", "dex"),
    "0xa9d1e08c7793af67e9d92fe308d5697fb81d3e43": ("coinbase_10", "exchange"),
    "0x503828976d22510aad0201ac7ec88293211d23da": ("coinbase_2", "exchange"),
    "0xddfabcdc4d8ffc6d5beaf154f18b778f892a0740": ("coinbase_3", "exchange"),
    "0x71660c4005ba85c37ccec55d0c4493e66fe775d3": ("coinbase_1", "exchange"),
    "0xb5d85cbf7cb3ee0d56b3bb207d5fc4b82f43f511": ("coinbase_5", "exchange"),
    "0xeb2629a2734e272bcc07bda959863f316f4bd4cf": ("coinbase_6", "exchange"),
    "0x6cc5f688a315f3dc28a7781717a9a798a59fda7b": ("okx_hot", "exchange"),
    "0x98ec059dc3adfbdd63429454aeb0c990fba4a128": ("okx_polygon", "exchange"),
    "0x2910543af39aba0cd09dbb2d50200b3e800a63d2": ("kraken_hot", "exchange"),
    "0x267be1c1d684f78cb4f6a176c4911b741e4ffdc0": ("kraken_4", "exchange"),
    "0xf89d7b9c864f589bbf53a82105107622b35eaa40": ("bybit_hot", "exchange"),
    "0x6262998ced04146fa42253a5c0af90ca02dfd2a3": ("crypto_com_hot", "exchange"),
    "0xd6216fc19db775df9774a6e33526131da7d19a2c": ("kucoin_hot", "exchange"),
    "0x1ab4973a48dc892cd9971ece8e01dcc7688f8f23": ("bitget_hot", "exchange"),
    "0x0d0707963952f2fba59dd06f2b425ace40b492fe": ("gate_io_hot", "exchange"),
    "0x75e89d5979e4f6fba9f97c104c2f0afb3f1dcb88": ("mexc_hot", "exchange"),
    # Bridges & relays on Polygon PoS
    "0x40ec5b33f54e0e8a33a975908c5ba1c14e5bbbdf": ("polygon_pos_erc20_bridge", "bridge"),
    "0xa0c68c638235ee32657e8f720a23cec1bfc77c77": ("polygon_pos_root_chain", "bridge"),
    "0x9295ee1d8c5b022be115a2ad3c30c72e34e7f096": ("across_v3_spoke_pool", "bridge"),
    "0x69b5c72837769ef1e7c164abc6515dcff217f920": ("across_v2_spoke_pool", "bridge"),
    "0x45a01e4e04f14f7a4a6702c74187c5f6222033cd": ("stargate_router", "bridge"),
    "0xa5f565650890fba1824ee0f21ebbbf660a179934": ("relay_depository", "bridge"),
    "0xf70da97812cb96acdf810712aa562db8dfa3dbef": ("relay_solver", "bridge"),
    "0x25d85e17dd9e544f6e9f8d44f99602dbef5a93d6": ("hop_usdc_bridge", "bridge"),
    "0x0000000000000000000000000000000000000000": ("null_mint_burn", "bridge"),
    "0x1231deb6f5749ef6ce6943a275a1d3e7486f4eae": ("lifi_diamond", "bridge"),
    "0x3a23f943181408eac424116af7b7790c94cb97a5": ("socket_gateway", "bridge"),
    "0x1111111254eeb25477b68fb85ed929f73a960582": ("1inch_v5_router", "dex"),
    "0x111111125421ca6dc452d289314280a0f8842a65": ("1inch_v6_router", "dex"),
    "0x68b3465833fb72a70ecdf485e0e4c7bd8665fc45": ("uniswap_v3_router", "dex"),
    "0xa5e0829caced8ffdd4de3c43696c57f7d7a678ff": ("quickswap_router", "dex"),
}

# Volume bands (USD) for control matching
VOLUME_BANDS = [
    (0, 25_000, "10k_25k"),
    (25_000, 100_000, "25k_100k"),
    (100_000, 500_000, "100k_500k"),
    (500_000, 2_000_000, "500k_2m"),
    (2_000_000, float("inf"), "2m_plus"),
]

# Time-to-resolution bands (days) for control matching
DURATION_BANDS = [
    (0, 7, "0_7d"),
    (7, 30, "7_30d"),
    (30, 90, "30_90d"),
    (90, 365, "90_365d"),
    (365, float("inf"), "365d_plus"),
]


def volume_band(vol: float | None) -> str:
    if vol is None or vol != vol:
        return "unknown"
    for lo, hi, label in VOLUME_BANDS:
        if lo <= vol < hi:
            return label
    return "2m_plus"


def duration_band(days: float | None) -> str:
    if days is None or days != days or days < 0:
        return "unknown"
    for lo, hi, label in DURATION_BANDS:
        if lo <= days < hi:
            return label
    return "365d_plus"


def tag_address(addr: str) -> tuple[str, str]:
    a = (addr or "").lower()
    if a in KNOWN_POLYGON_TAGS:
        return KNOWN_POLYGON_TAGS[a]
    return ("untagged_eoa", "eoa")
