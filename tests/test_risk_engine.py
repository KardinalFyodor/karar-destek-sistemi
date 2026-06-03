from __future__ import annotations

import unittest

from app.core.sample_data import get_baseline_state
from app.services.risk_engine import FDSSEngine


class RiskEngineTest(unittest.TestCase):
    def test_assessment_contains_presentable_decision_outputs(self) -> None:
        assessment = FDSSEngine().assess(get_baseline_state())

        self.assertGreaterEqual(assessment["risk_score"], 0)
        self.assertLessEqual(assessment["risk_score"], 100)
        self.assertIn("dispatch_label", assessment["decision_support"])
        self.assertIn("kalkis", assessment["phase_risk"])
        self.assertGreater(len(assessment["recommendations"]), 0)


if __name__ == "__main__":
    unittest.main()
