"""Polars-powered incident timeline and telemetry analytics."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import polars as pl


@dataclass(frozen=True)
class IncidentKPIs:
    """UTC duration metrics computed from incident timestamps."""

    impact_min: float | None = None
    total_duration_min: float | None = None
    ttd_min: float | None = None
    ttm_min: float | None = None
    ttr_min: float | None = None


@dataclass(frozen=True)
class ServiceTelemetrySummary:
    """Per-service aggregated telemetry metrics computed via polars."""

    service: str
    samples: int
    total_requests: int
    total_errors: int
    error_rate_pct: float
    p50_latency_ms: float | None
    p95_latency_ms: float | None
    p99_latency_ms: float | None
    peak_error_rate_pct: float
    peak_error_at: str | None


@dataclass(frozen=True)
class TelemetrySummary:
    """Overall and per-service telemetry aggregation."""

    total_samples: int
    total_requests: int
    total_errors: int
    overall_error_rate_pct: float
    peak_error_rate_pct: float
    peak_error_at: str | None
    p50_latency_ms: float | None
    p95_latency_ms: float | None
    p99_latency_ms: float | None
    by_service: list[ServiceTelemetrySummary] = field(default_factory=list)


@dataclass(frozen=True)
class TimelineEvent:
    """Normalized UTC timeline entry with elapsed offsets."""

    timestamp: str
    actor: str
    category: str
    summary: str
    evidence: str
    audience: str
    delta_from_start_min: float | None = None


def _parse_utc(ts: str | None) -> datetime | None:
    if not ts:
        return None
    cleaned = ts.strip()
    if cleaned.endswith("Z"):
        cleaned = cleaned[:-1] + "+00:00"
    dt = datetime.fromisoformat(cleaned)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _diff_minutes(start: datetime | None, end: datetime | None) -> float | None:
    if start is None or end is None:
        return None
    return round((end - start).total_seconds() / 60.0, 2)


def compute_kpis(incident: dict[str, Any]) -> IncidentKPIs:
    """Compute impact (start to mitigation), total duration (start to resolution), TTD, TTM, and TTR."""
    started = _parse_utc(incident.get("started_at"))
    detected = _parse_utc(incident.get("detected_at"))
    mitigated = _parse_utc(incident.get("mitigated_at"))
    resolved = _parse_utc(incident.get("resolved_at"))
    return IncidentKPIs(
        impact_min=_diff_minutes(started, mitigated),
        total_duration_min=_diff_minutes(started, resolved or mitigated),
        ttd_min=_diff_minutes(started, detected),
        ttm_min=_diff_minutes(detected or started, mitigated),
        ttr_min=_diff_minutes(detected or started, resolved),
    )


def _read_table(path: Path) -> pl.DataFrame:
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return pl.read_csv(path)
    if suffix == ".parquet":
        return pl.read_parquet(path)
    if suffix in {".json", ".ndjson", ".jsonl"}:
        if suffix in {".ndjson", ".jsonl"}:
            return pl.read_ndjson(path)
        return pl.read_json(path)
    raise ValueError(f"Unsupported table format: {path.suffix} (expected .csv, .json, .ndjson, or .parquet)")


def load_timeline(path: Path, incident_started_at: str | None = None) -> list[TimelineEvent]:
    """Load, sort, and compute UTC elapsed minutes for a timeline file using polars."""
    df = _read_table(path)
    if df.is_empty():
        return []

    required = {"timestamp", "summary"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Timeline file {path} missing required columns: {sorted(missing)}")

    # Parse ISO-8601 timestamps in polars and sort chronologically
    df = df.with_columns(
        pl.col("timestamp").cast(pl.String).str.to_datetime(time_zone="UTC", strict=False).alias("_ts_utc")
    ).sort("_ts_utc")

    start_dt = _parse_utc(incident_started_at)
    events: list[TimelineEvent] = []
    for row in df.iter_rows(named=True):
        ts_val = row.get("_ts_utc")
        ts_str = ts_val.strftime("%Y-%m-%dT%H:%M:%SZ") if isinstance(ts_val, datetime) else str(row["timestamp"])
        delta = _diff_minutes(start_dt, ts_val) if (start_dt and isinstance(ts_val, datetime)) else None
        events.append(
            TimelineEvent(
                timestamp=ts_str,
                actor=str(row.get("actor") or "system"),
                category=str(row.get("category") or "event"),
                summary=str(row["summary"]),
                evidence=str(row.get("evidence") or ""),
                # Unmarked rows stay internal: a client must only see what someone chose to show.
                audience=str(row.get("audience") or "internal").lower(),
                delta_from_start_min=delta,
            )
        )
    return events


def error_rate_series(path: Path, service: str) -> tuple[list[str], list[float]]:
    """Error rate (%) over time for one service, ready to chart."""
    df = _read_table(path)
    needed = {"timestamp", "requests", "errors"}
    if not needed <= set(df.columns):
        return [], []
    if "service" in df.columns:
        df = df.filter(pl.col("service") == service)
    df = (
        df.group_by("timestamp")
        .agg(pl.col("requests").sum(), pl.col("errors").sum())
        .filter(pl.col("requests") > 0)
        .sort("timestamp")
    )
    rates = (df["errors"] / df["requests"] * 100).round(2).to_list()
    return [str(t) for t in df["timestamp"].to_list()], rates


def analyze_telemetry(path: Path) -> TelemetrySummary:
    """Aggregate incident telemetry (requests, errors, latency percentiles) using polars."""
    df = _read_table(path)
    if df.is_empty():
        return TelemetrySummary(
            total_samples=0,
            total_requests=0,
            total_errors=0,
            overall_error_rate_pct=0.0,
            peak_error_rate_pct=0.0,
            peak_error_at=None,
            p50_latency_ms=None,
            p95_latency_ms=None,
            p99_latency_ms=None,
            by_service=[],
        )

    cols = set(df.columns)
    if "service" not in cols:
        df = df.with_columns(pl.lit("default").alias("service"))
    if "requests" not in cols:
        df = df.with_columns(pl.lit(1).alias("requests"))
    if "errors" not in cols:
        df = df.with_columns(pl.lit(0).alias("errors"))

    has_latency = "latency_ms" in cols
    has_ts = "timestamp" in cols

    enriched = df.with_columns(
        pl.col("requests").cast(pl.Int64).fill_null(0),
        pl.col("errors").cast(pl.Int64).fill_null(0),
        pl.when(pl.col("requests").cast(pl.Float64) > 0)
        .then((pl.col("errors").cast(pl.Float64) / pl.col("requests").cast(pl.Float64)) * 100.0)
        .otherwise(0.0)
        .alias("_err_rate_pct"),
    )

    total_samples = enriched.height
    total_requests = int(enriched["requests"].sum())
    total_errors = int(enriched["errors"].sum())
    overall_error_rate_pct = round((total_errors / total_requests) * 100.0, 3) if total_requests > 0 else 0.0

    peak_row = enriched.sort("_err_rate_pct", descending=True).row(0, named=True)
    peak_error_rate_pct = round(float(peak_row["_err_rate_pct"]), 3)
    peak_error_at = str(peak_row["timestamp"]) if has_ts and peak_row.get("timestamp") is not None else None

    p50 = round(float(enriched["latency_ms"].quantile(0.50)), 2) if has_latency else None
    p95 = round(float(enriched["latency_ms"].quantile(0.95)), 2) if has_latency else None
    p99 = round(float(enriched["latency_ms"].quantile(0.99)), 2) if has_latency else None

    agg_exprs: list[pl.Expr] = [
        pl.len().alias("samples"),
        pl.col("requests").sum().alias("total_requests"),
        pl.col("errors").sum().alias("total_errors"),
        pl.col("_err_rate_pct").max().alias("peak_error_rate_pct"),
    ]
    if has_latency:
        agg_exprs.extend(
            [
                pl.col("latency_ms").quantile(0.50).alias("p50_latency_ms"),
                pl.col("latency_ms").quantile(0.95).alias("p95_latency_ms"),
                pl.col("latency_ms").quantile(0.99).alias("p99_latency_ms"),
            ]
        )
    if has_ts:
        agg_exprs.append(
            pl.col("timestamp").sort_by("_err_rate_pct", descending=True).first().alias("peak_error_at")
        )

    grouped = enriched.group_by("service").agg(agg_exprs).sort("total_errors", descending=True)

    by_service: list[ServiceTelemetrySummary] = []
    for row in grouped.iter_rows(named=True):
        req = int(row["total_requests"])
        err = int(row["total_errors"])
        err_rate = round((err / req) * 100.0, 3) if req > 0 else 0.0
        by_service.append(
            ServiceTelemetrySummary(
                service=str(row["service"]),
                samples=int(row["samples"]),
                total_requests=req,
                total_errors=err,
                error_rate_pct=err_rate,
                p50_latency_ms=round(float(row["p50_latency_ms"]), 2) if has_latency and row.get("p50_latency_ms") is not None else None,
                p95_latency_ms=round(float(row["p95_latency_ms"]), 2) if has_latency and row.get("p95_latency_ms") is not None else None,
                p99_latency_ms=round(float(row["p99_latency_ms"]), 2) if has_latency and row.get("p99_latency_ms") is not None else None,
                peak_error_rate_pct=round(float(row["peak_error_rate_pct"]), 3),
                peak_error_at=str(row["peak_error_at"]) if has_ts and row.get("peak_error_at") is not None else None,
            )
        )

    return TelemetrySummary(
        total_samples=total_samples,
        total_requests=total_requests,
        total_errors=total_errors,
        overall_error_rate_pct=overall_error_rate_pct,
        peak_error_rate_pct=peak_error_rate_pct,
        peak_error_at=peak_error_at,
        p50_latency_ms=p50,
        p95_latency_ms=p95,
        p99_latency_ms=p99,
        by_service=by_service,
    )
