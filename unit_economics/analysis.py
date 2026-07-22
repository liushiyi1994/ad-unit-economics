"""Ingestion, validation, joins, and metric calculations."""

from __future__ import annotations

import csv
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Iterable


RETENTION_DAYS = (1, 7, 14, 30)
REQUIRED_COLUMNS = {
    "user_id",
    "campaign",
    "ad_id",
    "pdate",
    "reg_date",
    "monetization_value",
}


@dataclass(frozen=True)
class ActivityRow:
    user_id: str
    campaign_id: str
    ad_id: str
    activity_date: date
    registration_date: date
    revenue: Decimal

    @property
    def age_day(self) -> int:
        return (self.activity_date - self.registration_date).days


@dataclass
class ActivityAggregate:
    revenue: Decimal = Decimal("0")
    active_user_days: int = 0
    users: set[str] = field(default_factory=set)
    active_users_by_age: dict[int, set[str]] = field(
        default_factory=lambda: defaultdict(set)
    )

    def add(self, row: ActivityRow) -> None:
        self.revenue += row.revenue
        self.active_user_days += 1
        self.users.add(row.user_id)
        self.active_users_by_age[row.age_day].add(row.user_id)


def load_activity(path: str | Path) -> list[ActivityRow]:
    """Load and type-check the user-level active-day CSV."""
    rows: list[ActivityRow] = []
    with Path(path).open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        missing = REQUIRED_COLUMNS - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"Activity CSV is missing columns: {sorted(missing)}")

        for line_number, raw in enumerate(reader, start=2):
            try:
                activity_date = date.fromisoformat(raw["pdate"])
                registration_date = date.fromisoformat(raw["reg_date"])
                revenue = Decimal(raw["monetization_value"])
            except (ValueError, InvalidOperation) as exc:
                raise ValueError(f"Invalid activity value on CSV line {line_number}") from exc
            if activity_date < registration_date:
                raise ValueError(f"Activity before registration on CSV line {line_number}")
            if revenue < 0:
                raise ValueError(f"Negative monetization value on CSV line {line_number}")
            rows.append(
                ActivityRow(
                    user_id=raw["user_id"],
                    campaign_id=raw["campaign"],
                    ad_id=raw["ad_id"],
                    activity_date=activity_date,
                    registration_date=registration_date,
                    revenue=revenue,
                )
            )
    if not rows:
        raise ValueError("Activity CSV is empty")
    return rows


def extract_ad_records(campaign_response: dict[str, Any]) -> list[dict[str, Any]]:
    """Flatten campaign/ad API data and reconcile daily totals."""
    if campaign_response.get("code") != 200:
        raise ValueError(f"Campaign API payload code is not 200: {campaign_response.get('code')}")
    campaigns = campaign_response.get("data")
    if not isinstance(campaigns, list) or not campaigns:
        raise ValueError("Campaign API payload has no data records")

    ads: list[dict[str, Any]] = []
    seen_ad_ids: set[str] = set()
    for campaign in campaigns:
        for ad in campaign.get("ads", []):
            ad_id = ad["ad_id"]
            if ad_id in seen_ad_ids:
                raise ValueError(f"Duplicate ad_id in API response: {ad_id}")
            seen_ad_ids.add(ad_id)
            daily_stats = ad.get("daily_stats", [])
            daily_spend = sum((Decimal(str(day["spend"])) for day in daily_stats), Decimal("0"))
            total_spend = Decimal(str(ad["total_spend"]))
            if daily_spend != total_spend:
                raise ValueError(
                    f"Spend mismatch for {ad_id}: total_spend={total_spend}, daily={daily_spend}"
                )
            ads.append(
                {
                    "campaign_id": campaign["campaign_id"],
                    "campaign_name": campaign["campaign_name"],
                    "campaign_status": campaign["status"],
                    "country": campaign["country"],
                    "device_os": campaign["device_os"],
                    "ad_id": ad_id,
                    "ad_name": ad["ad_name"],
                    "ad_status": ad["status"],
                    "spend": total_spend,
                    "installs": sum(int(day["installs"]) for day in daily_stats),
                    "daily_stats": daily_stats,
                }
            )
    if not ads:
        raise ValueError("Campaign API payload contains no ads")
    return ads


