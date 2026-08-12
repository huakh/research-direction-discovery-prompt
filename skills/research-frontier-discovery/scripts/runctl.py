#!/usr/bin/env python3
"""Deterministic run-state controller for research-frontier-discovery.

The script deliberately does not judge scientific novelty.  It enforces only
mechanical protocol invariants: checkpoint ordering and hashes, non-refundable
budgets, scoped verdict mappings, bounded lineages, and recommendation gates.
It uses only the Python standard library.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Iterator


SCHEMA_VERSION = 1
SKILL_NAME = "research-frontier-discovery"

PHASES = (
    "initialized",
    "map_frontiers",
    "checkpoint_a",
    "candidate_generation",
    "checkpoint_b",
    "deep_check_gate",
    "checkpoint_c",
    "review_evolution_decision",
    "checkpoint_d",
    "complete",
)
CHECKPOINT_FOR_PHASE = {
    "checkpoint_a": "A",
    "checkpoint_b": "B",
    "checkpoint_c": "C",
    "checkpoint_d": "D",
}
CHECKPOINT_PHASE = {value: key for key, value in CHECKPOINT_FOR_PHASE.items()}
CHECKPOINT_ARTIFACTS = {
    "A": ("stages/01_research_map.json", "stages/02_frontiers.json"),
    "B": ("stages/03_candidates.json",),
    "C": ("stages/04_novelty.json", "stages/05_gates.json"),
    "D": (
        "stages/06_review.json",
        "stages/07_decision.json",
        "final/report.json",
        "final/report.md",
    ),
}

COMMON_ARTIFACT_FIELDS = {
    "run_id",
    "artifact_type",
    "artifact_version",
    "created_at",
    "literature_cutoff",
    "upstream_hashes",
    "phase",
    "execution_mode",
    "role_mode",
    "evidence_status",
    "source_ids",
    "unknowns",
    "budget",
    "status",
    "next_legal_step",
}
ARTIFACT_SCHEMAS = {
    "stages/01_research_map.json": {
        "type": "research_map",
        "fields": {"research_map", "core_papers", "open_questions", "coverage_limits", "search_log"},
    },
    "stages/02_frontiers.json": {
        "type": "frontier_map",
        "fields": {"frontiers", "opportunity_clusters", "coverage_limits"},
    },
    "stages/03_candidates.json": {
        "type": "candidate_shortlist",
        "fields": {"candidates", "eliminated_candidates", "shortlist_gap_reason"},
    },
    "stages/04_novelty.json": {
        "type": "novelty_checks",
        "fields": {"candidate_checks", "claim_checks", "search_log", "coverage_limits"},
    },
    "stages/05_gates.json": {
        "type": "gate_cards",
        "fields": {"gate_cards", "deep_check_allocation", "fatal_risks"},
    },
    "stages/06_review.json": {
        "type": "review_lineages",
        "fields": {"reviews", "lineages", "review_mode"},
    },
    "stages/07_decision.json": {
        "type": "decision",
        "fields": {"pareto_frontier", "pairwise_comparison", "recommendations", "eliminated_versions"},
    },
    "final/report.json": {
        "type": "final_report",
        "fields": {
            "research_map",
            "open_questions",
            "shortlisted_candidates",
            "top_3",
            "low_risk_backup",
            "occupancy_map",
            "eliminated_formulations",
            "gate_matrix",
            "claim_novelty_tables",
            "pilots",
            "unresolved_uncertainties",
            "expert_confirmation_items",
            "audit_trail",
        },
    },
}

CANDIDATE_TO_OCCUPANCY = {
    "CANDIDATE_NOT_NOVEL_AS_SPECIFIED": "OCCUPIED",
    "CANDIDATE_PARTIALLY_COVERED": "PARTIAL",
    "CANDIDATE_NO_MATERIAL_OVERLAP_FOUND": "UNOCCUPIED",
    "CANDIDATE_INCONCLUSIVE": "INCONCLUSIVE",
}
CLAIM_TO_OCCUPANCY = {
    "CLAIM_ESSENTIAL_OCCUPIED": "OCCUPIED",
    "CLAIM_PARTIAL_MATERIAL_OVERLAP": "PARTIAL",
    "CLAIM_NO_MATERIAL_OVERLAP_FOUND": "UNOCCUPIED",
    "CLAIM_INCONCLUSIVE": "INCONCLUSIVE",
}
VERDICT_TO_OCCUPANCY = {**CANDIDATE_TO_OCCUPANCY, **CLAIM_TO_OCCUPANCY}

GATE_ALIASES = {
    "OCCUPANCY": ("OCCUPANCY", "occupancy"),
    "RESOLUTION": ("RESOLUTION", "resolution"),
    "FRONTIER_VALUE": (
        "FRONTIER_VALUE",
        "FRONTIER VALUE",
        "frontier_value",
        "frontier value",
    ),
    "CONTRIBUTION": ("CONTRIBUTION", "contribution"),
    "FEASIBLE": ("FEASIBLE", "feasible"),
}
RECOMMENDATION_KEYS = {
    "top_3",
    "top3",
    "top_three",
    "recommendations",
    "pareto_set",
    "low_risk_backup",
    "low_risk_alternative",
}
NO_PARENT_VALUES = {None, "", "N/A", "NA", "NONE", "ROOT"}


class RunctlError(RuntimeError):
    """Expected command failure with a concise user-facing message."""


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def json_dump(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def atomic_write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    temporary.write_text(json_dump(value), encoding="utf-8")
    os.replace(temporary, path)


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError as exc:
        raise RunctlError(f"missing file: {path}") from exc
    except json.JSONDecodeError as exc:
        raise RunctlError(
            f"invalid JSON in {path}:{exc.lineno}:{exc.colno}: {exc.msg}"
        ) from exc


def manifest_path(run_dir: Path) -> Path:
    return run_dir / "run.json"


def load_manifest(run_dir: Path) -> dict[str, Any]:
    value = load_json(manifest_path(run_dir))
    if not isinstance(value, dict):
        raise RunctlError(f"{manifest_path(run_dir)} must contain a JSON object")
    return value


def save_manifest(run_dir: Path, manifest: dict[str, Any]) -> None:
    manifest["updated_at"] = utc_now()
    atomic_write_json(manifest_path(run_dir), manifest)


def add_history(manifest: dict[str, Any], event: str, **details: Any) -> None:
    entry = {"at": utc_now(), "event": event}
    entry.update(details)
    manifest.setdefault("history", []).append(entry)


def artifact_digest(run_dir: Path, relative_paths: Iterable[str]) -> tuple[str, list[str]]:
    digest = hashlib.sha256()
    files: list[str] = []
    for relative in sorted(relative_paths):
        path = run_dir / relative
        if not path.is_file():
            raise RunctlError(f"checkpoint artifact is missing: {relative}")
        data = path.read_bytes()
        files.append(relative)
        digest.update(relative.encode("utf-8"))
        digest.update(b"\0")
        digest.update(data)
        digest.update(b"\0")
    return digest.hexdigest(), files


def issue(level: str, code: str, path: str, message: str) -> dict[str, str]:
    return {"level": level, "code": code, "path": path, "message": message}


def iter_nodes(value: Any, path: str = "$") -> Iterator[tuple[str, Any]]:
    yield path, value
    if isinstance(value, dict):
        for key, child in value.items():
            yield from iter_nodes(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from iter_nodes(child, f"{path}[{index}]")


def get_first(mapping: dict[str, Any], keys: Iterable[str]) -> Any:
    for key in keys:
        if key in mapping:
            return mapping[key]
    return None


def validate_checkpoint_artifact(
    run_dir: Path, relative: str, issues: list[dict[str, str]]
) -> None:
    path = run_dir / relative
    if not path.is_file():
        issues.append(issue("error", "STAGE_ARTIFACT_MISSING", relative, "required artifact is missing"))
        return
    if relative.endswith(".md"):
        try:
            text = path.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError as exc:
            issues.append(issue("error", "INVALID_UTF8", relative, str(exc)))
            return
        if not text.strip() or len(re.sub(r"[#*_`\s-]", "", text)) < 20:
            issues.append(
                issue("error", "REPORT_CONTENT_MISSING", relative, "Markdown report lacks substantive content")
            )
        return
    if path.stat().st_size == 0:
        issues.append(issue("error", "ARTIFACT_EMPTY", relative, "artifact must not be empty"))
        return
    try:
        document = json.loads(path.read_text(encoding="utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        issues.append(issue("error", "INVALID_JSON", relative, str(exc)))
        return
    if not isinstance(document, dict) or not document:
        issues.append(issue("error", "ARTIFACT_OBJECT_REQUIRED", relative, "artifact must be a non-empty object"))
        return
    schema = ARTIFACT_SCHEMAS.get(relative)
    if schema is None:
        return
    missing_common = sorted(COMMON_ARTIFACT_FIELDS - set(document))
    missing_specific = sorted(schema["fields"] - set(document))
    if document.get("artifact_type") != schema["type"]:
        issues.append(
            issue(
                "error",
                "ARTIFACT_TYPE_INVALID",
                relative,
                f"artifact_type must be {schema['type']}",
            )
        )
    if missing_common:
        issues.append(
            issue(
                "error",
                "ARTIFACT_COMMON_FIELDS_MISSING",
                relative,
                f"missing fields: {', '.join(missing_common)}",
            )
        )
    if missing_specific:
        issues.append(
            issue(
                "error",
                "ARTIFACT_STAGE_FIELDS_MISSING",
                relative,
                f"missing fields: {', '.join(missing_specific)}",
            )
        )


def normalized_gate_record(record: dict[str, Any]) -> dict[str, Any]:
    containers = [record]
    for key in ("gates", "gate", "gate_matrix", "five_axis_gate"):
        nested = record.get(key)
        if isinstance(nested, dict):
            containers.insert(0, nested)
    result: dict[str, Any] = {}
    for canonical, aliases in GATE_ALIASES.items():
        for container in containers:
            value = get_first(container, aliases)
            if value is not None:
                if isinstance(value, dict):
                    value = get_first(value, ("verdict", "status", "value"))
                result[canonical] = value
                break
    return result


def candidate_verdict(record: dict[str, Any]) -> str | None:
    for key in ("candidate_verdict", "novelty_verdict", "verdict"):
        value = record.get(key)
        if value in CANDIDATE_TO_OCCUPANCY:
            return value
    return None


def claim_verdict(record: dict[str, Any]) -> str | None:
    for key in ("claim_verdict", "novelty_verdict", "verdict"):
        value = record.get(key)
        if value in CLAIM_TO_OCCUPANCY:
            return value
    return None


def has_unresolved_fatal_risk(record: dict[str, Any]) -> bool:
    for key in ("unresolved_fatal_risks", "unresolved_fatal_risk"):
        value = record.get(key)
        if value not in (None, False, "", [], {}):
            return True
    status = record.get("fatal_risk_status")
    if isinstance(status, str) and status.upper() not in {
        "NONE",
        "NO_FATAL_RISK",
        "RESOLVED",
        "PASS",
    }:
        return True
    fatal = record.get("fatal_risk")
    if isinstance(fatal, dict):
        resolved = fatal.get("resolved")
        if resolved is False:
            return True
    return False


def collect_documents(run_dir: Path) -> tuple[list[tuple[str, Any]], list[dict[str, str]]]:
    documents: list[tuple[str, Any]] = []
    issues: list[dict[str, str]] = []
    if not run_dir.exists():
        return documents, [issue("error", "RUN_MISSING", ".", "run directory does not exist")]
    for path in sorted(run_dir.rglob("*")):
        if not path.is_file() or path.name.startswith("."):
            continue
        relative = path.relative_to(run_dir).as_posix()
        if path.suffix.lower() == ".json":
            try:
                documents.append((relative, json.loads(path.read_text(encoding="utf-8-sig"))))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                issues.append(issue("error", "INVALID_JSON", relative, str(exc)))
        elif path.suffix.lower() == ".jsonl":
            try:
                lines = path.read_text(encoding="utf-8-sig").splitlines()
            except UnicodeDecodeError as exc:
                issues.append(issue("error", "INVALID_UTF8", relative, str(exc)))
                continue
            for line_number, line in enumerate(lines, 1):
                if not line.strip():
                    continue
                try:
                    documents.append((f"{relative}:{line_number}", json.loads(line)))
                except json.JSONDecodeError as exc:
                    issues.append(
                        issue("error", "INVALID_JSONL", f"{relative}:{line_number}", str(exc))
                    )
    return documents, issues


def candidate_records(documents: list[tuple[str, Any]]) -> dict[str, list[tuple[str, dict[str, Any]]]]:
    records: dict[str, list[tuple[str, dict[str, Any]]]] = {}

    def walk(value: Any, path: str = "$") -> Iterator[tuple[str, Any]]:
        yield path, value
        if isinstance(value, dict):
            for key, child in value.items():
                if key in RECOMMENDATION_KEYS:
                    continue
                yield from walk(child, f"{path}.{key}")
        elif isinstance(value, list):
            for index, child in enumerate(value):
                yield from walk(child, f"{path}[{index}]")

    for document_path, document in documents:
        for node_path, node in walk(document):
            if not isinstance(node, dict):
                continue
            candidate_id = node.get("candidate_version_id")
            if isinstance(candidate_id, str) and candidate_id.strip():
                records.setdefault(candidate_id, []).append((f"{document_path}:{node_path}", node))
    return records


def merged_candidate(
    candidate_id: str, records: dict[str, list[tuple[str, dict[str, Any]]]]
) -> dict[str, Any]:
    merged: dict[str, Any] = {"candidate_version_id": candidate_id}
    for _, record in records.get(candidate_id, []):
        for key, value in record.items():
            if value is not None:
                if key in ("gates", "gate", "gate_matrix", "five_axis_gate"):
                    nested = merged.setdefault("gates", {})
                    if isinstance(nested, dict) and isinstance(value, dict):
                        nested.update(value)
                else:
                    merged[key] = value
    return merged


def validate_candidate_conflicts(
    records: dict[str, list[tuple[str, dict[str, Any]]]], issues: list[dict[str, str]]
) -> None:
    for candidate_id, entries in records.items():
        observed: dict[str, dict[str, list[str]]] = {
            "verdict": {},
            "gates": {},
            "parent_id": {},
            "lineage_depth": {},
            "variant_type": {},
        }
        for path, record in entries:
            verdict = candidate_verdict(record)
            if verdict is not None:
                observed["verdict"].setdefault(str(verdict), []).append(path)
            for gate_name, value in normalized_gate_record(record).items():
                observed["gates"].setdefault(f"{gate_name}={str(value).upper()}", []).append(path)
            for field in ("parent_id", "lineage_depth"):
                if field in record:
                    observed[field].setdefault(json.dumps(record[field], sort_keys=True), []).append(path)
            variant = get_first(record, ("variant_type", "lineage_type", "version_type"))
            if variant is not None:
                observed["variant_type"].setdefault(str(variant).lower(), []).append(path)
        for field in ("verdict", "parent_id", "lineage_depth", "variant_type"):
            values = observed[field]
            if len(values) > 1:
                issues.append(
                    issue(
                        "error",
                        "CANDIDATE_RECORD_CONFLICT",
                        candidate_id,
                        f"conflicting {field}: {', '.join(values)}",
                    )
                )
        gate_values: dict[str, set[str]] = {}
        for encoded in observed["gates"]:
            name, value = encoded.split("=", 1)
            gate_values.setdefault(name, set()).add(value)
        for name, values in gate_values.items():
            if len(values) > 1:
                issues.append(
                    issue(
                        "error",
                        "CANDIDATE_GATE_CONFLICT",
                        candidate_id,
                        f"conflicting {name}: {', '.join(sorted(values))}",
                    )
                )


def recommendation_entries(
    documents: list[tuple[str, Any]],
) -> Iterator[tuple[str, str | None, dict[str, Any] | None]]:
    for document_path, document in documents:
        for node_path, node in iter_nodes(document):
            if not isinstance(node, dict):
                continue
            for key, value in node.items():
                if key not in RECOMMENDATION_KEYS:
                    continue
                values = value if isinstance(value, list) else [value]
                for index, entry in enumerate(values):
                    entry_path = f"{document_path}:{node_path}.{key}[{index}]"
                    if isinstance(entry, str):
                        yield entry_path, entry, None
                    elif isinstance(entry, dict):
                        candidate_id = entry.get("candidate_version_id")
                        yield entry_path, candidate_id, entry


def validate_verdict_mappings(
    documents: list[tuple[str, Any]], issues: list[dict[str, str]]
) -> None:
    for document_path, document in documents:
        for node_path, node in iter_nodes(document):
            if not isinstance(node, dict):
                continue
            path = f"{document_path}:{node_path}"
            gates = normalized_gate_record(node)
            occupancy = gates.get("OCCUPANCY")
            verdict = candidate_verdict(node) or claim_verdict(node)
            if verdict and occupancy is not None:
                expected = VERDICT_TO_OCCUPANCY[verdict]
                if str(occupancy).upper() != expected:
                    issues.append(
                        issue(
                            "error",
                            "VERDICT_OCCUPANCY_MISMATCH",
                            path,
                            f"{verdict} requires OCCUPANCY={expected}, got {occupancy}",
                        )
                    )
            for key in ("verdict", "novelty_verdict", "candidate_verdict", "claim_verdict"):
                if node.get(key) == "INCONCLUSIVE":
                    issues.append(
                        issue(
                            "error",
                            "UNSCOPED_INCONCLUSIVE",
                            f"{path}.{key}",
                            "use an object-scoped *_INCONCLUSIVE verdict",
                        )
                    )


def validate_direction_closure(
    documents: list[tuple[str, Any]], issues: list[dict[str, str]]
) -> None:
    for document_path, document in documents:
        for node_path, node in iter_nodes(document):
            if not isinstance(node, dict):
                continue
            status = get_first(node, ("direction_status", "status", "verdict"))
            if status != "DIRECTION_CLOSED_WITHIN_SCOPE":
                continue
            path = f"{document_path}:{node_path}"
            if not node.get("scope"):
                issues.append(
                    issue("error", "CLOSURE_SCOPE_MISSING", path, "direction closure requires scope")
                )
            basis = node.get("closure_basis")
            if basis not in {"FORMAL_EXHAUSTION", "FINITE_SPACE_EXHAUSTED"}:
                issues.append(
                    issue(
                        "error",
                        "CLOSURE_BASIS_INVALID",
                        path,
                        "direction closure requires FORMAL_EXHAUSTION or FINITE_SPACE_EXHAUSTED",
                    )
                )
            if not node.get("closure_evidence"):
                issues.append(
                    issue(
                        "error",
                        "CLOSURE_EVIDENCE_MISSING",
                        path,
                        "direction closure requires explicit exhaustive evidence",
                    )
                )


def validate_lineages(
    records: dict[str, list[tuple[str, dict[str, Any]]]], issues: list[dict[str, str]]
) -> None:
    continuation_by_parent: dict[str, list[dict[str, Any]]] = {}
    rescue_by_parent: dict[str, list[dict[str, Any]]] = {}
    for candidate_id in sorted(records):
        record = merged_candidate(candidate_id, records)
        path = records[candidate_id][-1][0]
        parent = record.get("parent_id")
        variant = str(record.get("variant_type", record.get("lineage_type", "root"))).lower()
        depth = record.get("lineage_depth")
        if depth is not None and (not isinstance(depth, int) or isinstance(depth, bool)):
            issues.append(issue("error", "LINEAGE_DEPTH_TYPE", path, "lineage_depth must be an integer"))
        elif isinstance(depth, int) and depth > 1:
            issues.append(
                issue("error", "LINEAGE_DEPTH_EXCEEDED", path, "lineage depth may not exceed 1")
            )
        if parent in NO_PARENT_VALUES:
            if depth not in (None, 0):
                issues.append(
                    issue("error", "ROOT_DEPTH_INVALID", path, "a root candidate must have depth 0")
                )
        else:
            if parent == candidate_id:
                issues.append(issue("error", "SELF_PARENT", path, "candidate cannot be its own parent"))
            if depth not in (None, 1):
                issues.append(
                    issue("error", "CHILD_DEPTH_INVALID", path, "a child candidate must have depth 1")
                )
        if variant == "continuation":
            if parent in NO_PARENT_VALUES:
                issues.append(
                    issue("error", "CONTINUATION_PARENT_MISSING", path, "continuation requires parent_id")
                )
                continue
            continuation_by_parent.setdefault(str(parent), []).append(record)
            evidence = record.get("positive_frontier_evidence")
            if not isinstance(evidence, list) or len(evidence) < 2:
                issues.append(
                    issue(
                        "error",
                        "CONTINUATION_EVIDENCE_INSUFFICIENT",
                        path,
                        "continuation requires at least two positive frontier evidence items",
                    )
                )
            if not record.get("falsifier"):
                issues.append(
                    issue("error", "CONTINUATION_FALSIFIER_MISSING", path, "continuation requires a falsifier")
                )
        elif variant == "rescue" and parent not in NO_PARENT_VALUES:
            rescue_by_parent.setdefault(str(parent), []).append(record)

    total_continuations = sum(len(values) for values in continuation_by_parent.values())
    if total_continuations > 4:
        issues.append(
            issue(
                "error",
                "GLOBAL_CONTINUATION_LIMIT",
                "artifacts",
                f"found {total_continuations} continuation drafts; maximum is 4",
            )
        )
    for parent, continuations in continuation_by_parent.items():
        if len(continuations) > 2:
            issues.append(
                issue(
                    "error",
                    "PARENT_CONTINUATION_LIMIT",
                    parent,
                    f"parent has {len(continuations)} continuations; maximum is 2",
                )
            )
        promoted = [
            item
            for item in continuations
            if item.get("deep_checked") is True or item.get("promoted") is True
        ]
        if len(promoted) > 1:
            issues.append(
                issue(
                    "error",
                    "PARENT_PROMOTED_CONTINUATION_LIMIT",
                    parent,
                    "at most one continuation per parent may enter deep check",
                )
            )
    for parent, rescues in rescue_by_parent.items():
        if len(rescues) > 1:
            issues.append(
                issue(
                    "error",
                    "PARENT_RESCUE_LIMIT",
                    parent,
                    f"parent has {len(rescues)} rescues; maximum is 1",
                )
            )
        if parent in continuation_by_parent:
            promoted_continuations = any(
                item.get("deep_checked") is True or item.get("promoted") is True
                for item in continuation_by_parent[parent]
            )
            promoted_rescues = any(
                item.get("deep_checked") is True or item.get("promoted") is True
                for item in rescues
            )
            if promoted_continuations and promoted_rescues:
                issues.append(
                    issue(
                        "error",
                        "MIXED_PARENT_PROMOTION",
                        parent,
                        "a parent may promote one rescue or one continuation, not both",
                    )
                )


def validate_recommendations(
    documents: list[tuple[str, Any]],
    records: dict[str, list[tuple[str, dict[str, Any]]]],
    issues: list[dict[str, str]],
) -> None:
    seen: set[tuple[str, str | None]] = set()
    for path, candidate_id, inline in recommendation_entries(documents):
        marker = (path, candidate_id)
        if marker in seen:
            continue
        seen.add(marker)
        if not isinstance(candidate_id, str) or not candidate_id.strip():
            issues.append(
                issue(
                    "error",
                    "RECOMMENDATION_ID_MISSING",
                    path,
                    "every recommendation requires candidate_version_id",
                )
            )
            continue
        record = merged_candidate(candidate_id, records)
        # Inline recommendation data is presentation only.  It must never
        # override the authoritative candidate artifacts used for eligibility.
        if candidate_id not in records and inline is None:
            issues.append(
                issue(
                    "error",
                    "RECOMMENDATION_UNKNOWN_ID",
                    path,
                    f"no candidate artifact found for {candidate_id}",
                )
            )
            continue
        if candidate_id not in records:
            issues.append(
                issue(
                    "error",
                    "RECOMMENDATION_UNKNOWN_ID",
                    path,
                    f"no authoritative candidate artifact found for {candidate_id}",
                )
            )
            continue
        verdict = candidate_verdict(record)
        if verdict != "CANDIDATE_NO_MATERIAL_OVERLAP_FOUND":
            issues.append(
                issue(
                    "error",
                    "RECOMMENDATION_NOVELTY_NOT_CLEARED",
                    path,
                    "recommended exact version requires CANDIDATE_NO_MATERIAL_OVERLAP_FOUND",
                )
            )
        gates = normalized_gate_record(record)
        missing = sorted(set(GATE_ALIASES) - set(gates))
        if missing:
            issues.append(
                issue(
                    "error",
                    "RECOMMENDATION_GATES_MISSING",
                    path,
                    f"missing gates: {', '.join(missing)}",
                )
            )
        expected = {
            "OCCUPANCY": "UNOCCUPIED",
            "FRONTIER_VALUE": "PASS",
            "CONTRIBUTION": "PASS",
            "FEASIBLE": "PASS",
        }
        for gate_name, expected_value in expected.items():
            value = gates.get(gate_name)
            if value is not None and str(value).upper() != expected_value:
                issues.append(
                    issue(
                        "error",
                        "RECOMMENDATION_GATE_FAILED",
                        path,
                        f"{gate_name} must be {expected_value}, got {value}",
                    )
                )
        if str(gates.get("RESOLUTION", "")).upper() == "INCONCLUSIVE":
            issues.append(
                issue(
                    "error",
                    "RECOMMENDATION_GATE_INCONCLUSIVE",
                    path,
                    "RESOLUTION may not be INCONCLUSIVE for a recommendation",
                )
            )
        if has_unresolved_fatal_risk(record):
            issues.append(
                issue(
                    "error",
                    "RECOMMENDATION_FATAL_RISK",
                    path,
                    "recommended version has an unresolved fatal risk",
                )
            )
        variant = str(record.get("variant_type", record.get("lineage_type", "root"))).lower()
        if variant in {"rescue", "continuation"}:
            review_passed = record.get("independent_review_passed") is True or str(
                record.get("final_review_status", "")
            ).upper() == "PASS"
            if not review_passed:
                issues.append(
                    issue(
                        "error",
                        "RECOMMENDATION_REVIEW_MISSING",
                        path,
                        f"recommended {variant} requires independent final review",
                    )
                )


def used_count(budget: dict[str, Any]) -> int | None:
    if isinstance(budget.get("used"), int) and not isinstance(budget.get("used"), bool):
        return budget["used"]
    if isinstance(budget.get("used_ids"), list):
        return len(set(str(item) for item in budget["used_ids"]))
    return None


def validate_manifest(
    run_dir: Path, manifest: dict[str, Any], issues: list[dict[str, str]]
) -> None:
    if manifest.get("schema_version") != SCHEMA_VERSION:
        issues.append(
            issue(
                "error",
                "SCHEMA_VERSION",
                "run.json.schema_version",
                f"expected {SCHEMA_VERSION}",
            )
        )
    if manifest.get("skill") != SKILL_NAME:
        issues.append(issue("error", "SKILL_NAME", "run.json.skill", f"expected {SKILL_NAME}"))
    phase = manifest.get("phase")
    if phase not in PHASES:
        issues.append(issue("error", "PHASE_INVALID", "run.json.phase", f"unknown phase {phase!r}"))
        return
    mode = manifest.get("mode")
    if mode not in {"staged", "full_scan"}:
        issues.append(issue("error", "MODE_INVALID", "run.json.mode", f"unknown mode {mode!r}"))

    budgets = manifest.get("budgets")
    if not isinstance(budgets, dict):
        issues.append(issue("error", "BUDGETS_MISSING", "run.json.budgets", "budgets must be an object"))
    else:
        for name, budget in budgets.items():
            path = f"run.json.budgets.{name}"
            if not isinstance(budget, dict):
                issues.append(issue("error", "BUDGET_INVALID", path, "budget must be an object"))
                continue
            limit = budget.get("limit")
            used = used_count(budget)
            if not isinstance(limit, int) or isinstance(limit, bool) or limit < 0:
                issues.append(issue("error", "BUDGET_LIMIT_INVALID", path, "limit must be non-negative integer"))
            if used is None or used < 0:
                issues.append(issue("error", "BUDGET_USED_INVALID", path, "used count is invalid"))
            elif isinstance(limit, int) and used > limit:
                issues.append(
                    issue("error", "BUDGET_EXCEEDED", path, f"used {used} exceeds limit {limit}")
                )
        deep_limit = budgets.get("deep_checks", {}).get("limit") if isinstance(budgets.get("deep_checks"), dict) else None
        if mode == "staged" and isinstance(deep_limit, int) and deep_limit > 6:
            issues.append(
                issue(
                    "error",
                    "STAGED_DEEP_CHECK_LIMIT",
                    "run.json.budgets.deep_checks.limit",
                    "staged mode permits at most 6 deep-check slots",
                )
            )

    phase_index = PHASES.index(phase)
    checkpoints = manifest.get("checkpoints", {})
    if not isinstance(checkpoints, dict):
        issues.append(
            issue("error", "CHECKPOINTS_INVALID", "run.json.checkpoints", "checkpoints must be an object")
        )
        return
    for label, checkpoint_phase in CHECKPOINT_PHASE.items():
        record = checkpoints.get(label, {})
        if not isinstance(record, dict):
            issues.append(
                issue("error", "CHECKPOINT_INVALID", f"run.json.checkpoints.{label}", "must be an object")
            )
            continue
        reached = phase_index >= PHASES.index(checkpoint_phase)
        if reached:
            for relative in CHECKPOINT_ARTIFACTS[label]:
                validate_checkpoint_artifact(run_dir, relative, issues)
        left_checkpoint = phase_index > PHASES.index(checkpoint_phase)
        if left_checkpoint and record.get("status") != "approved":
            issues.append(
                issue(
                    "error",
                    "CHECKPOINT_CHAIN_BROKEN",
                    f"run.json.checkpoints.{label}",
                    f"checkpoint {label} must remain approved after advancing beyond it",
                )
            )
        if record.get("status") == "approved":
            try:
                current_digest, files = artifact_digest(run_dir, record.get("files", ()))
            except RunctlError as exc:
                issues.append(
                    issue("error", "CHECKPOINT_ARTIFACT_MISSING", f"checkpoint {label}", str(exc))
                )
                continue
            if not files or set(files) != set(CHECKPOINT_ARTIFACTS[label]):
                issues.append(
                    issue(
                        "error",
                        "CHECKPOINT_FILE_SET_INVALID",
                        f"run.json.checkpoints.{label}",
                        "approval must bind the complete checkpoint artifact set",
                    )
                )
            if current_digest != record.get("artifact_hash"):
                issues.append(
                    issue(
                        "error",
                        "CHECKPOINT_STALE",
                        f"run.json.checkpoints.{label}",
                        "approved artifacts changed; invalidate downstream work and approve again",
                    )
                )
    if phase == "complete":
        if checkpoints.get("D", {}).get("status") != "approved":
            issues.append(
                issue("error", "COMPLETE_WITHOUT_D", "run.json.phase", "completion requires checkpoint D approval")
            )
        for relative in ("final/report.json", "final/report.md"):
            validate_checkpoint_artifact(run_dir, relative, issues)


def validate_run(run_dir: Path, strict: bool = False) -> dict[str, Any]:
    run_dir = run_dir.resolve()
    documents, issues = collect_documents(run_dir)
    manifest_document = next((doc for path, doc in documents if path == "run.json"), None)
    if isinstance(manifest_document, dict):
        validate_manifest(run_dir, manifest_document, issues)
    else:
        issues.append(issue("error", "MANIFEST_MISSING", "run.json", "run manifest is missing or invalid"))

    records = candidate_records(documents)
    validate_candidate_conflicts(records, issues)
    validate_verdict_mappings(documents, issues)
    validate_direction_closure(documents, issues)
    validate_lineages(records, issues)
    validate_recommendations(documents, records, issues)

    if strict:
        for item in issues:
            if item["level"] == "warning":
                item["level"] = "error"
    errors = sum(item["level"] == "error" for item in issues)
    warnings = sum(item["level"] == "warning" for item in issues)
    return {
        "ok": errors == 0,
        "run_dir": str(run_dir),
        "errors": errors,
        "warnings": warnings,
        "issues": issues,
    }


def ensure_command_valid(run_dir: Path) -> dict[str, Any]:
    manifest = load_manifest(run_dir)
    result = validate_run(run_dir)
    if not result["ok"]:
        first = result["issues"][0]
        raise RunctlError(f"run is invalid: {first['code']} at {first['path']}: {first['message']}")
    return manifest


def next_action(manifest: dict[str, Any]) -> str:
    phase = manifest.get("phase")
    actions = {
        "initialized": "transition to map_frontiers",
        "map_frontiers": "write stages 01-02, then transition to checkpoint_a",
        "checkpoint_a": "approve A, then transition to candidate_generation",
        "candidate_generation": "write stage 03, then transition to checkpoint_b",
        "checkpoint_b": "approve B, then transition to deep_check_gate",
        "deep_check_gate": "write stages 04-05, then transition to checkpoint_c",
        "checkpoint_c": "approve C, then transition to review_evolution_decision",
        "review_evolution_decision": "write stages 06-07 and final report, then transition to checkpoint_d",
        "checkpoint_d": "approve D, then transition to complete",
        "complete": "run is complete",
    }
    return actions.get(str(phase), "repair invalid phase")


def approve_checkpoint(
    run_dir: Path,
    manifest: dict[str, Any],
    label: str,
    actor: str,
    note: str | None,
) -> dict[str, Any]:
    label = label.upper()
    expected_phase = CHECKPOINT_PHASE.get(label)
    if expected_phase is None:
        raise RunctlError(f"unknown checkpoint {label!r}; choose A, B, C, or D")
    if manifest.get("phase") != expected_phase:
        raise RunctlError(
            f"checkpoint {label} can be approved only in {expected_phase}; current phase is {manifest.get('phase')}"
        )
    digest, files = artifact_digest(run_dir, CHECKPOINT_ARTIFACTS[label])
    approved_at = utc_now()
    record = {
        "status": "approved",
        "approved_at": approved_at,
        "approved_by": actor,
        "artifact_hash": digest,
        "files": files,
    }
    if note:
        record["note"] = note
    manifest.setdefault("checkpoints", {})[label] = record
    add_history(manifest, "checkpoint_approved", checkpoint=label, actor=actor, artifact_hash=digest)
    save_manifest(run_dir, manifest)
    atomic_write_json(run_dir / "checkpoints" / f"{label}.approval.json", record)
    return record


def cmd_init(args: argparse.Namespace) -> int:
    run_dir = Path(args.run_dir).resolve()
    if manifest_path(run_dir).exists():
        raise RunctlError(f"run already exists: {run_dir}")
    if args.mode == "staged" and args.max_deep_checks > 6:
        raise RunctlError("staged mode permits at most 6 deep-check slots")
    for directory in ("stages", "checkpoints", "final", "logs"):
        (run_dir / directory).mkdir(parents=True, exist_ok=True)
    now = utc_now()
    manifest = {
        "schema_version": SCHEMA_VERSION,
        "skill": SKILL_NAME,
        "run_id": args.run_id or run_dir.name,
        "topic": args.topic,
        "mode": args.mode,
        "phase": "initialized",
        "created_at": now,
        "updated_at": now,
        "budgets": {
            "opportunity_clusters": {"limit": args.max_clusters, "used_ids": []},
            "papers": {"limit": args.max_papers, "used_ids": []},
            "queries": {"limit": args.max_queries, "used": 0},
            "deep_checks": {"limit": args.max_deep_checks, "used_ids": []},
            "continuation_drafts": {"limit": args.max_continuations, "used_ids": []},
        },
        "checkpoints": {label: {"status": "pending"} for label in "ABCD"},
        "history": [{"at": now, "event": "run_initialized", "mode": args.mode}],
    }
    atomic_write_json(manifest_path(run_dir), manifest)
    print(json_dump({"ok": True, "run_dir": str(run_dir), "phase": "initialized"}), end="")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    run_dir = Path(args.run_dir).resolve()
    manifest = load_manifest(run_dir)
    result = validate_run(run_dir)
    payload = {
        "ok": result["ok"],
        "run_dir": str(run_dir),
        "run_id": manifest.get("run_id"),
        "topic": manifest.get("topic"),
        "mode": manifest.get("mode"),
        "phase": manifest.get("phase"),
        "next_action": next_action(manifest),
        "budgets": manifest.get("budgets"),
        "checkpoints": manifest.get("checkpoints"),
        "errors": result["errors"],
        "warnings": result["warnings"],
    }
    if args.json:
        print(json_dump(payload), end="")
    else:
        print(f"run: {payload['run_id']} ({payload['mode']})")
        print(f"phase: {payload['phase']}")
        print(f"next: {payload['next_action']}")
        print(f"validation: {payload['errors']} error(s), {payload['warnings']} warning(s)")
    return 0 if result["ok"] else 1


def cmd_approve(args: argparse.Namespace) -> int:
    run_dir = Path(args.run_dir).resolve()
    manifest = ensure_command_valid(run_dir)
    record = approve_checkpoint(run_dir, manifest, args.checkpoint, args.actor, args.note)
    print(json_dump({"ok": True, "checkpoint": args.checkpoint.upper(), **record}), end="")
    return 0


def cmd_transition(args: argparse.Namespace) -> int:
    run_dir = Path(args.run_dir).resolve()
    manifest = ensure_command_valid(run_dir)
    current = manifest["phase"]
    current_index = PHASES.index(current)
    if current == "complete":
        raise RunctlError("run is already complete")
    target = args.target or PHASES[current_index + 1]
    if target not in PHASES:
        raise RunctlError(f"unknown target phase {target!r}")
    if PHASES.index(target) != current_index + 1:
        raise RunctlError(f"only the next phase is legal: {PHASES[current_index + 1]}")

    if current in CHECKPOINT_FOR_PHASE:
        label = CHECKPOINT_FOR_PHASE[current]
        checkpoint = manifest.get("checkpoints", {}).get(label, {})
        if checkpoint.get("status") != "approved":
            if manifest.get("mode") == "full_scan":
                approve_checkpoint(run_dir, manifest, label, "full_scan_policy", "pre-authorized full scan")
                manifest = load_manifest(run_dir)
            else:
                raise RunctlError(f"approve checkpoint {label} before leaving {current}")

    if target in CHECKPOINT_FOR_PHASE:
        label = CHECKPOINT_FOR_PHASE[target]
        artifact_digest(run_dir, CHECKPOINT_ARTIFACTS[label])
        # Decode and semantically validate all artifacts before freezing a checkpoint.
        prospective = dict(manifest)
        prospective["phase"] = target
        original_phase = manifest["phase"]
        manifest["phase"] = target
        save_manifest(run_dir, manifest)
        result = validate_run(run_dir)
        if not result["ok"]:
            manifest["phase"] = original_phase
            add_history(manifest, "transition_rejected", target=target, errors=result["errors"])
            save_manifest(run_dir, manifest)
            first = result["issues"][0]
            raise RunctlError(
                f"cannot enter {target}: {first['code']} at {first['path']}: {first['message']}"
            )
        manifest = load_manifest(run_dir)
    if target == "complete":
        for relative in ("final/report.json", "final/report.md"):
            if not (run_dir / relative).is_file():
                raise RunctlError(f"completion artifact is missing: {relative}")

    # Never allow a corrupted manifest to bypass an earlier checkpoint.
    target_index = PHASES.index(target)
    for label, checkpoint_phase in CHECKPOINT_PHASE.items():
        if target_index > PHASES.index(checkpoint_phase):
            if manifest.get("checkpoints", {}).get(label, {}).get("status") != "approved":
                raise RunctlError(f"checkpoint approval chain is broken at {label}")

    manifest["phase"] = target
    add_history(manifest, "phase_transition", source=current, target=target)
    save_manifest(run_dir, manifest)
    print(json_dump({"ok": True, "source": current, "phase": target, "next_action": next_action(manifest)}), end="")
    return 0


def cmd_resume(args: argparse.Namespace) -> int:
    run_dir = Path(args.run_dir).resolve()
    manifest = load_manifest(run_dir)
    result = validate_run(run_dir)
    approved: list[str] = []
    for label in "ABCD":
        if manifest.get("checkpoints", {}).get(label, {}).get("status") != "approved":
            break
        approved.append(label)
    payload = {
        "ok": result["ok"],
        "run_id": manifest.get("run_id"),
        "phase": manifest.get("phase"),
        "last_approved_checkpoint": approved[-1] if approved else None,
        "next_action": next_action(manifest),
        "errors": result["errors"],
        "issues": result["issues"] if not result["ok"] else [],
    }
    print(json_dump(payload), end="")
    return 0 if result["ok"] else 1


def cmd_consume(args: argparse.Namespace) -> int:
    run_dir = Path(args.run_dir).resolve()
    manifest = ensure_command_valid(run_dir)
    budgets = manifest["budgets"]
    if args.kind not in budgets:
        raise RunctlError(f"unknown budget {args.kind!r}")
    budget = budgets[args.kind]
    if "used" in budget:
        if args.count < 1:
            raise RunctlError("count must be positive")
        proposed = budget["used"] + args.count
        if proposed > budget["limit"]:
            raise RunctlError(f"{args.kind} budget exceeded: {proposed} > {budget['limit']}")
        budget["used"] = proposed
        consumed: Any = args.count
    else:
        if not args.id:
            raise RunctlError(f"--id is required for {args.kind}")
        used_ids = budget.setdefault("used_ids", [])
        if args.id not in used_ids:
            if len(used_ids) + 1 > budget["limit"]:
                raise RunctlError(f"{args.kind} budget exhausted")
            used_ids.append(args.id)
        consumed = args.id
    add_history(manifest, "budget_consumed", budget=args.kind, value=consumed)
    save_manifest(run_dir, manifest)
    print(json_dump({"ok": True, "budget": args.kind, "state": budget}), end="")
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    result = validate_run(Path(args.run_dir), strict=args.strict)
    if args.json:
        print(json_dump(result), end="")
    else:
        print(f"validation: {result['errors']} error(s), {result['warnings']} warning(s)")
        for item in result["issues"]:
            print(f"{item['level'].upper()} {item['code']} {item['path']}: {item['message']}")
    return 0 if result["ok"] else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="create a persistent run directory")
    init_parser.add_argument("run_dir")
    init_parser.add_argument("--run-id")
    init_parser.add_argument("--topic", required=True)
    init_parser.add_argument("--mode", choices=("staged", "full_scan"), default="staged")
    init_parser.add_argument("--max-clusters", type=int, default=8)
    init_parser.add_argument("--max-papers", type=int, default=50)
    init_parser.add_argument("--max-queries", type=int, default=120)
    init_parser.add_argument("--max-deep-checks", type=int, default=6)
    init_parser.add_argument("--max-continuations", type=int, default=4)
    init_parser.set_defaults(func=cmd_init)

    status_parser = subparsers.add_parser("status", help="show phase, budgets, and next action")
    status_parser.add_argument("run_dir")
    status_parser.add_argument("--json", action="store_true")
    status_parser.set_defaults(func=cmd_status)

    approve_parser = subparsers.add_parser("approve", help="approve and hash-bind the current checkpoint")
    approve_parser.add_argument("run_dir")
    approve_parser.add_argument("checkpoint", choices=tuple("ABCD") + tuple("abcd"))
    approve_parser.add_argument("--actor", default="user")
    approve_parser.add_argument("--note")
    approve_parser.set_defaults(func=cmd_approve)

    transition_parser = subparsers.add_parser("transition", help="move exactly one phase forward")
    transition_parser.add_argument("run_dir")
    transition_parser.add_argument("target", nargs="?", choices=PHASES)
    transition_parser.set_defaults(func=cmd_transition)

    resume_parser = subparsers.add_parser("resume", help="verify state and print the safe continuation point")
    resume_parser.add_argument("run_dir")
    resume_parser.set_defaults(func=cmd_resume)

    consume_parser = subparsers.add_parser("consume", help="consume a non-refundable run budget")
    consume_parser.add_argument("run_dir")
    consume_parser.add_argument(
        "kind",
        choices=("opportunity_clusters", "papers", "queries", "deep_checks", "continuation_drafts"),
    )
    consume_parser.add_argument("--id")
    consume_parser.add_argument("--count", type=int, default=1)
    consume_parser.set_defaults(func=cmd_consume)

    validate_parser = subparsers.add_parser("validate", help="validate state and artifact invariants")
    validate_parser.add_argument("run_dir")
    validate_parser.add_argument("--strict", action="store_true")
    validate_parser.add_argument("--json", action="store_true")
    validate_parser.set_defaults(func=cmd_validate)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except RunctlError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
