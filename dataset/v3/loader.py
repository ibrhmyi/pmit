"""Cheap-access lazy Parquet loader for PMIT v3.

Never loads the full trade tape into memory: reads partitioned Parquet files
on demand by month and/or condition_id with PyArrow predicate pushdown, and
guards the locked holdout split against accidental tuning.
"""

from __future__ import annotations

from pathlib import Path
from typing import Iterator, Sequence

import pandas as pd
import pyarrow.dataset as ds
import pyarrow.parquet as pq

DEFAULT_DATA_DIR = Path(__file__).resolve().parent / "data"


class HoldoutAccessError(PermissionError):
    """Raised when attempting to read the locked holdout split without explicit opt-in."""


class PMITv3Loader:
    """Memory-safe, point-in-time loader for PMIT v3 Parquet tables."""

    def __init__(self, data_dir: str | Path | None = None, *, allow_holdout: bool = False):
        self.data_dir = Path(data_dir) if data_dir is not None else DEFAULT_DATA_DIR
        self.allow_holdout = allow_holdout

    def _check_split(self, split: str | None) -> None:
        if split == "holdout" and not self.allow_holdout:
            raise HoldoutAccessError(
                "Locked holdout split cannot be loaded with allow_holdout=False. "
                "Do not tune models on holdout."
            )

    def load_events(
        self,
        *,
        split: str | None = None,
        tiers: Sequence[str] | None = None,
        categories: Sequence[str] | None = None,
        venue: str | None = None,
        columns: Sequence[str] | None = None,
    ) -> pd.DataFrame:
        """Load events.parquet with optional split, tier, category, and venue pushdown."""
        self._check_split(split)
        path = self.data_dir / "events.parquet"
        filters = []
        if split is not None:
            filters.append(("split", "==", split))
        elif not self.allow_holdout:
            filters.append(("split", "!=", "holdout"))
        if tiers is not None:
            filters.append(("label_tier", "in", list(tiers)))
        if categories is not None:
            filters.append(("category", "in", list(categories)))
        if venue is not None:
            filters.append(("venue", "==", venue))
        return pd.read_parquet(path, columns=list(columns) if columns else None, filters=filters or None)

    def load_controls(
        self,
        *,
        event_ids: Sequence[str] | None = None,
        categories: Sequence[str] | None = None,
        columns: Sequence[str] | None = None,
    ) -> pd.DataFrame:
        filters = []
        if event_ids is not None:
            filters.append(("event_id", "in", list(event_ids)))
        if categories is not None:
            filters.append(("category", "in", list(categories)))
        return pd.read_parquet(
            self.data_dir / "controls.parquet",
            columns=list(columns) if columns else None,
            filters=filters or None,
        )

    def load_placebo_timestamps(
        self,
        *,
        event_ids: Sequence[str] | None = None,
        columns: Sequence[str] | None = None,
    ) -> pd.DataFrame:
        filters = [("event_id", "in", list(event_ids))] if event_ids is not None else None
        return pd.read_parquet(
            self.data_dir / "placebo_timestamps.parquet",
            columns=list(columns) if columns else None,
            filters=filters,
        )

    def load_splits(self) -> pd.DataFrame:
        return pd.read_parquet(self.data_dir / "splits.parquet")

    def list_fill_months(self) -> list[str]:
        fills_dir = self.data_dir / "fills"
        if not fills_dir.exists():
            return []
        return sorted(
            p.name.split("=", 1)[1]
            for p in fills_dir.iterdir()
            if p.is_dir() and p.name.startswith("month=")
        )

    def list_fill_markets(self, month: str | None = None) -> list[str]:
        fills_dir = self.data_dir / "fills"
        if not fills_dir.exists():
            return []
        pattern = f"month={month}/condition=*.parquet" if month else "month=*/condition=*.parquet"
        markets = set()
        for p in fills_dir.glob(pattern):
            stem = p.stem
            if stem.startswith("condition="):
                markets.add(stem.split("=", 1)[1])
        return sorted(markets)

    def load_market_fills(
        self,
        condition_id: str,
        *,
        as_of_timestamp: int | None = None,
        exclude_wash: bool = False,
        columns: Sequence[str] | None = None,
    ) -> pd.DataFrame:
        """Load fills for a single market without scanning other markets.

        If `as_of_timestamp` is given, enforces strict point-in-time filtering
        (`block_timestamp < as_of_timestamp`).
        """
        cid = condition_id.lower()
        fills_dir = self.data_dir / "fills"
        files = sorted(fills_dir.glob(f"month=*/condition={cid}.parquet"))
        if not files:
            return pd.DataFrame()
        filters = []
        if as_of_timestamp is not None:
            filters.append(("block_timestamp", "<", int(as_of_timestamp)))
        if exclude_wash:
            filters.append(("is_wash_flagged", "==", False))
            filters.append(("is_self_trade", "==", False))
        frames = [
            pd.read_parquet(f, columns=list(columns) if columns else None, filters=filters or None)
            for f in files
        ]
        df = pd.concat(frames, ignore_index=True)
        if not df.empty and "block_timestamp" in df.columns:
            df = df.sort_values("block_timestamp", kind="mergesort").reset_index(drop=True)
        return df

    def iter_fills_by_month(
        self,
        months: Sequence[str] | None = None,
        *,
        condition_ids: Sequence[str] | None = None,
        as_of_timestamp: int | None = None,
        columns: Sequence[str] | None = None,
    ) -> Iterator[tuple[str, pd.DataFrame]]:
        """Stream fills one month partition at a time without loading the full tape."""
        target_months = list(months) if months is not None else self.list_fill_months()
        cid_set = {c.lower() for c in condition_ids} if condition_ids is not None else None
        for m in target_months:
            mdir = self.data_dir / "fills" / f"month={m}"
            if not mdir.exists():
                continue
            files = sorted(mdir.glob("condition=*.parquet"))
            if cid_set is not None:
                files = [f for f in files if f.stem.split("=", 1)[1] in cid_set]
            if not files:
                continue
            dataset = ds.dataset(files, format="parquet")
            filt = (ds.field("block_timestamp") < int(as_of_timestamp)) if as_of_timestamp is not None else None
            table = dataset.to_table(columns=list(columns) if columns else None, filter=filt)
            yield m, table.to_pandas()

    def load_wallet_funding(
        self,
        *,
        wallets: Sequence[str] | None = None,
        as_of_timestamp: int | None = None,
        columns: Sequence[str] | None = None,
    ) -> pd.DataFrame:
        filters = []
        if wallets is not None:
            filters.append(("wallet", "in", [w.lower() for w in wallets]))
        if as_of_timestamp is not None:
            filters.append(("block_timestamp", "<", int(as_of_timestamp)))
        return pd.read_parquet(
            self.data_dir / "wallet_funding.parquet",
            columns=list(columns) if columns else None,
            filters=filters or None,
        )

    def load_wallet_first_tx(self, *, wallets: Sequence[str] | None = None) -> pd.DataFrame:
        filters = [("wallet", "in", [w.lower() for w in wallets])] if wallets is not None else None
        return pd.read_parquet(self.data_dir / "wallet_first_tx.parquet", filters=filters)

    def load_wallet_clusters(
        self,
        *,
        wallets: Sequence[str] | None = None,
        as_of_timestamp: int | None = None,
    ) -> pd.DataFrame:
        filters = []
        if wallets is not None:
            filters.append(("wallet", "in", [w.lower() for w in wallets]))
        if as_of_timestamp is not None:
            filters.append(("first_link_timestamp", "<", int(as_of_timestamp)))
        return pd.read_parquet(self.data_dir / "wallet_clusters.parquet", filters=filters or None)

    def load_wallet_history(
        self,
        *,
        condition_id: str | None = None,
        wallets: Sequence[str] | None = None,
    ) -> pd.DataFrame:
        filters = []
        if condition_id is not None:
            filters.append(("condition_id", "==", condition_id.lower()))
        if wallets is not None:
            filters.append(("wallet", "in", [w.lower() for w in wallets]))
        return pd.read_parquet(self.data_dir / "wallet_history_pit.parquet", filters=filters or None)

    def load_metadata_history(
        self,
        *,
        condition_id: str | None = None,
        as_of_timestamp: int | None = None,
    ) -> pd.DataFrame:
        filters = []
        if condition_id is not None:
            filters.append(("condition_id", "==", condition_id.lower()))
        if as_of_timestamp is not None:
            filters.append(("version_live_at_unix", "<=", int(as_of_timestamp)))
        return pd.read_parquet(self.data_dir / "metadata_history.parquet", filters=filters or None)

    def load_kalshi_events(self, *, split: str | None = None) -> pd.DataFrame:
        self._check_split(split)
        filters = [("split", "==", split)] if split else ([("split", "!=", "holdout")] if not self.allow_holdout else None)
        return pd.read_parquet(self.data_dir / "kalshi_events.parquet", filters=filters)

    def load_kalshi_minutes(self, *, ticker: str | None = None) -> pd.DataFrame:
        filters = [("ticker", "==", ticker)] if ticker else None
        return pd.read_parquet(self.data_dir / "kalshi_market_minutes.parquet", filters=filters)

    def load_l2_snapshots(self, *, category: str | None = None) -> pd.DataFrame:
        l2_dir = self.data_dir / "l2_snapshots"
        if not l2_dir.exists():
            return pd.DataFrame()
        pattern = f"date=*/category={category}.parquet" if category else "date=*/category=*.parquet"
        files = sorted(l2_dir.glob(pattern))
        if not files:
            return pd.DataFrame()
        return pd.concat([pq.read_table(f).to_pandas() for f in files], ignore_index=True)
