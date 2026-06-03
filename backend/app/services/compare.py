from dataclasses import dataclass
from typing import Literal

from app.schemas.actuals import ActualFinancialsDocument
from app.schemas.extraction import FIELD_KEYS, FiscalPeriod, MetricValue, Scale

SCALE_MULTIPLIER: dict[Scale, float] = {
    "ones": 1.0,
    "thousands": 1_000.0,
    "millions": 1_000_000.0,
    "billions": 1_000_000_000.0,
}

MatchStatus = Literal["match", "mismatch", "missing"]


@dataclass
class FieldComparison:
    key: str
    status: MatchStatus


@dataclass
class AccuracySummary:
    matched: int
    compared: int
    percent: int | None


def _to_absolute_usd(value: float | None, scale: Scale) -> float | None:
    if value is None:
        return None
    return value * SCALE_MULTIPLIER[scale]


def metric_absolute(metric: MetricValue) -> float | None:
    if metric.value is None:
        return None
    if metric.unit == "YEAR":
        return float(metric.value)
    return _to_absolute_usd(metric.value, metric.scale)


def values_match(
    extracted: MetricValue,
    actual_value: float | None,
    actual_scale: Scale,
    *,
    tolerance: float = 0.001,
) -> bool | None:
    """True if match, False if mismatch, None if either side missing."""
    if extracted.unit == "YEAR":
        if extracted.value is None or actual_value is None:
            return None
        return int(extracted.value) == int(actual_value)

    ext = _to_absolute_usd(extracted.value, extracted.scale)
    act = _to_absolute_usd(actual_value, actual_scale)
    if ext is None or act is None:
        return None
    if ext == act:
        return True
    denom = max(abs(ext), abs(act), 1.0)
    return abs(ext - act) / denom <= tolerance


def count_fields_found(period: FiscalPeriod) -> int:
    return sum(1 for key in FIELD_KEYS if getattr(period, key).value is not None)


def fields_found_percent(period: FiscalPeriod) -> int:
    return round(count_fields_found(period) / len(FIELD_KEYS) * 100)


def compare_period_to_actuals(
    period: FiscalPeriod,
    actuals: ActualFinancialsDocument,
) -> list[FieldComparison]:
    rows: list[FieldComparison] = []
    for key in FIELD_KEYS:
        extracted: MetricValue = getattr(period, key)
        actual_value: float | None = getattr(actuals, key)
        result = values_match(extracted, actual_value, actuals.scale)
        if result is None:
            status: MatchStatus = "missing"
        elif result:
            status = "match"
        else:
            status = "mismatch"
        rows.append(FieldComparison(key=key, status=status))
    return rows


def accuracy_summary(rows: list[FieldComparison]) -> AccuracySummary:
    compared = [r for r in rows if r.status != "missing"]
    matched = sum(1 for r in compared if r.status == "match")
    n = len(compared)
    return AccuracySummary(
        matched=matched,
        compared=n,
        percent=round(matched / n * 100) if n else None,
    )