def _validate_join(rows: list[ActivityRow], ads: list[dict[str, Any]]) -> dict[str, Any]:
    """Validate key cardinality, cohort counts, and D30 observability."""
    api_by_ad = {ad["ad_id"]: ad for ad in ads}
    csv_ad_ids = {row.ad_id for row in rows}
    if csv_ad_ids != set(api_by_ad):
        raise ValueError(
            f"Ad IDs differ between API and CSV; API-only={sorted(set(api_by_ad)-csv_ad_ids)}, "
            f"CSV-only={sorted(csv_ad_ids-set(api_by_ad))}"
        )

    seen_user_days: set[tuple[str, date]] = set()
    user_dimensions: dict[str, tuple[str, str, date]] = {}
    users_by_ad: dict[str, set[str]] = defaultdict(set)
    cohort_users: dict[tuple[str, date], set[str]] = defaultdict(set)
    for row in rows:
        user_day = (row.user_id, row.activity_date)
        if user_day in seen_user_days:
            raise ValueError(f"Duplicate active user-day: {user_day}")
        seen_user_days.add(user_day)

        dimensions = (row.campaign_id, row.ad_id, row.registration_date)
        if row.user_id in user_dimensions and user_dimensions[row.user_id] != dimensions:
            raise ValueError(f"User attribution changes across rows: {row.user_id}")
        user_dimensions[row.user_id] = dimensions

        ad = api_by_ad[row.ad_id]
        if row.campaign_id != ad["campaign_id"]:
            raise ValueError(
                f"Campaign mismatch for {row.ad_id}: CSV={row.campaign_id}, API={ad['campaign_id']}"
            )
        users_by_ad[row.ad_id].add(row.user_id)
        cohort_users[(row.ad_id, row.registration_date)].add(row.user_id)

    for ad in ads:
        ad_id = ad["ad_id"]
        if len(users_by_ad[ad_id]) != ad["installs"]:
            raise ValueError(
                f"Install mismatch for {ad_id}: API={ad['installs']}, "
                f"CSV users={len(users_by_ad[ad_id])}"
            )
        for daily in ad["daily_stats"]:
            cohort_date = date.fromisoformat(daily["date"])
            csv_installs = len(cohort_users[(ad_id, cohort_date)])
            if csv_installs != int(daily["installs"]):
                raise ValueError(
                    f"Daily install mismatch for {ad_id} on {cohort_date}: "
                    f"API={daily['installs']}, CSV users={csv_installs}"
                )

    observation_start = min(row.activity_date for row in rows)
    observation_end = max(row.activity_date for row in rows)
    latest_registration = max(row.registration_date for row in rows)
    if latest_registration + timedelta(days=max(RETENTION_DAYS)) > observation_end:
        raise ValueError("Not all acquisition cohorts are observable through D30")

    return {
        "activity_rows": len(rows),
        "unique_users": len(user_dimensions),
        "observation_start": observation_start.isoformat(),
        "observation_end": observation_end.isoformat(),
        "duplicate_user_days": 0,
        "all_install_counts_reconciled": True,
        "all_cohorts_observable_through_d30": True,
    }


def _safe_div(numerator: Decimal | int, denominator: Decimal | int) -> Decimal:
    numerator_decimal = Decimal(numerator)
    denominator_decimal = Decimal(denominator)
    if denominator_decimal == 0:
        raise ValueError("Metric denominator cannot be zero")
    return numerator_decimal / denominator_decimal


