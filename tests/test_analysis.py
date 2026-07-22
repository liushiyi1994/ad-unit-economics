from __future__ import annotations

import json
import unittest
from pathlib import Path

from unit_economics.analysis import compute_analysis, load_activity
from unit_economics.decisions import recommend


ROOT = Path(__file__).resolve().parents[1]


class AssignmentAnalysisTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        campaigns = json.loads(
            (ROOT / "outputs" / "campaigns_response.json").read_text(encoding="utf-8")
        )
        activity = load_activity(ROOT / "fake_active_users.csv")
        cls.analysis = compute_analysis(campaigns, activity)
        cls.by_ad = {row["ad_id"]: row for row in cls.analysis["ad_metrics"]}

    def test_data_quality_reconciles_installs(self) -> None:
        self.assertEqual(self.analysis["quality"]["activity_rows"], 5588)
        self.assertEqual(self.analysis["quality"]["unique_users"], 895)
        self.assertTrue(self.analysis["quality"]["all_install_counts_reconciled"])

    def test_known_ad_metrics(self) -> None:
        ad_102 = self.by_ad["ad_102"]
        self.assertAlmostEqual(float(ad_102["ecac_usd"]), 1.5, places=6)
        self.assertAlmostEqual(float(ad_102["windowed_ltv_usd"]), 1.8597925, places=6)
        self.assertAlmostEqual(float(ad_102["ltv_ecac_ratio"]), 1.239861667, places=6)
        self.assertAlmostEqual(float(ad_102["retention_d7"]), 0.316666667, places=6)

    def test_campaign_rollup_uses_pooled_totals(self) -> None:
        by_campaign = {
            row["campaign_id"]: row for row in self.analysis["campaign_metrics"]
        }
        us_ios = by_campaign["camp_us_ios_01"]
        self.assertEqual(us_ios["installs"], 570)
        self.assertAlmostEqual(float(us_ios["spend_usd"]), 830.0, places=6)
        self.assertAlmostEqual(float(us_ios["ltv_ecac_ratio"]), 0.784010843, places=6)

    def test_decision_policy(self) -> None:
        decisions = {row["ad_id"]: row["decision"] for row in recommend(self.analysis["ad_metrics"])}
        self.assertEqual(
            decisions,
            {"ad_102": "SCALE", "ad_101": "HOLD", "ad_104": "HOLD", "ad_103": "CUT"},
        )


if __name__ == "__main__":
    unittest.main()
