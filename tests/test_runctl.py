from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RUNCTL = ROOT / "skills" / "research-frontier-discovery" / "scripts" / "runctl.py"
FIXTURES = ROOT / "evals" / "fixtures"

SPEC = importlib.util.spec_from_file_location("research_frontier_runctl", RUNCTL)
assert SPEC and SPEC.loader
runctl = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(runctl)


class RunctlTests(unittest.TestCase):
    def invoke(self, *args: str, expect: int = 0) -> subprocess.CompletedProcess[str]:
        result = subprocess.run(
            [sys.executable, str(RUNCTL), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(result.returncode, expect, result.stderr or result.stdout)
        return result

    def initialize(self, run_dir: Path, mode: str = "staged") -> None:
        self.invoke("init", str(run_dir), "--topic", "bounded frontier test", "--mode", mode)

    def write_json(self, path: Path, value: object) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")

    def artifact(self, artifact_type: str, **fields: object) -> dict[str, object]:
        value: dict[str, object] = {
            "run_id": "run",
            "artifact_type": artifact_type,
            "artifact_version": 1,
            "created_at": "2026-08-12T00:00:00+00:00",
            "literature_cutoff": "2026-08-12",
            "upstream_hashes": {},
            "phase": artifact_type,
            "execution_mode": "staged",
            "role_mode": "single_agent_degraded",
            "evidence_status": "PARTIAL",
            "source_ids": [],
            "unknowns": [],
            "budget": {},
            "status": "frozen",
            "next_legal_step": "checkpoint",
        }
        value.update(fields)
        return value

    def write_checkpoint_a(self, run_dir: Path) -> None:
        self.write_json(
            run_dir / "stages" / "01_research_map.json",
            self.artifact(
                "research_map",
                research_map={"directions": []},
                core_papers=[],
                open_questions=[],
                coverage_limits=["fixture"],
                search_log=[],
            ),
        )
        self.write_json(
            run_dir / "stages" / "02_frontiers.json",
            self.artifact(
                "frontier_map",
                frontiers=[],
                opportunity_clusters=[],
                coverage_limits=["fixture"],
            ),
        )

    def test_init_status_and_budget_are_persistent(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            run_dir = Path(temporary) / "run"
            self.initialize(run_dir)
            self.invoke("consume", str(run_dir), "queries", "--count", "3")
            self.invoke("consume", str(run_dir), "papers", "--id", "doi:1")
            self.invoke("consume", str(run_dir), "papers", "--id", "doi:1")

            status = json.loads(self.invoke("status", str(run_dir), "--json").stdout)
            self.assertEqual(status["phase"], "initialized")
            self.assertEqual(status["budgets"]["queries"]["used"], 3)
            self.assertEqual(status["budgets"]["papers"]["used_ids"], ["doi:1"])
            resumed = json.loads(self.invoke("resume", str(run_dir)).stdout)
            self.assertEqual(resumed["next_action"], "transition to map_frontiers")

    def test_checkpoint_hash_prevents_stale_resume(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            run_dir = Path(temporary) / "run"
            self.initialize(run_dir)
            self.invoke("transition", str(run_dir), "map_frontiers")
            self.write_checkpoint_a(run_dir)
            self.invoke("transition", str(run_dir), "checkpoint_a")
            self.invoke("approve", str(run_dir), "A")

            changed = self.artifact(
                "frontier_map",
                frontiers=["changed"],
                opportunity_clusters=[],
                coverage_limits=["fixture"],
            )
            self.write_json(run_dir / "stages" / "02_frontiers.json", changed)
            result = self.invoke("validate", str(run_dir), "--json", expect=1)
            codes = {item["code"] for item in json.loads(result.stdout)["issues"]}
            self.assertIn("CHECKPOINT_STALE", codes)
            self.invoke("transition", str(run_dir), "candidate_generation", expect=2)

    def test_cannot_skip_or_leave_unapproved_checkpoint(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            run_dir = Path(temporary) / "run"
            self.initialize(run_dir)
            self.invoke("transition", str(run_dir), "candidate_generation", expect=2)
            self.invoke("transition", str(run_dir), "map_frontiers")
            self.write_checkpoint_a(run_dir)
            self.invoke("transition", str(run_dir), "checkpoint_a")
            self.invoke("transition", str(run_dir), "candidate_generation", expect=2)

    def test_verdict_mapping_and_recommendation_gate(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            run_dir = Path(temporary) / "run"
            self.initialize(run_dir)
            value = json.loads(
                (FIXTURES / "invalid_novelty_laundering" / "artifact.json").read_text(encoding="utf-8")
            )
            self.write_json(run_dir / "stages" / "artifact.json", value)
            result = runctl.validate_run(run_dir)
            codes = {item["code"] for item in result["issues"]}
            self.assertIn("VERDICT_OCCUPANCY_MISMATCH", codes)
            self.assertIn("RECOMMENDATION_NOVELTY_NOT_CLEARED", codes)

    def test_false_direction_closure_requires_high_burden_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            run_dir = Path(temporary) / "run"
            self.initialize(run_dir)
            value = json.loads(
                (FIXTURES / "invalid_false_closure" / "artifact.json").read_text(encoding="utf-8")
            )
            self.write_json(run_dir / "stages" / "artifact.json", value)
            result = runctl.validate_run(run_dir)
            codes = {item["code"] for item in result["issues"]}
            self.assertIn("CLOSURE_BASIS_INVALID", codes)
            self.assertIn("CLOSURE_EVIDENCE_MISSING", codes)

    def test_valid_recommendation_fixture(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            run_dir = Path(temporary) / "run"
            self.initialize(run_dir)
            value = json.loads(
                (FIXTURES / "valid_run" / "stages" / "03_candidates.json").read_text(encoding="utf-8")
            )
            value["top_3"] = ["C-001-v1"]
            self.write_json(run_dir / "stages" / "03_candidates.json", value)
            result = runctl.validate_run(run_dir)
            self.assertTrue(result["ok"], result["issues"])

    def test_continuation_requires_bounded_lineage_and_positive_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            run_dir = Path(temporary) / "run"
            self.initialize(run_dir)
            self.write_json(
                run_dir / "stages" / "continuation.json",
                {
                    "candidate_version_id": "C-child-v1",
                    "variant_type": "continuation",
                    "parent_id": "C-parent-v1",
                    "lineage_depth": 2,
                    "positive_frontier_evidence": ["only one"],
                },
            )
            result = runctl.validate_run(run_dir)
            codes = {item["code"] for item in result["issues"]}
            self.assertIn("LINEAGE_DEPTH_EXCEEDED", codes)
            self.assertIn("CONTINUATION_EVIDENCE_INSUFFICIENT", codes)
            self.assertIn("CONTINUATION_FALSIFIER_MISSING", codes)

    def test_empty_checkpoint_artifact_cannot_advance(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            run_dir = Path(temporary) / "run"
            self.initialize(run_dir)
            self.invoke("transition", str(run_dir), "map_frontiers")
            self.write_json(run_dir / "stages" / "01_research_map.json", {})
            self.write_json(run_dir / "stages" / "02_frontiers.json", {})
            result = self.invoke("transition", str(run_dir), "checkpoint_a", expect=2)
            self.assertIn("ARTIFACT_OBJECT_REQUIRED", result.stderr)

    def test_authoritative_candidate_conflicts_and_inline_cannot_launder(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            run_dir = Path(temporary) / "run"
            self.initialize(run_dir)
            self.write_json(
                run_dir / "stages" / "authoritative.json",
                {
                    "candidate_version_id": "C-conflict-v1",
                    "candidate_verdict": "CANDIDATE_NOT_NOVEL_AS_SPECIFIED",
                    "lineage_depth": 0,
                    "parent_id": "N/A",
                    "gates": {"OCCUPANCY": "OCCUPIED"},
                },
            )
            self.write_json(
                run_dir / "stages" / "conflict.json",
                {
                    "candidate_version_id": "C-conflict-v1",
                    "candidate_verdict": "CANDIDATE_NO_MATERIAL_OVERLAP_FOUND",
                    "lineage_depth": 1,
                    "parent_id": "C-parent",
                    "gates": {"OCCUPANCY": "UNOCCUPIED"},
                },
            )
            self.write_json(
                run_dir / "final" / "inline.json",
                {
                    "top_3": [
                        {
                            "candidate_version_id": "C-conflict-v1",
                            "candidate_verdict": "CANDIDATE_NO_MATERIAL_OVERLAP_FOUND",
                            "gates": {
                                "OCCUPANCY": "UNOCCUPIED",
                                "RESOLUTION": "SUPPORTED",
                                "FRONTIER_VALUE": "PASS",
                                "CONTRIBUTION": "PASS",
                                "FEASIBLE": "PASS",
                            },
                        }
                    ]
                },
            )
            result = runctl.validate_run(run_dir)
            codes = {item["code"] for item in result["issues"]}
            self.assertIn("CANDIDATE_RECORD_CONFLICT", codes)
            self.assertIn("CANDIDATE_GATE_CONFLICT", codes)
            self.assertIn("RECOMMENDATION_GATES_MISSING", codes)
            # If inline fields had overwritten authoritative records, the
            # complete passing gate set would have made this error disappear.

    def test_resume_reports_highest_contiguous_approval(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            run_dir = Path(temporary) / "run"
            self.initialize(run_dir)
            self.invoke("transition", str(run_dir), "map_frontiers")
            self.write_checkpoint_a(run_dir)
            self.invoke("transition", str(run_dir), "checkpoint_a")
            self.invoke("approve", str(run_dir), "A")
            manifest_path = run_dir / "run.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["checkpoints"]["C"] = {"status": "approved", "files": []}
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            resumed = json.loads(self.invoke("resume", str(run_dir), expect=1).stdout)
            self.assertEqual(resumed["last_approved_checkpoint"], "A")

    def test_d_approval_binds_nonempty_final_reports(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            run_dir = Path(temporary) / "run"
            self.initialize(run_dir)
            self.write_json(
                run_dir / "stages" / "06_review.json",
                self.artifact("review_lineages", reviews=[], lineages=[], review_mode="five_view"),
            )
            self.write_json(
                run_dir / "stages" / "07_decision.json",
                self.artifact(
                    "decision",
                    pareto_frontier=[],
                    pairwise_comparison=[],
                    recommendations=[],
                    eliminated_versions=[],
                ),
            )
            self.write_json(run_dir / "final" / "report.json", {})
            (run_dir / "final" / "report.md").write_text("", encoding="utf-8")
            manifest = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
            manifest["phase"] = "checkpoint_d"
            issues: list[dict[str, str]] = []
            runctl.validate_checkpoint_artifact(run_dir, "final/report.json", issues)
            runctl.validate_checkpoint_artifact(run_dir, "final/report.md", issues)
            codes = {item["code"] for item in issues}
            self.assertIn("ARTIFACT_OBJECT_REQUIRED", codes)
            self.assertIn("REPORT_CONTENT_MISSING", codes)

            report_fields = {
                "research_map": {},
                "open_questions": [],
                "shortlisted_candidates": [],
                "top_3": [],
                "low_risk_backup": None,
                "occupancy_map": {},
                "eliminated_formulations": [],
                "gate_matrix": [],
                "claim_novelty_tables": [],
                "pilots": [],
                "unresolved_uncertainties": [],
                "expert_confirmation_items": [],
                "audit_trail": {},
            }
            self.write_json(
                run_dir / "final" / "report.json", self.artifact("final_report", **report_fields)
            )
            (run_dir / "final" / "report.md").write_text(
                "# Final report\n\nNo candidate passed the evidence threshold; see the JSON audit trail.\n",
                encoding="utf-8",
            )
            record = runctl.approve_checkpoint(run_dir, manifest, "D", "test", None)
            self.assertIn("final/report.json", record["files"])
            self.assertIn("final/report.md", record["files"])
            (run_dir / "final" / "report.md").write_text("changed report content", encoding="utf-8")
            result = runctl.validate_run(run_dir)
            self.assertIn("CHECKPOINT_STALE", {item["code"] for item in result["issues"]})


if __name__ == "__main__":
    unittest.main()
