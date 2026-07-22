"""Write reviewer-friendly CSV, JSON, and Markdown deliverables."""

from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

from .analysis import serialize_rows


AD_METRIC_FIELDS = [
    "campaign_id",
    "campaign_name",
    "country",
    "device_os",
    "ad_id",
    "ad_name",
    "ad_status",
    "spend_usd",
    "installs",
    "activity_users",
    "active_user_days",
    "window_revenue_usd",
    "ecac_usd",
    "windowed_ltv_usd",
    "ltv_ecac_ratio",
    "avg_active_days",
    "arpdau_usd",
    "retention_d1",
    "retention_d7",
    "retention_d14",
    "retention_d30",
]

CAMPAIGN_METRIC_FIELDS = [
    "campaign_id",
    "campaign_name",
    "country",
    "device_os",
    "spend_usd",
    "installs",
    "activity_users",
    "active_user_days",
    "window_revenue_usd",
    "ecac_usd",
    "windowed_ltv_usd",
    "ltv_ecac_ratio",
    "avg_active_days",
    "arpdau_usd",
    "retention_d1",
    "retention_d7",
    "retention_d14",
    "retention_d30",
]

JOINED_AD_FIELDS = [
    "campaign_id",
    "campaign_name",
    "country",
    "device_os",
    "ad_id",
    "ad_name",
    "ad_status",
    "total_spend_usd",
    "api_installs",
    "activity_users",
    "active_user_days",
    "window_revenue_usd",
]


