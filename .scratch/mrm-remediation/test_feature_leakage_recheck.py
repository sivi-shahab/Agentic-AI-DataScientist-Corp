import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from neon_factory.gates import run_feature_leakage_recheck_gate
from neon_factory.orchestrator import NEXT_PHASE, PHASE_TO_AGENT, Phase

SPEC = b'{"features": ["slik_dpd_max_6m", "util_ratio_3m"]}'


def _write(d: Path, spec: bytes = SPEC, **overrides) -> None:
    (d / "feature_spec.json").write_bytes(spec)
    audit = {
        "auditor_agent": "data-scientist",
        "feature_spec_sha256": hashlib.sha256(spec).hexdigest(),
        "passed": True,
        "violations": [],
    }
    audit.update(overrides)
    (d / "feature_leakage_audit.json").write_text(json.dumps(audit), encoding="utf-8")


class FeatureLeakageRecheckGateTest(unittest.TestCase):
    """MRM MAJOR-1: final features need an independent, hash-bound leakage re-audit."""

    def test_passes_when_audit_is_bound_and_clean(self):
        with tempfile.TemporaryDirectory() as td:
            _write(Path(td))
            self.assertTrue(run_feature_leakage_recheck_gate(Path(td)).passed)

    def test_skips_when_no_feature_spec(self):
        with tempfile.TemporaryDirectory() as td:
            self.assertTrue(run_feature_leakage_recheck_gate(Path(td)).passed)

    def test_fails_when_audit_missing(self):
        with tempfile.TemporaryDirectory() as td:
            (Path(td) / "feature_spec.json").write_bytes(SPEC)
            self.assertFalse(run_feature_leakage_recheck_gate(Path(td)).passed)

    def test_fails_when_features_changed_after_audit(self):
        with tempfile.TemporaryDirectory() as td:
            _write(Path(td))
            (Path(td) / "feature_spec.json").write_bytes(SPEC.replace(b"util", b"post_disbursement"))
            v = run_feature_leakage_recheck_gate(Path(td))
            self.assertFalse(v.passed)
            self.assertTrue(any("sha256" in x for x in v.violations))

    def test_fails_when_builder_audits_itself(self):
        with tempfile.TemporaryDirectory() as td:
            _write(Path(td), auditor_agent="ml-engineer")
            self.assertFalse(run_feature_leakage_recheck_gate(Path(td)).passed)

    def test_fails_when_audit_reports_violations(self):
        with tempfile.TemporaryDirectory() as td:
            _write(Path(td), passed=False, violations=["Target proxy suspect 'x'"])
            self.assertFalse(run_feature_leakage_recheck_gate(Path(td)).passed)

    def test_fails_on_malformed_audit(self):
        with tempfile.TemporaryDirectory() as td:
            (Path(td) / "feature_spec.json").write_bytes(SPEC)
            (Path(td) / "feature_leakage_audit.json").write_text("not json", encoding="utf-8")
            self.assertFalse(run_feature_leakage_recheck_gate(Path(td)).passed)


class PipelineWiringTest(unittest.TestCase):
    """MRM MAJOR-1/2: recheck sits between features and modeling; monitoring is not owned by the builder."""

    def test_recheck_phase_wiring(self):
        self.assertEqual(NEXT_PHASE[Phase.FEATURE_ENGINEERING], Phase.FEATURE_LEAKAGE_RECHECK)
        self.assertEqual(NEXT_PHASE[Phase.FEATURE_LEAKAGE_RECHECK], Phase.MODELING)
        self.assertEqual(PHASE_TO_AGENT[Phase.FEATURE_LEAKAGE_RECHECK], "data-scientist")
        self.assertNotEqual(PHASE_TO_AGENT[Phase.FEATURE_ENGINEERING], PHASE_TO_AGENT[Phase.FEATURE_LEAKAGE_RECHECK])

    def test_monitoring_owned_by_independent_validator(self):
        self.assertEqual(PHASE_TO_AGENT[Phase.MONITORING], "evaluator-calibrator")
        self.assertNotEqual(PHASE_TO_AGENT[Phase.MONITORING], PHASE_TO_AGENT[Phase.MODELING])


if __name__ == "__main__":
    unittest.main()
