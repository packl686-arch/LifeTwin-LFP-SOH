"""Publish the A72R2 prospective RWTH score as one append-only current view.

The absolute-L80 comparability gate remains closed.  This transaction adds the
separate source-specific pairwise development result and the prospective,
process-sealed RWTH internal holdout score without relabelling it external or
blinded validation.
"""

from __future__ import annotations

import hashlib
import json
import os
import secrets
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
RESEARCH = ROOT / "research" / "early_cycle_shift"
OUTPUTS = RESEARCH / "q1_v2_outputs"
PROTOCOLS = RESEARCH / "q1_protocol_v2"
REPRO = RESEARCH / "reproducibility"
STATE_ID = "A72R2_RWTH_HOLDOUT_SCORE_COMPLETE_20260828"
RUN_ID = "A72R2_RWTH_ENDPOINT_QUALIFICATION_AND_HOLDOUT_SCORE_A1_20260828"
MODEL_RUN_ID = "A67_FINAL_FOUR_SOURCE_MODEL_A1_20260828"
COMMITMENT_RUN_ID = "A71R3_RWTH_PREFIX_PREDICTION_COMMITMENT_A1_20260828"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def atomic(path: Path, content: str) -> None:
    if path.exists():
        raise RuntimeError(f"refusing to overwrite existing artifact: {path}")
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(content, encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def dump(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def main() -> int:
    now = datetime.now(timezone.utc)
    local = now.astimezone()
    status_time = local.isoformat(timespec="microseconds")
    score_dir = OUTPUTS / "rwth_a72r2"
    audit_path = REPRO / "A72R2_RWTH_HOLDOUT_SCORE_SEMANTIC_VALIDATION_20260828.json"
    aggregate_path = score_dir / "rwth_endpoint_qualification_and_holdout_score.json"
    complete_path = score_dir / "COMPLETE.json"
    manifest_path = score_dir / "PAYLOAD_MANIFEST.json"
    commitment_dir = OUTPUTS / "a71r3_rwth_prefix_prediction_commitment_a1"
    model_dir = OUTPUTS / "a67_final_four_source_model_a1"
    if not all(path.is_file() for path in (audit_path, aggregate_path, complete_path, manifest_path)):
        raise RuntimeError("A72R2 terminal or semantic-audit artifacts are missing")

    protocol_id = "LIFETWIN_Q1_V2_1_A35R1_20260825"
    chain = "e630317c20d3acb90dfb936791a4f652be7eb8eef25998f2fe6121c185251180"
    audit_rel = "research/early_cycle_shift/reproducibility/A72R2_RWTH_HOLDOUT_SCORE_SEMANTIC_VALIDATION_20260828.json"
    score_rel = "research/early_cycle_shift/q1_v2_outputs/rwth_a72r2"
    model_rel = "research/early_cycle_shift/q1_v2_outputs/a67_final_four_source_model_a1/final_model_commitment.json"

    evidence = {
        "run_id": RUN_ID,
        "source_family_id": "RWTH_NMC",
        "role": "prospective_process_sealed_internal_holdout",
        "total_cells": 48,
        "at_risk_count": 48,
        "interval_event_count": 48,
        "right_censored_count": 0,
        "accepted_pair_count": 818,
        "identifiable_pair_count": 603,
        "unidentifiable_pair_count": 215,
        "primary_accuracy": 0.9535655058043118,
        "primary_auc": 0.9871619685716175,
        "random_forest_accuracy": 0.9519071310116086,
        "random_forest_auc": 0.9797677032596478,
        "direct_pos5_accuracy": 0.9535655058043118,
        "direct_pos5_auc": 0.9848698565226015,
        "coordinate": "valid CU/CUv2 2-A capacity-check ordinal",
        "physical_cycle_coordinate_established": False,
        "external_or_blinded_validation": False,
        "prediction_commitment_preceded_truth_access": True,
        "semantic_validator": audit_rel,
        "semantic_validator_sha256": sha256(audit_path),
        "score_aggregate": f"{score_rel}/rwth_endpoint_qualification_and_holdout_score.json",
        "score_aggregate_sha256": sha256(aggregate_path),
        "interpretation": "positive prospective internal holdout score; not external, blinded, or physical-cycle L80 validation",
    }

    base = {
        "schema_version": "lifetwin.current_state.v2.a72r2",
        "state_id": STATE_ID,
        "state_label": "A72R2 prospective RWTH internal holdout score complete; absolute-L80 comparability remains blocked",
        "status_time": status_time,
        "effective_protocol_id": protocol_id,
        "effective_protocol_chain_sha256": chain,
        "execution_status": "a72r2_rwth_holdout_score_complete",
        "in_flight_execution": None,
        "latest_completed_execution": RUN_ID,
        "latest_terminal_attempt": RUN_ID,
        "next_fixed_source": "new_comparable_development_family_not_yet_selected",
        "next_fixed_run_id": None,
        "training_authorized": False,
        "prediction_commitment_authorized": False,
        "holdout_numeric_access_authorized": False,
        "holdout_scoring_authorized": False,
        "source_endpoint_recertification_execution_authorized": True,
        "historical_analysis_eligible_comparable_development_families": 3,
        "current_analysis_eligible_comparable_development_families": 0,
        "corrected_endpoint_model_ready_development_families": 0,
        "interval_internal_holdout_families": 1,
        "historical_support_qualified_unique_source_families": 4,
        "current_generation_support_qualified_unique_source_families": 3,
        "source_specific_pairwise_development_model_families": 4,
        "source_specific_pairwise_model_run": MODEL_RUN_ID,
        "source_specific_pairwise_model_commitment_sha256": sha256(model_dir / "final_model_commitment.json"),
        "A71R3_prediction_commitment_run": COMMITMENT_RUN_ID,
        "A72R2_RWTH_holdout_score": evidence,
        "scientific_evidence_increased_by_pointer_update": True,
        "scientific_evidence_boundary": {
            "absolute_l80_cross_source_comparability": "blocked",
            "source_specific_pairwise_model": "completed_development_result; not LODO proof by itself",
            "rwth": "prospective_process_sealed_internal_holdout; not external/blinded validation",
            "tongji": "consumed prior failed holdout; not reused",
            "jcr_q1_readiness": "not_reached",
        },
        "historical_artifacts_preserved": True,
    }

    research = {
        **base,
        "scientific_source_gate": {
            "historical_support_qualified_development_families": 4,
            "historical_measurement_comparable_provisional_development_families": 3,
            "corrected_endpoint_model_ready_development_families": 0,
            "interval_internal_holdout_families": 1,
            "training_gate_passed": False,
        },
        "execution_timeline": {
            "latest_completed": RUN_ID,
            "latest_terminal": RUN_ID,
            "in_flight": None,
        },
        "A67_final_development_model": {
            "run_id": MODEL_RUN_ID,
            "training_families": ["FARASIS_COMMERCIAL_NMC", "MATR_A123_FASTCHARGE", "MICHIGAN_BATTERY_LAB_NMC", "UCONN_ISU_ILCC_AGING"],
            "training_performed_before_rwth": True,
            "rwth_used": False,
            "model_commitment_sha256": sha256(model_dir / "final_model_commitment.json"),
        },
    }
    execution = {
        **base,
        "current_effective_protocol": {"protocol_id": protocol_id, "effective_protocol_chain_sha256": chain},
        "scientific_status": {
            "training_authorized": False,
            "development_model_sealed": True,
            "rwth_truth_access_completed_after_commitment": True,
            "external_or_blinded_validation": False,
        },
        "A72R2_terminal_evidence": evidence,
    }
    source = {
        **base,
        "formal_training_authorized": False,
        "counts": {
            "support_qualified_development_families": 4,
            "unique_support_qualified_source_families": 4,
            "current_generation_support_qualified_source_families": 3,
            "historical_analysis_eligible_comparable_development_families": 3,
            "analysis_eligible_comparable_development_families": 0,
            "corrected_endpoint_model_ready_development_families": 0,
            "interval_recertified_process_sealed_internal_holdout_families": 1,
            "source_specific_pairwise_development_model_families": 4,
        },
        "A72R2_RWTH": evidence,
        "source_gate_decision": "pairwise source-specific development model and prospective RWTH internal holdout are positive; absolute-L80 cross-source comparability remains blocked",
    }
    endpoint = {
        **base,
        "endpoint_status": "A72R2_rwth_process_sealed_internal_holdout_score_complete",
        "source_status": {
            "MATR_A123_FASTCHARGE": "historical_source_specific_development_input",
            "MICHIGAN_BATTERY_LAB_NMC": "historical_source_specific_development_input",
            "UCONN_ISU_ILCC_AGING": "historical_source_specific_development_input",
            "FARASIS_COMMERCIAL_NMC": "historical_source_specific_development_input",
            "RWTH_NMC": "prospective_internal_holdout_scored",
        },
        "corrected_endpoint_model_ready_family_count": 0,
        "endpoint_model_ready_count_semantics": "absolute-L80-comparable endpoint only",
        "interval_internal_holdout_families": 1,
        "A72R2_RWTH": evidence,
    }

    names = {
        "research": f"CURRENT_RESEARCH_STATE_V2_1_{STATE_ID}.json",
        "execution": f"CURRENT_EXECUTION_STATUS_V2_1_{STATE_ID}.json",
        "source": f"CURRENT_SOURCE_GATE_STATUS_V2_1_{STATE_ID}.json",
        "endpoint": f"CURRENT_ENDPOINT_RECERTIFICATION_STATUS_V2_1_{STATE_ID}.json",
    }
    markdown = (
        "# LifeTwin current state | A72R2 RWTH prospective internal holdout complete\n\n"
        f"状态时间：`{status_time}`\n\n"
        "- A67 已在 RWTH 真值访问前锁定四来源 source-specific pairwise development model。\n"
        "- A71R3 先生成 48-cell prediction commitment；A72R2 随后读取 RWTH 端点并评分。\n"
        "- RWTH：48 total → 48 at risk → 48 interval events + 0 right-censored；603/818 accepted pairs 可识别。\n"
        "- primary accuracy=0.9536、AUC=0.9872；这是正向的过程封存内部留出结果，不是 external/blinded validation。\n"
        "- 当前 absolute-L80 cross-source comparable=0、corrected model-ready=0；source-specific pairwise model families=4。\n"
        "- 坐标是 valid CU/CUv2 2-A capacity-check ordinal，不声称 physical cycle 100；Tongji 不重复使用。\n"
        "- JCR Q1 仍未达到；下一步是新增可比开发来源与公平强基线/不确定性，而非继续扩张审计索引。\n"
    )
    md_names = {key: value[:-5] + ".md" for key, value in names.items()}
    paths = {
        "research": OUTPUTS / names["research"],
        "execution": OUTPUTS / names["execution"],
        "source": OUTPUTS / names["source"],
        "endpoint": OUTPUTS / names["endpoint"],
    }
    md_paths = {key: OUTPUTS / md_names[key] for key in names}
    for path, value in ((paths["research"], research), (paths["execution"], execution), (paths["source"], source), (paths["endpoint"], endpoint)):
        atomic(path, dump(value))
    for path in md_paths.values():
        atomic(path, markdown)

    evidence_map_json_name = "CURRENT_EVIDENCE_MAP_A72R2_RWTH_HOLDOUT_SCORE_20260828.json"
    evidence_map_md_name = "CURRENT_EVIDENCE_MAP_A72R2_RWTH_HOLDOUT_SCORE_20260828.md"
    evidence_map = {
        "schema_version": "lifetwin.current_evidence_map.v2.a72r2",
        "map_id": evidence_map_json_name[:-5],
        "status": "current_claim_governance_with_positive_internal_holdout",
        "generated_at": status_time,
        "supersedes": "CURRENT_EVIDENCE_MAP_A35R1_THREE_SOURCE_SUPPORT_20260826.json",
        "current_scientific_status": {
            "historical_analysis_eligible_comparable_development_families": 3,
            "current_analysis_eligible_comparable_development_families": 0,
            "corrected_endpoint_model_ready_development_families": 0,
            "source_specific_pairwise_development_model_families": 4,
            "interval_internal_holdout_families": 1,
            "strong_baseline_results_available": True,
            "v2_model_results_available": True,
            "tongji_individual_truth_opened": True,
            "jcr_q1_readiness": "not_reached",
        },
        "current_claims": [
            {"claim_id": "A67_FOUR_SOURCE_MODEL_SEALED", "evidence_status": "verified_development_model_commitment", "machine_evidence": f"{model_rel}", "machine_evidence_sha256": sha256(model_dir / "final_model_commitment.json"), "claim_boundary": "four source-specific pairwise development families; model sealed before RWTH truth; not absolute-L80 comparability or LODO by itself"},
            {"claim_id": "A72R2_RWTH_PROSPECTIVE_INTERNAL_HOLDOUT", "evidence_status": "verified_positive_process_sealed_internal_holdout", "machine_evidence": f"{score_rel}/rwth_endpoint_qualification_and_holdout_score.json", "machine_evidence_sha256": sha256(aggregate_path), "semantic_audit": audit_rel, "semantic_audit_sha256": sha256(audit_path), "claim_boundary": "48 at risk, 48 interval events, 0 right-censored; 603 identifiable pairs; primary accuracy 0.9536, AUC 0.9872; observation ordinal, not physical cycle L80; not external/blinded"},
            {"claim_id": "A72R2_SEMANTIC_RECOMPUTATION", "evidence_status": "verified_read_only_recomputation", "machine_evidence": audit_rel, "machine_evidence_sha256": sha256(audit_path), "claim_boundary": "payload hashes, commitment-before-truth ordering, endpoint flow and all three metrics independently recomputed"},
            {"claim_id": "A44R2_ABSOLUTE_COMPARABILITY_BOUNDARY", "evidence_status": "current_boundary", "machine_evidence": "research/early_cycle_shift/q1_v2_outputs/CURRENT_SOURCE_GATE_STATUS_V2_1_A35R1_A44R2_CURRENT_COMPARABLE_SEMANTICS_COMPLETE_20260826.json", "claim_boundary": "absolute-L80 comparable=0; source-specific pairwise route is separate estimand"},
        ],
        "forbidden_current_shortcuts": ["RWTH score as external/blinded validation", "observation ordinal as physical cycle 100", "A72R2 score as proof of absolute-L80 cross-source comparability", "Tongji reuse as unseen holdout"],
        "scientific_evidence_increased_by_map": True,
    }
    map_json_path = REPRO / evidence_map_json_name
    map_md_path = REPRO / evidence_map_md_name
    map_md = (
        "# Current evidence map | A72R2 RWTH positive internal holdout\n\n"
        f"状态时间：`{status_time}`\n\n"
        "A67 四来源 source-specific pairwise model 在 RWTH 真值访问前完成锁定；A71R3 先形成预测承诺，A72R2 随后评分。\n\n"
        "RWTH 结果：48 total → 48 at risk → 48 interval events + 0 right-censored；603/818 对可识别；primary accuracy 0.9536、AUC 0.9872。该结果是正向的过程封存内部留出，不是 external/blinded validation，也不建立 physical-cycle L80。\n\n"
        "当前 absolute-L80 cross-source comparable=0、corrected model-ready=0；四来源 pairwise development model 已存在。下一步转向新增可比开发来源、强基线、公平不确定性与稿件主结果。\n"
    )
    atomic(map_json_path, dump(evidence_map))
    atomic(map_md_path, map_md)

    protocol_path = PROTOCOLS / "PROTOCOL_CURRENT_POINTER.json"
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    protocol["current_state_status"] = "a72r2_rwth_holdout_score_complete"
    protocol["current_state_transition_id"] = STATE_ID
    protocol["latest_completed_execution"] = RUN_ID
    protocol["latest_terminal_attempt"] = RUN_ID
    protocol["in_flight_execution"] = None
    protocol["active_rwth_holdout_overlay"] = {
        "protocol_id": "LIFETWIN_Q1_V2_1_A72R2_RWTH_ENDPOINT_QUALIFICATION_AND_HOLDOUT_SCORE_20260828",
        "protocol_path": "PROTOCOL_V2_1_AMENDMENT_A72R2_RWTH_ENDPOINT_QUALIFICATION_AND_HOLDOUT_SCORE_20260828.json",
        "protocol_sha256": sha256(PROTOCOLS / "PROTOCOL_V2_1_AMENDMENT_A72R2_RWTH_ENDPOINT_QUALIFICATION_AND_HOLDOUT_SCORE_20260828.json"),
        "implementation_lock_path": "A72R2_RWTH_ENDPOINT_QUALIFICATION_AND_HOLDOUT_SCORE_IMPLEMENTATION_LOCK_20260828.json",
        "implementation_lock_sha256": sha256(PROTOCOLS / "A72R2_RWTH_ENDPOINT_QUALIFICATION_AND_HOLDOUT_SCORE_IMPLEMENTATION_LOCK_20260828.json"),
        "score_run_id": RUN_ID,
        "score_result_path": f"{score_rel}/rwth_endpoint_qualification_and_holdout_score.json",
        "score_result_sha256": sha256(aggregate_path),
        "role": "prospective_process_sealed_internal_holdout_not_external_or_blinded",
    }
    protocol["active_source_specific_model_overlay"] = {
        "model_run_id": MODEL_RUN_ID,
        "model_commitment_path": model_rel,
        "model_commitment_sha256": sha256(model_dir / "final_model_commitment.json"),
        "prediction_commitment_run_id": COMMITMENT_RUN_ID,
    }
    atomic(PROTOCOLS / f"PROTOCOL_CURRENT_POINTER_A72R2_{now.strftime('%Y%m%dT%H%M%SZ')}.json", dump(protocol))
    pointer_copy = PROTOCOLS / f"PROTOCOL_CURRENT_POINTER_A72R2_{now.strftime('%Y%m%dT%H%M%SZ')}.json"
    # The canonical pointer is a mutable pointer; publish it last among the
    # protocol views, after a separate copy has captured the exact bytes.
    canonical_protocol = PROTOCOLS / "PROTOCOL_CURRENT_POINTER.json"
    tmp = canonical_protocol.with_name(f".{canonical_protocol.name}.{os.getpid()}.tmp")
    tmp.write_text(dump(protocol), encoding="utf-8", newline="\n")
    os.replace(tmp, canonical_protocol)

    pointer_specs = {
        "CURRENT_RESEARCH_STATE_POINTER.json": (names["research"], md_names["research"], "current_state_json"),
        "EXECUTION_STATUS_CURRENT_POINTER.json": (names["execution"], md_names["execution"], "current_status_json"),
        "SOURCE_GATE_CURRENT_POINTER.json": (names["source"], md_names["source"], "current_status_json"),
        "ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json": (names["endpoint"], md_names["endpoint"], "current_status_json"),
    }
    for pointer_name, (json_name, md_name, json_field) in pointer_specs.items():
        pointer = json.loads((OUTPUTS / pointer_name).read_text(encoding="utf-8"))
        pointer[json_field] = json_name
        pointer["current_status_markdown" if json_field != "current_state_json" else "current_state_markdown"] = md_name
        pointer["execution_status"] = "a72r2_rwth_holdout_score_complete"
        pointer["in_flight_execution"] = None
        pointer["latest_completed_execution"] = RUN_ID
        pointer["latest_terminal_attempt"] = RUN_ID
        pointer["scientific_evidence_increased_by_pointer_update"] = True
        pointer.setdefault("sha256", {})[json_name] = sha256(paths[{"CURRENT_RESEARCH_STATE_POINTER.json":"research","EXECUTION_STATUS_CURRENT_POINTER.json":"execution","SOURCE_GATE_CURRENT_POINTER.json":"source","ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json":"endpoint"}[pointer_name]])
        pointer["sha256"][md_name] = sha256(md_paths[{"CURRENT_RESEARCH_STATE_POINTER.json":"research","EXECUTION_STATUS_CURRENT_POINTER.json":"execution","SOURCE_GATE_CURRENT_POINTER.json":"source","ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json":"endpoint"}[pointer_name]])
        tmp = (OUTPUTS / pointer_name).with_name(f".{pointer_name}.{os.getpid()}.tmp")
        tmp.write_text(dump(pointer), encoding="utf-8", newline="\n")
        os.replace(tmp, OUTPUTS / pointer_name)

    evidence_pointer = REPRO / "CURRENT_EVIDENCE_MAP_POINTER.json"
    ep = json.loads(evidence_pointer.read_text(encoding="utf-8"))
    ep.update({"current_map_json": f"research/early_cycle_shift/reproducibility/{evidence_map_json_name}", "current_map_markdown": f"research/early_cycle_shift/reproducibility/{evidence_map_md_name}", "json_sha256": sha256(map_json_path), "markdown_sha256": sha256(map_md_path), "scientific_evidence_increased_by_pointer_update": True})
    tmp = evidence_pointer.with_name(f".{evidence_pointer.name}.{os.getpid()}.tmp")
    tmp.write_text(dump(ep), encoding="utf-8", newline="\n")
    os.replace(tmp, evidence_pointer)

    current_status_path = RESEARCH / "CURRENT_STATUS.md"
    old_status = current_status_path.read_text(encoding="utf-8")
    status_append = (
        "\n\n## A72R2 current overlay (2026-08-28)\n\n"
        "- A67 在 RWTH 真值访问前锁定四来源 source-specific pairwise development model；A71R3 先提交预测承诺。\n"
        "- A72R2 已完成 RWTH 过程封存内部留出评分：48 total → 48 at risk → 48 interval events + 0 right-censored；603/818 对可识别。\n"
        "- 主模型 accuracy=0.9536、AUC=0.9872；RF accuracy=0.9519、AUC=0.9798；该结果不是 external/blinded validation。\n"
        "- 当前 absolute-L80 comparable=0、corrected model-ready=0；四来源 pairwise development model families=4；JCR Q1 仍未达到。\n"
        "- 坐标为 valid CU/CUv2 2-A capacity-check ordinal，不是 physical cycle 100；Tongji 不重复使用。\n"
    )
    atomic(RESEARCH / f"CURRENT_STATUS_A72R2_APPEND_{now.strftime('%Y%m%dT%H%M%SZ')}.md", status_append)
    # Keep the human entry point single and append the new immutable section.
    current_status_path.write_text(old_status + status_append, encoding="utf-8", newline="\n")

    current_files = {
        f"research/early_cycle_shift/{name}": sha256(path)
        for name, path in (
            ("CURRENT_STATUS.md", current_status_path),
            ("q1_v2_outputs/CURRENT_RESEARCH_STATE_POINTER.json", OUTPUTS / "CURRENT_RESEARCH_STATE_POINTER.json"),
            ("q1_v2_outputs/EXECUTION_STATUS_CURRENT_POINTER.json", OUTPUTS / "EXECUTION_STATUS_CURRENT_POINTER.json"),
            ("q1_v2_outputs/SOURCE_GATE_CURRENT_POINTER.json", OUTPUTS / "SOURCE_GATE_CURRENT_POINTER.json"),
            ("q1_v2_outputs/ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json", OUTPUTS / "ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json"),
            ("q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json", canonical_protocol),
            ("reproducibility/CURRENT_EVIDENCE_MAP_POINTER.json", evidence_pointer),
            ("reproducibility/" + evidence_map_json_name, map_json_path),
            ("reproducibility/" + evidence_map_md_name, map_md_path),
        )
    }
    transaction_name = f"A72R2_RWTH_HOLDOUT_SCORE_COMPLETE_{now.strftime('%Y%m%dT%H%M%SZ')}_CURRENT_STATE_TRANSACTION.json"
    transaction = {
        "schema_version": "lifetwin.current_state_transaction.v3.a72r2",
        "transition_id": STATE_ID,
        "commit_status": "committed",
        "protocol_id": protocol_id,
        "effective_protocol_chain_sha256": chain,
        "activation_commit_token": protocol["activation_commit_token"],
        "state_transition_commit_token": secrets.token_hex(24),
        "commit_pointer_written_last": True,
        "current_pointer_candidate_sha256": current_files,
        "current_files_sha256": current_files,
        "scientific_evidence_increased_by_commit_pointer": True,
        "immutable_output_sha256": {
            f"research/early_cycle_shift/q1_v2_outputs/rwth_a72r2/{name}": sha256(score_dir / name)
            for name in ("COMPLETE.json", "PAYLOAD_MANIFEST.json", "rwth_endpoint_qualification_and_holdout_score.json", "rwth_endpoint_ledger.jsonl", "rwth_accepted_pair_truth_and_scores.jsonl", "rwth_later_session_access_receipt.jsonl")
        } | {
            "research/early_cycle_shift/reproducibility/A72R2_RWTH_HOLDOUT_SCORE_SEMANTIC_VALIDATION_20260828.json": sha256(audit_path),
            model_rel: sha256(model_dir / "final_model_commitment.json"),
        },
        "prior_transaction_pointer_sha256": sha256(OUTPUTS / "CURRENT_STATE_TRANSACTION_POINTER.json"),
        "transaction_manifest": transaction_name,
        "note": "A72R2 positive prospective internal holdout; absolute-L80 comparability remains blocked; Tongji not reused",
    }
    transaction_path = OUTPUTS / transaction_name
    atomic(transaction_path, dump(transaction))
    transaction_pointer = {
        "schema_version": "lifetwin.current_state_transaction_pointer.v3.a72r2",
        "transition_id": STATE_ID,
        "transaction_manifest": transaction_name,
        "transaction_manifest_sha256": sha256(transaction_path),
        "commit_status": "committed",
        "protocol_id": protocol_id,
        "effective_protocol_chain_sha256": chain,
        "activation_commit_token": protocol["activation_commit_token"],
        "state_transition_commit_token": transaction["state_transition_commit_token"],
        "commit_pointer_written_last": True,
        "current_files_sha256": current_files,
        "current_pointer_candidate_sha256": current_files,
        "scientific_evidence_increased_by_commit_pointer": True,
        "state_label": base["state_label"],
        "latest_completed_execution": RUN_ID,
        "in_flight_execution": None,
    }
    tmp = (OUTPUTS / "CURRENT_STATE_TRANSACTION_POINTER.json").with_name(f".CURRENT_STATE_TRANSACTION_POINTER.json.{os.getpid()}.tmp")
    tmp.write_text(dump(transaction_pointer), encoding="utf-8", newline="\n")
    os.replace(tmp, OUTPUTS / "CURRENT_STATE_TRANSACTION_POINTER.json")
    print(dump({"status": "committed", "transition_id": STATE_ID, "transaction_manifest": transaction_name, "current_files": current_files}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