def _write_csv(path: Path, rows: list[dict[str, Any]], fields: list[str]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=fields,
            extrasaction="ignore",
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(serialize_rows(rows))


def _json_default(value: Any) -> Any:
    if isinstance(value, Decimal):
        return float(value)
    raise TypeError(f"Cannot serialize {type(value).__name__}")


def _money(value: Any) -> str:
    return f"${float(value):,.3f}"


def _ratio(value: Any) -> str:
    return f"{float(value):.3f}x"


def _percent(value: Any) -> str:
    return f"{float(value):.1%}"


def metrics_markdown(
    ad_metrics: list[dict[str, Any]], campaign_metrics: list[dict[str, Any]]
) -> str:
    lines = [
        "# Unit economics metrics",
        "",
        "LTV is realized revenue in the 2026-07-18 to 2026-08-21 observation window, not full lifetime value. Retention is exact-age cohort retention.",
        "",
        "## Per ad",
        "",
        "| Ad | Spend | Installs | eCAC | Windowed LTV | LTV/eCAC | Avg active days | ARPDAU | D1 | D7 | D14 | D30 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in ad_metrics:
        lines.append(
            "| {ad} | {spend} | {installs:,} | {ecac} | {ltv} | {ratio} | {days:.2f} | {arpdau} | {d1} | {d7} | {d14} | {d30} |".format(
                ad=row["ad_id"],
                spend=_money(row["spend_usd"]),
                installs=row["installs"],
                ecac=_money(row["ecac_usd"]),
                ltv=_money(row["windowed_ltv_usd"]),
                ratio=_ratio(row["ltv_ecac_ratio"]),
                days=float(row["avg_active_days"]),
                arpdau=_money(row["arpdau_usd"]),
                d1=_percent(row["retention_d1"]),
                d7=_percent(row["retention_d7"]),
                d14=_percent(row["retention_d14"]),
                d30=_percent(row["retention_d30"]),
            )
        )

    lines.extend(
        [
            "",
            "## Per campaign",
            "",
            "| Campaign | Spend | Installs | eCAC | Windowed LTV | LTV/eCAC | Avg active days | ARPDAU | D1 | D7 | D14 | D30 |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for row in campaign_metrics:
        lines.append(
            "| {campaign} | {spend} | {installs:,} | {ecac} | {ltv} | {ratio} | {days:.2f} | {arpdau} | {d1} | {d7} | {d14} | {d30} |".format(
                campaign=row["campaign_id"],
                spend=_money(row["spend_usd"]),
                installs=row["installs"],
                ecac=_money(row["ecac_usd"]),
                ltv=_money(row["windowed_ltv_usd"]),
                ratio=_ratio(row["ltv_ecac_ratio"]),
                days=float(row["avg_active_days"]),
                arpdau=_money(row["arpdau_usd"]),
                d1=_percent(row["retention_d1"]),
                d7=_percent(row["retention_d7"]),
                d14=_percent(row["retention_d14"]),
                d30=_percent(row["retention_d30"]),
            )
        )
    lines.extend(
        [
            "",
            "Definitions: eCAC = spend / installs; windowed LTV = observed revenue / installs; ARPDAU = observed revenue / active user-days. Campaign metrics are recomputed from pooled totals (not averages of ad metrics).",
            "",
        ]
    )
    return "\n".join(lines)


def recommendation_markdown(
    ad_metrics: list[dict[str, Any]],
    campaign_metrics: list[dict[str, Any]],
    recommendations: list[dict[str, Any]],
    ads_raw: list[dict[str, Any]],
) -> str:
    metric_by_ad = {row["ad_id"]: row for row in ad_metrics}
    raw_by_ad = {row["ad_id"]: row for row in ads_raw}
    decision_by_ad = {row["ad_id"]: row for row in recommendations}
    ad_103_daily = raw_by_ad["ad_103"]["daily_stats"]
    first_cpi = Decimal(str(ad_103_daily[0]["spend"])) / Decimal(str(ad_103_daily[0]["installs"]))
    last_cpi = Decimal(str(ad_103_daily[-1]["spend"])) / Decimal(str(ad_103_daily[-1]["installs"]))
    best_campaign = campaign_metrics[0]
    weak_campaign = campaign_metrics[-1]

    lines = [
        "# Scale / Hold / Cut recommendation",
        "",
        "## Executive decision",
        "",
        f"Shift marginal budget toward **ad_102 (Scale +20%)**, **pause ad_103 (Cut)**, and **Hold ad_101 and ad_104** at current/capped spend. The US iOS campaign leads at {_ratio(best_campaign['ltv_ecac_ratio'])} observed payback versus {_ratio(weak_campaign['ltv_ecac_ratio'])} for the global test campaign.",
        "",
        "## Ranked actions",
        "",
    ]
    for recommendation in recommendations:
        metric = metric_by_ad[recommendation["ad_id"]]
        detail = (
            f"{_ratio(metric['ltv_ecac_ratio'])} LTV/eCAC, {_money(metric['ecac_usd'])} eCAC, "
            f"{_money(metric['windowed_ltv_usd'])} windowed LTV, {_percent(metric['retention_d7'])} D7, "
            f"{_money(metric['arpdau_usd'])} ARPDAU, n={metric['installs']}."
        )
        if recommendation["ad_id"] == "ad_102":
            judgment = "It has already paid back within the observed window and leads on monetization and retention. Stage the increase and recheck CPI/retention after each tranche."
        elif recommendation["ad_id"] == "ad_101":
            judgment = "Its healthy cohort depth and 0.658x early payback justify waiting for the revenue tail, but not adding spend yet."
        elif recommendation["ad_id"] == "ad_104":
            judgment = "The signal is weak but only 25 installs make a hard cut premature; cap the experiment and set a larger-sample checkpoint."
        else:
            judgment = f"It is weak on both retention and monetization, while CPI deteriorated from ${float(first_cpi):.2f} to ${float(last_cpi):.2f}; further spend has poor option value."
        lines.append(
            f"{recommendation['rank']}. **{recommendation['ad_id']} - {recommendation['decision']}.** {detail} {judgment}"
        )

    lines.extend(
        [
            "",
            "## Guardrails and caveats",
            "",
            "These are **35-day windowed LTVs**, not lifetime forecasts; paid acquisition may take 60-180 days to pay back. I would preserve cohort-age revenue curves and revisit D60/D90 before treating ad_101 as structurally unprofitable. The analysis assumes observed ad revenue is complete and correctly attributed, excludes platform fees/organic lift, and does not establish causal incrementality. D30 is observable for every cohort, but ad_104's n=25 makes its retention especially noisy (including normal non-monotonic point estimates). Scaling ad_102 should therefore be incremental, with stop-loss guardrails on CPI, D7 retention, and marginal LTV/eCAC.",
            "",
            "Decision rule used for reproducibility: Scale at >=1.0x windowed LTV/eCAC with >=100 installs; Cut below 0.20x with >=100 installs; otherwise Hold. The rule is a staging heuristic, not a universal business threshold.",
            "",
        ]
    )
    return "\n".join(lines)


def write_analysis_outputs(
    output_dir: str | Path,
    campaign_response: dict[str, Any],
    analysis: dict[str, Any],
    recommendations: list[dict[str, Any]],
) -> None:
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    _write_csv(output_path / "joined_ads.csv", analysis["joined_ads"], JOINED_AD_FIELDS)
    _write_csv(output_path / "metrics_by_ad.csv", analysis["ad_metrics"], AD_METRIC_FIELDS)
    _write_csv(
        output_path / "metrics_by_campaign.csv",
        analysis["campaign_metrics"],
        CAMPAIGN_METRIC_FIELDS,
    )
    (output_path / "campaigns_response.json").write_text(
        json.dumps(campaign_response, indent=2) + "\n", encoding="utf-8"
    )
    (output_path / "data_quality.json").write_text(
        json.dumps(analysis["quality"], indent=2) + "\n", encoding="utf-8"
    )
    (output_path / "recommendations.json").write_text(
        json.dumps(recommendations, indent=2) + "\n", encoding="utf-8"
    )
    (output_path / "metrics.md").write_text(
        metrics_markdown(analysis["ad_metrics"], analysis["campaign_metrics"]),
        encoding="utf-8",
    )
    (output_path / "recommendation.md").write_text(
        recommendation_markdown(
            analysis["ad_metrics"],
            analysis["campaign_metrics"],
            recommendations,
            analysis["ads_raw"],
        ),
        encoding="utf-8",
    )


def write_action_log(output_dir: str | Path, records: list[dict[str, Any]]) -> None:
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    (output_path / "api_actions.json").write_text(
        json.dumps(records, indent=2, default=_json_default) + "\n", encoding="utf-8"
    )

    lines = [
        "# Executed Ad Manager API actions",
        "",
        "The following calls were executed against the assignment's live mock API. Timestamps are UTC; headers omit no credentials because the mock requires none.",
        "",
    ]
    for index, record in enumerate(records, start=1):
        request = record["request"]
        response = record["response"]
        lines.extend(
            [
                f"## {index}. {request['method']} {request['url']}",
                "",
                f"Executed: `{record['executed_at_utc']}`",
                "",
                "Request body:",
                "",
                "```json",
                json.dumps(request["body"], indent=2),
                "```",
                "",
                f"Response (HTTP {response['http_status']}):",
                "",
                "```json",
                json.dumps(response["body"], indent=2),
                "```",
                "",
            ]
        )
    (output_path / "api_actions.md").write_text("\n".join(lines), encoding="utf-8")


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
