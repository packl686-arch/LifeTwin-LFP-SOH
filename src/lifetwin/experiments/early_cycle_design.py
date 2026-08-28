from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.data.integrity import canonical_json_sha256


EXPERIMENT_DESIGN_SCHEMA_VERSION = "lifetwin.early_cycle_experiment_design.v0.1"
REQUIRED_MODEL_IDS = frozenset(
    {
        "source_observed_median",
        "ridge_early_features",
        "elastic_net_early_features",
        "random_forest_early_features",
        "hist_gradient_boosting_early_features",
        "gaussian_process_early_features",
        "lognormal_aft_early_features",
        "lstm_soh_sequence",
        "tcn_soh_sequence",
        "batterylife_cyclepatch_replication",
    }
)
REQUIRED_SELECTIVE_METHODS = frozenset(
    {
        "no_rejection",
        "random_rejection",
        "uncertainty_only",
        "domain_only",
        "ambiguity_only",
        "joint_ambiguity_domain_uncertainty",
    }
)


class ExperimentDesignError(ValueError):
    """Raised when the pre-training experiment design has changed."""


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _mapping(value: object, *, context: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ExperimentDesignError(f"{context} must be an object")
    return value


def load_experiment_design_lock(path: str | Path) -> dict[str, Any]:
    artifact_path = Path(path)
    design = json.loads(artifact_path.read_text(encoding="utf-8"))
    expected_fields = {
        "schema_version",
        "lock_id",
        "generated_at_utc",
        "status",
        "upstream_artifacts",
        "study_settings",
        "landmarks_and_cohorts",
        "feature_contract",
        "model_candidate_grid",
        "split_and_selection",
        "metrics",
        "selective_prediction",
        "intervals",
        "random_seeds",
        "hypothesis_decisions",
        "stop_conditions",
        "implementation_status",
        "authorization",
        "lock_content_sha256",
    }
    if set(design) != expected_fields:
        raise ExperimentDesignError("experiment design fields changed")
    payload = dict(design)
    content_sha256 = payload.pop("lock_content_sha256")
    if not isinstance(content_sha256, str) or (
        canonical_json_sha256(payload) != content_sha256
    ):
        raise ExperimentDesignError("experiment design content hash changed")
    if design["schema_version"] != EXPERIMENT_DESIGN_SCHEMA_VERSION:
        raise ExperimentDesignError("experiment design schema changed")
    if design["status"] != "design_frozen_implementation_incomplete_training_no_go":
        raise ExperimentDesignError("experiment design status changed")

    upstream = _mapping(design["upstream_artifacts"], context="upstream artifacts")
    if upstream.get("development_release_plan_file_sha256") != (
        "c9ef4f5e66c6a48285045ba23be77a05b41363116a423f8318b99f21232a8ed6"
    ):
        raise ExperimentDesignError("development release plan identity changed")
    settings = _mapping(design["study_settings"], context="study settings")
    if settings.get("primary_setting") != "LODO-zero-label":
        raise ExperimentDesignError("primary study setting changed")
    if settings.get("process_sealed_setting") != (
        "process-sealed-retrospective-holdout"
    ):
        raise ExperimentDesignError("process-sealed setting changed")

    landmarks = _mapping(
        design["landmarks_and_cohorts"], context="landmarks and cohorts"
    )
    if landmarks.get("primary_landmarks") != [50, 100]:
        raise ExperimentDesignError("primary landmarks changed")
    if landmarks.get("primary_point_evaluation_population") != (
        "observed_L80_after_landmark_complete_cases"
    ):
        raise ExperimentDesignError("primary evaluation population changed")
    if landmarks.get("right_censored_policy") != (
        "retain_for_AFT_and_censoring_sensitivity_never_extrapolate"
    ):
        raise ExperimentDesignError("right-censoring policy changed")

    models = design["model_candidate_grid"]
    if not isinstance(models, list):
        raise ExperimentDesignError("model candidate grid must be a list")
    model_ids = [item.get("model_id") for item in models if isinstance(item, Mapping)]
    if len(model_ids) != len(models) or set(model_ids) != REQUIRED_MODEL_IDS:
        raise ExperimentDesignError("model candidate inventory changed")
    if len(model_ids) != len(set(model_ids)):
        raise ExperimentDesignError("model candidate IDs must be unique")

    split = _mapping(design["split_and_selection"], context="split and selection")
    folds = split.get("development_family_lodo_folds")
    if not isinstance(folds, list) or {
        item.get("fold_id") for item in folds if isinstance(item, Mapping)
    } != {"DEV_LODO_MATR_FAMILY", "DEV_LODO_ISU_FAMILY"}:
        raise ExperimentDesignError("development LODO folds changed")
    if split.get("target_labels_used_for_model_or_threshold_selection") is not False:
        raise ExperimentDesignError("target-label selection firewall changed")

    metrics = _mapping(design["metrics"], context="metrics")
    if metrics.get("primary_point_risk") != "absolute_natural_log_L80_error":
        raise ExperimentDesignError("primary point risk changed")
    if metrics.get("aggregation") != "campaign_macro_equal_weight":
        raise ExperimentDesignError("metric aggregation changed")

    selective = _mapping(
        design["selective_prediction"], context="selective prediction"
    )
    if set(selective.get("method_ids", [])) != REQUIRED_SELECTIVE_METHODS:
        raise ExperimentDesignError("selective method inventory changed")
    if selective.get("target_selective_coverage") != 0.8:
        raise ExperimentDesignError("target selective coverage changed")
    if selective.get("target_accept_count_rule") != "max(1,floor(0.8*n))":
        raise ExperimentDesignError("target accept-count rule changed")
    if selective.get("aurc_rule") != "mean_prefix_risk_for_k_1_through_n":
        raise ExperimentDesignError("AURC rule changed")
    if selective.get("random_rejection_permutations") != 1000:
        raise ExperimentDesignError("random rejection count changed")

    intervals = _mapping(design["intervals"], context="intervals")
    if intervals.get("primary_nominal_coverage") != 0.9:
        raise ExperimentDesignError("interval nominal coverage changed")
    if intervals.get("zero_label_formal_coverage_claim_allowed") is not False:
        raise ExperimentDesignError("zero-label interval claim boundary changed")

    seeds = _mapping(design["random_seeds"], context="random seeds")
    model_seeds = seeds.get("model_repetition_seeds")
    if (
        not isinstance(model_seeds, list)
        or len(model_seeds) != 5
        or len(set(model_seeds)) != 5
    ):
        raise ExperimentDesignError("model repetition seeds changed")
    if any(isinstance(value, bool) or not isinstance(value, int) for value in model_seeds):
        raise ExperimentDesignError("model repetition seeds must be integers")

    hypotheses = _mapping(
        design["hypothesis_decisions"], context="hypothesis decisions"
    )
    if hypotheses.get("H3_status") != "blocked_no_role_locked_target":
        raise ExperimentDesignError("H3 eligibility changed")
    authorization = _mapping(design["authorization"], context="authorization")
    if any(value is not False for value in authorization.values()):
        raise ExperimentDesignError("experiment design cannot authorize execution")
    return design


def validate_experiment_design_lock(path: str | Path) -> dict[str, object]:
    artifact_path = Path(path)
    try:
        design = load_experiment_design_lock(artifact_path)
        implementation = _mapping(
            design["implementation_status"], context="implementation status"
        )
        project_root = artifact_path.resolve().parents[2]
        expected_metric_hash = implementation.get(
            "selective_evaluation_file_sha256"
        )
        metric_path = project_root / "src/lifetwin/evaluation/selective.py"
        if _sha256_file(metric_path) != expected_metric_hash:
            raise ExperimentDesignError("selective evaluation code changed")
        missing_model_implementations = implementation.get(
            "missing_required_model_implementations"
        )
        if not isinstance(missing_model_implementations, list):
            raise ExperimentDesignError("missing-model inventory changed")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return {
            "status": "invalid",
            "machine_design_valid": False,
            "issues": [str(exc)],
            "training_authorized_by_validation": False,
        }
    return {
        "status": "valid_design_implementation_incomplete",
        "machine_design_valid": True,
        "issues": [],
        "missing_required_model_implementations": missing_model_implementations,
        "training_authorized_by_validation": False,
        "holdout_input_open_authorized": False,
        "holdout_truth_release_authorized": False,
        "holdout_scoring_authorized": False,
    }
