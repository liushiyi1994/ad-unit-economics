"""Command-line workflow for analysis and action execution."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any

from .analysis import compute_analysis, load_activity
from .api import DEFAULT_BASE_URL, fetch_campaigns, patch_ad
from .decisions import action_reason, recommend
from .reporting import utc_now, write_action_log, write_analysis_outputs


def _load_campaign_payload(path: str | None, base_url: str) -> dict[str, Any]:
    if path:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    result = fetch_campaigns(base_url=base_url)
    if result.status != 200:
        raise RuntimeError(f"Campaign GET returned HTTP {result.status}")
    return result.body


def run_analysis(args: argparse.Namespace) -> int:
    campaign_payload = _load_campaign_payload(args.campaigns_json, args.base_url)
    activity_rows = load_activity(args.activity_csv)
    analysis = compute_analysis(campaign_payload, activity_rows)
    recommendations = recommend(analysis["ad_metrics"])
    write_analysis_outputs(args.output_dir, campaign_payload, analysis, recommendations)

    print(
        f"Validated {analysis['quality']['activity_rows']:,} active user-days and "
        f"{analysis['quality']['unique_users']:,} users."
    )
    print(f"Wrote analysis deliverables to {Path(args.output_dir).resolve()}")
    for item in recommendations:
        print(
            f"  {item['rank']}. {item['ad_id']}: {item['decision']} "
            f"({item['ltv_ecac_ratio']:.3f}x LTV/eCAC, n={item['installs']})"
        )
    return 0


def run_actions(args: argparse.Namespace) -> int:
    if not args.yes:
        raise SystemExit("Refusing to mutate the API without --yes")

    campaign_payload = _load_campaign_payload(args.campaigns_json, args.base_url)
    activity_rows = load_activity(args.activity_csv)
    analysis = compute_analysis(campaign_payload, activity_rows)
    recommendations = recommend(analysis["ad_metrics"])
    metric_by_ad = {row["ad_id"]: row for row in analysis["ad_metrics"]}

    records: list[dict[str, Any]] = []
    for item in recommendations:
        if item["api_action"] is None:
            continue
        metric = metric_by_ad[item["ad_id"]]
        reason = action_reason(metric, item["decision"])
        result, payload = patch_ad(
            ad_id=item["ad_id"],
            action=item["api_action"],
            reason=reason,
            adjustment_percentage=item["adjustment_percentage"],
            base_url=args.base_url,
        )
        records.append(
            {
                "executed_at_utc": utc_now(),
                "request": {
                    "method": "PATCH",
                    "url": f"{args.base_url.rstrip('/')}/api/v1/campaigns/{item['ad_id']}",
                    "body": payload,
                },
                "response": {"http_status": result.status, "body": result.body},
            }
        )
        print(f"Executed {item['api_action']} for {item['ad_id']} (HTTP {result.status})")

    write_action_log(args.output_dir, records)
    print(f"Wrote {len(records)} request/response records to {Path(args.output_dir).resolve()}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m unit_economics",
        description="Analyze paid-ad unit economics and execute staged recommendations.",
    )
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--activity-csv", default="fake_active_users.csv")
    common.add_argument("--output-dir", default="outputs")
    common.add_argument(
        "--base-url",
        default=os.environ.get("AD_MANAGER_BASE_URL", DEFAULT_BASE_URL),
    )
    common.add_argument(
        "--campaigns-json",
        help="Use a saved GET response instead of calling the live API (offline/reproducible mode).",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)
    analyze = subparsers.add_parser("analyze", parents=[common], help="Fetch, validate, and analyze")
    analyze.set_defaults(func=run_analysis)
    actions = subparsers.add_parser(
        "execute-actions", parents=[common], help="PATCH the Scale/Cut recommendations"
    )
    actions.add_argument(
        "--yes",
        action="store_true",
        help="Required confirmation because this sends PATCH requests.",
    )
    actions.set_defaults(func=run_actions)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)