def _metrics(
    spend: Decimal,
    installs: int,
    activity: ActivityAggregate,
) -> dict[str, Decimal | int]:
    ecac = _safe_div(spend, installs)
    ltv = _safe_div(activity.revenue, installs)
    values: dict[str, Decimal | int] = {
        "spend_usd": spend,
        "installs": installs,
        "activity_users": len(activity.users),
        "active_user_days": activity.active_user_days,
        "window_revenue_usd": activity.revenue,
        "ecac_usd": ecac,
        "windowed_ltv_usd": ltv,
        "ltv_ecac_ratio": _safe_div(ltv, ecac),
        "avg_active_days": _safe_div(activity.active_user_days, len(activity.users)),
        "arpdau_usd": _safe_div(activity.revenue, activity.active_user_days),
    }
    for day_number in RETENTION_DAYS:
        values[f"retention_d{day_number}"] = _safe_div(
            len(activity.active_users_by_age[day_number]), installs
        )
    return values


def compute_analysis(
    campaign_response: dict[str, Any],
    activity_rows: list[ActivityRow],
) -> dict[str, Any]:
    """Join sources and calculate ad- and campaign-level unit economics."""
    ads = extract_ad_records(campaign_response)
    quality = _validate_join(activity_rows, ads)

    activity_by_ad: dict[str, ActivityAggregate] = defaultdict(ActivityAggregate)
    activity_by_campaign: dict[str, ActivityAggregate] = defaultdict(ActivityAggregate)
    for row in activity_rows:
        activity_by_ad[row.ad_id].add(row)
        activity_by_campaign[row.campaign_id].add(row)

    joined_ads: list[dict[str, Any]] = []
    ad_metrics: list[dict[str, Any]] = []
    campaign_inputs: dict[str, dict[str, Any]] = {}
    for ad in ads:
        activity = activity_by_ad[ad["ad_id"]]
        base = {
            "campaign_id": ad["campaign_id"],
            "campaign_name": ad["campaign_name"],
            "country": ad["country"],
            "device_os": ad["device_os"],
            "ad_id": ad["ad_id"],
            "ad_name": ad["ad_name"],
            "ad_status": ad["ad_status"],
        }
        metrics = _metrics(ad["spend"], ad["installs"], activity)
        joined_ads.append(
            {
                **base,
                "total_spend_usd": ad["spend"],
                "api_installs": ad["installs"],
                "activity_users": len(activity.users),
                "active_user_days": activity.active_user_days,
                "window_revenue_usd": activity.revenue,
            }
        )
        ad_metrics.append({**base, **metrics})

        campaign = campaign_inputs.setdefault(
            ad["campaign_id"],
            {
                "campaign_id": ad["campaign_id"],
                "campaign_name": ad["campaign_name"],
                "country": ad["country"],
                "device_os": ad["device_os"],
                "spend": Decimal("0"),
                "installs": 0,
            },
        )
        campaign["spend"] += ad["spend"]
        campaign["installs"] += ad["installs"]

    campaign_metrics: list[dict[str, Any]] = []
    for campaign_id, campaign in campaign_inputs.items():
        campaign_metrics.append(
            {
                "campaign_id": campaign_id,
                "campaign_name": campaign["campaign_name"],
                "country": campaign["country"],
                "device_os": campaign["device_os"],
                **_metrics(
                    campaign["spend"],
                    campaign["installs"],
                    activity_by_campaign[campaign_id],
                ),
            }
        )

    ad_metrics.sort(key=lambda row: row["ltv_ecac_ratio"], reverse=True)
    campaign_metrics.sort(key=lambda row: row["ltv_ecac_ratio"], reverse=True)
    joined_ads.sort(key=lambda row: row["ad_id"])
    return {
        "quality": quality,
        "joined_ads": joined_ads,
        "ad_metrics": ad_metrics,
        "campaign_metrics": campaign_metrics,
        "ads_raw": ads,
    }


def decimal_to_float(value: Any, places: int = 6) -> Any:
    """Convert Decimal values into stable, rounded JSON/CSV numbers."""
    if isinstance(value, Decimal):
        return round(float(value), places)
    return value


def serialize_rows(rows: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {key: decimal_to_float(value) for key, value in row.items()}
        for row in rows
    ]
