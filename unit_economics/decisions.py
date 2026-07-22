"""Transparent decision policy and recommendation narrative."""

from __future__ import annotations

from decimal import Decimal
from typing import Any


SCALE_RATIO = Decimal("1.0")
CUT_RATIO = Decimal("0.20")
MIN_INSTALLS = 100
SCALE_ADJUSTMENT_PERCENTAGE = 20


def recommend(ad_metrics: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Classify ads using windowed economics plus a sample-size guardrail."""
    recommendations: list[dict[str, Any]] = []
    for metric in sorted(ad_metrics, key=lambda row: row["ltv_ecac_ratio"], reverse=True):
        ratio = Decimal(metric["ltv_ecac_ratio"])
        installs = int(metric["installs"])
        if ratio >= SCALE_RATIO and installs >= MIN_INSTALLS:
            decision = "SCALE"
            api_action = "SCALE_UP"
            adjustment = SCALE_ADJUSTMENT_PERCENTAGE
            rationale = (
                f"Only ad above 1.0x windowed payback ({float(ratio):.3f}x), with "
                f"D7 retention {float(metric['retention_d7']):.1%} and "
                f"ARPDAU ${float(metric['arpdau_usd']):.3f}."
            )
        elif ratio < CUT_RATIO and installs >= MIN_INSTALLS:
            decision = "CUT"
            api_action = "PAUSE"
            adjustment = 0
            rationale = (
                f"Severely negative windowed economics ({float(ratio):.3f}x) across "
                f"{installs} installs, with D7 retention {float(metric['retention_d7']):.1%} "
                f"and ARPDAU ${float(metric['arpdau_usd']):.3f}."
            )
        else:
            decision = "HOLD"
            api_action = None
            adjustment = None
            if installs < MIN_INSTALLS:
                rationale = (
                    f"Directional result is below payback ({float(ratio):.3f}x), but the "
                    f"sample is only {installs} installs; keep the test capped while more "
                    "mature cohorts accumulate."
                )
            else:
                rationale = (
                    f"Below 35-day payback ({float(ratio):.3f}x) but not a clear cut; hold "
                    "spend while measuring the longer revenue tail."
                )
        recommendations.append(
            {
                "rank": len(recommendations) + 1,
                "campaign_id": metric["campaign_id"],
                "ad_id": metric["ad_id"],
                "ad_name": metric["ad_name"],
                "decision": decision,
                "api_action": api_action,
                "adjustment_percentage": adjustment,
                "reason": rationale,
                "ltv_ecac_ratio": float(ratio),
                "installs": installs,
            }
        )
    return recommendations


def action_reason(metric: dict[str, Any], decision: str) -> str:
    """Create a concise reason string for the external PATCH request."""
    ratio = float(metric["ltv_ecac_ratio"])
    d7 = float(metric["retention_d7"])
    arpdau = float(metric["arpdau_usd"])
    if decision == "SCALE":
        return (
            f"Scale: 35-day LTV/eCAC {ratio:.3f}x, D7 retention {d7:.1%}, "
            f"ARPDAU ${arpdau:.3f}; increase 20% with monitoring guardrails."
        )
    return (
        f"Pause: 35-day LTV/eCAC {ratio:.3f}x, D7 retention {d7:.1%}, "
        f"ARPDAU ${arpdau:.3f}; redeploy spend to higher-quality inventory."
    )
