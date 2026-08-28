from __future__ import annotations

import hashlib
import itertools
import json
import math
from pathlib import Path
from typing import Any, Mapping, Sequence

import joblib
import numpy as np
import pandas as pd

from lifetwin.data.development_release import (
    validate_development_release_package,
    validate_train_authorization,
)
from lifetwin.data.integrity import canonical_frame_sha256, canonical_json_sha256
from lifetwin.experiments.early_cycle_analysis_lock_v2 import (
    validate_analysis_code_supplement_lock_v2,
)
from lifetwin.experiments.early_cycle_design import load_experiment_design_lock
from lifetwin.experiments.early_cycle_execution_lock import (
    validate_authorized_execution_supplement_lock,
)
from lifetwin.experiments.early_cycle_h1 import (
    FROZEN_MODEL_SEEDS,
    H1_OUTCOME_COLUMNS,
    H1_SCHEMA_VERSION,
    H1_SCORE_COLUMNS,
    H1AnalysisError,
    evaluate_h1_development,
    risk_score_table_content_sha256,
)
from lifetwin.experiments.early_cycle_h2 import evaluate_h2_development
from lifetwin.experiments.early_cycle_h2_export import (
    H2_LODO_EXPORT_PREDICTION_COLUMNS,
    H2_TARGET_SCORE_EXPORT_COLUMNS,
    export_truth_free_lodo_to_h2,
)
from lifetwin.experiments.early_cycle_h2_source_scores import (
    H2_SOURCE_SCORE_COLUMNS,
    build_h2_source_scores,
)
from lifetwin.experiments.early_cycle_intervals import (
    calibrate_source_log_residual_interval,
)
from lifetwin.experiments.early_cycle_lodo import (
    LABEL_COLUMNS,
    LODO_PREDICTION_COLUMNS,
    _decision_bundle,
    run_development_family_lodo,
)
from lifetwin.experiments.early_cycle_model_grid import (
    CLASSICAL_MODEL_IDS,
    PREDICTION_COLUMNS,
)
from lifetwin.experiments.early_cycle_robustness_authorized import (
    AuthorizedPerturbationBundle,
    FixedSourcePredictor,
    evaluate_authorized_robustness_sensitivity,
    perturb_relative_retention_prefix,
    preflight_authorized_robustness,
)
from lifetwin.experiments.early_cycle_robustness import (
    FROZEN_ROBUSTNESS_SEEDS,
    ROBUSTNESS_SCENARIOS,
)
from lifetwin.experiments.early_cycle_robustness_reporting import (
    ROBUSTNESS_PREDICTION_COLUMNS,
    robustness_prediction_table_content_sha256,
)
from lifetwin.experiments.early_cycle_scores import build_selective_scores
from lifetwin.experiments.early_cycle_source_cv import (
    select_source_only_hyperparameters,
)
from lifetwin.features.early_cycle_landmark import (
    LANDMARK_ID_COLUMNS,
    SHARED_FEATURE_COLUMNS,
)
from lifetwin.features.early_cycle_relative_retention import (
    RELATIVE_RETENTION_RULE_ID,
    extract_relative_retention_landmark_features,
)


AUTHORIZED_RUN_SCHEMA_VERSION = "lifetwin.authorized_early_cycle_run.v0.1"
FROZEN_SPLIT_SEEDS = (
    2026082321,
    2026082322,
    2026082323,
    2026082324,
    2026082325,
)
FROZEN_TIE_BREAK_SEED = 2026082391
FROZEN_EXECUTABLE_MODEL_ORDER = (
    "source_observed_median",
    "ridge_early_features",
    "elastic_net_early_features",
    "random_forest_early_features",
    "hist_gradient_boosting_early_features",
    "gaussian_process_early_features",
    "lognormal_aft_early_features",
)
EXPECTED_PACKAGE_IDS = {
    "MATR_A123_FASTCHARGE": "matr_severson_fastcharge_2019_v0",
    "UCONN_ISU_ILCC_AGING": "isu_ilcc_2024_v0",
}
EXPECTED_AUTHORIZATION_CAMPAIGNS = (
    (
        "MATR_SEVERSON_FASTCHARGE_2019",
        "MATR_A123_FASTCHARGE",
        "a3314002b8522bca72cd74af14f92d9f3c236d705b7be39b4473a2cc7fb3caab",
    ),
    (
        "ISU_ILCC_2024",
        "UCONN_ISU_ILCC_AGING",
        "14791213639dc832727bd9d863e57a1ef6c3bcefb348c0a04c85066ec407d540",
    ),
)


class AuthorizedEarlyCycleRunError(ValueError):
    """Raised when an authorized real run drifts from its frozen inputs."""


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _write_json_new(path: Path, value: object) -> None:
    if path.exists():
        raise FileExistsError(f"refusing to overwrite existing artifact: {path}")
    path.write_text(
        json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def _write_csv_new(path: Path, frame: pd.DataFrame) -> None:
    if path.exists():
        raise FileExistsError(f"refusing to overwrite existing artifact: {path}")
    frame.to_csv(path, index=False, lineterminator="\n", mode="x")


def _read_json_with_content_hash(path: Path, hash_field: str) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    payload = dict(value)
    declared = payload.pop(hash_field, None)
    if canonical_json_sha256(payload) != declared:
        raise AuthorizedEarlyCycleRunError(f"content hash changed: {path.name}")
    return value


def authorization_receipts(
    *,
    train_authorization: str | Path,
    development_release_plan: str | Path,
    protocol_freeze_record: str | Path,
    analysis_lock_v2: str | Path,
    workspace_root: str | Path,
) -> tuple[dict[str, str], dict[str, str]]:
    """Validate every execution gate before any development label is read."""

    authorization_path = Path(train_authorization)
    plan_path = Path(development_release_plan)
    freeze_path = Path(protocol_freeze_record)
    analysis_path = Path(analysis_lock_v2)
    if authorization_path.name != "TRAIN_AUTHORIZATION.json":
        raise AuthorizedEarlyCycleRunError("TRAIN_AUTHORIZATION filename changed")
    analysis_validation = validate_analysis_code_supplement_lock_v2(
        analysis_path, workspace_root=workspace_root
    )
    if analysis_validation["status"] != "valid":
        raise AuthorizedEarlyCycleRunError(
            "analysis supplement V2 lock is invalid: "
            + "; ".join(analysis_validation["issues"])
        )
    plan_sha256 = sha256_file(plan_path)
    receipts = [
        validate_train_authorization(
            authorization_path,
            campaign_id=campaign_id,
            source_family_id=family_id,
            development_release_plan_sha256=plan_sha256,
            generator_sha256=generator_sha256,
        )
        for campaign_id, family_id, generator_sha256 in (
            EXPECTED_AUTHORIZATION_CAMPAIGNS
        )
    ]
    if receipts[0] != receipts[1]:
        raise AuthorizedEarlyCycleRunError(
            "campaign authorization receipts are not identical"
        )
    development_receipt = receipts[0]
    if development_receipt["protocol_freeze_record_sha256"] != sha256_file(
        freeze_path
    ):
        raise AuthorizedEarlyCycleRunError(
            "authorization no longer binds the protocol freeze record"
        )
    analysis_receipt = {
        **development_receipt,
        "analysis_code_supplement_lock_file_sha256": sha256_file(analysis_path),
    }
    return development_receipt, analysis_receipt


def _execution_receipt(
    analysis_receipt: Mapping[str, str],
    *,
    execution_lock: str | Path,
    workspace_root: str | Path,
) -> dict[str, str]:
    validation = validate_authorized_execution_supplement_lock(
        execution_lock, workspace_root=workspace_root
    )
    if validation["status"] != "valid":
        raise AuthorizedEarlyCycleRunError(
            "execution supplement lock is invalid: "
            + "; ".join(str(issue) for issue in validation["issues"])
        )
    return {
        **analysis_receipt,
        "execution_supplement_lock_file_sha256": sha256_file(execution_lock),
    }


def _complexity_key(model_id: str, candidate: Mapping[str, object]) -> tuple[object, ...]:
    """Put lower-complexity configurations first for exact-loss ties."""

    if model_id == "source_observed_median":
        return ()
    if model_id == "ridge_early_features":
        return (-float(candidate["alpha"]),)
    if model_id == "elastic_net_early_features":
        return (-float(candidate["alpha"]), -float(candidate["l1_ratio"]))
    if model_id == "random_forest_early_features":
        depth = candidate["max_depth"]
        depth_value = math.inf if depth is None else int(depth)
        feature_order = 0 if candidate["max_features"] == "sqrt" else 1
        return (
            depth_value,
            -int(candidate["min_samples_leaf"]),
            feature_order,
        )
    if model_id == "hist_gradient_boosting_early_features":
        return (
            int(candidate["max_leaf_nodes"]),
            -float(candidate["l2_regularization"]),
            float(candidate["learning_rate"]),
        )
    if model_id == "gaussian_process_early_features":
        return (-float(candidate["alpha"]), str(candidate["kernel"]))
    if model_id == "lognormal_aft_early_features":
        return (-float(candidate["l2_penalty"]),)
    raise AuthorizedEarlyCycleRunError(f"unsupported model complexity: {model_id}")


def _expand_hyperparameters(
    model_id: str, hyperparameters: Mapping[str, object]
) -> list[dict[str, object]]:
    keys = list(hyperparameters)
    dimensions = [
        value if isinstance(value, list) else [value]
        for value in (hyperparameters[key] for key in keys)
    ]
    candidates = [
        dict(zip(keys, values, strict=True))
        for values in itertools.product(*dimensions)
    ]
    candidates.sort(
        key=lambda value: (
            _complexity_key(model_id, value),
            json.dumps(value, sort_keys=True, separators=(",", ":")),
        )
    )
    return candidates


def frozen_candidate_grid(
    design_lock: str | Path,
) -> tuple[dict[str, list[dict[str, object]]], tuple[str, ...]]:
    design = load_experiment_design_lock(design_lock)
    by_id = {
        str(item["model_id"]): item for item in design["model_candidate_grid"]
    }
    declared_order = tuple(
        model_id
        for model_id in design["split_and_selection"]["predeclared_model_order"]
        if model_id in CLASSICAL_MODEL_IDS
    )
    if declared_order != FROZEN_EXECUTABLE_MODEL_ORDER:
        raise AuthorizedEarlyCycleRunError("frozen executable model order changed")
    grid: dict[str, list[dict[str, object]]] = {}
    for model_id in declared_order:
        item = by_id[model_id]
        if item["primary_grid_eligible"] is not True:
            raise AuthorizedEarlyCycleRunError(
                f"frozen executable model became ineligible: {model_id}"
            )
        grid[model_id] = _expand_hyperparameters(
            model_id, item["hyperparameters"]
        )
    expected_counts = {
        "source_observed_median": 1,
        "ridge_early_features": 6,
        "elastic_net_early_features": 9,
        "random_forest_early_features": 18,
        "hist_gradient_boosting_early_features": 12,
        "gaussian_process_early_features": 6,
        "lognormal_aft_early_features": 5,
    }
    if {key: len(value) for key, value in grid.items()} != expected_counts:
        raise AuthorizedEarlyCycleRunError("frozen candidate counts changed")
    return grid, declared_order


def _package_record_rows(release_record: Path) -> list[dict[str, Any]]:
    record = _read_json_with_content_hash(release_record, "record_content_sha256")
    packages = record.get("packages")
    if not isinstance(packages, list) or len(packages) != 2:
        raise AuthorizedEarlyCycleRunError("development release inventory changed")
    if {row.get("source_family_id") for row in packages} != set(
        EXPECTED_PACKAGE_IDS
    ):
        raise AuthorizedEarlyCycleRunError("development family inventory changed")
    return packages


def _verify_package(
    workspace_root: Path, row: Mapping[str, object], authorization_id: str
) -> tuple[Path, dict[str, Any]]:
    package = workspace_root / str(row["relative_directory"])
    validation = validate_development_release_package(package)
    if validation["status"] != "valid":
        raise AuthorizedEarlyCycleRunError(
            f"development package is invalid: {row['source_family_id']}"
        )
    manifest_path = package / "package_manifest.json"
    if sha256_file(manifest_path) != row["package_manifest_file_sha256"]:
        raise AuthorizedEarlyCycleRunError("package manifest file hash changed")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if (
        manifest["manifest_content_sha256"] != row["manifest_content_sha256"]
        or manifest["authorization_id"] != authorization_id
        or manifest["package_id"]
        != EXPECTED_PACKAGE_IDS[str(row["source_family_id"])]
    ):
        raise AuthorizedEarlyCycleRunError("package manifest binding changed")
    return package, manifest


def prepare_authorized_development_inputs(
    *,
    workspace_root: str | Path,
    release_record: str | Path,
    output_directory: str | Path,
    train_authorization: str | Path,
    development_release_plan: str | Path,
    protocol_freeze_record: str | Path,
    analysis_lock_v2: str | Path,
) -> dict[str, object]:
    root = Path(workspace_root).resolve()
    development_receipt, analysis_receipt = authorization_receipts(
        train_authorization=train_authorization,
        development_release_plan=development_release_plan,
        protocol_freeze_record=protocol_freeze_record,
        analysis_lock_v2=analysis_lock_v2,
        workspace_root=root,
    )
    rows = _package_record_rows(Path(release_record))
    verified = [
        (row, *_verify_package(root, row, development_receipt["authorization_id"]))
        for row in rows
    ]

    output = Path(output_directory)
    if output.exists():
        raise FileExistsError(f"refusing to overwrite prepared inputs: {output}")
    output.mkdir(parents=True)
    family_files: dict[str, dict[str, object]] = {}
    outcome_frames: list[pd.DataFrame] = []
    for row, package, package_manifest in sorted(
        verified, key=lambda value: str(value[0]["source_family_id"])
    ):
        family_id = str(row["source_family_id"])
        family_slug = (
            "matr" if family_id == "MATR_A123_FASTCHARGE" else "isu_ilcc"
        )
        feature_frames: list[pd.DataFrame] = []
        label_frames: list[pd.DataFrame] = []
        feature_hash_by_prefix: dict[str, str] = {}
        for prefix in (50, 100):
            prefix_rows = pd.read_csv(package / f"prefix_p{prefix:03d}.csv")
            bundle = extract_relative_retention_landmark_features(
                prefix_rows, prefix_p=prefix
            )
            feature_frames.append(bundle.feature_frame)
            feature_hash_by_prefix[str(prefix)] = bundle.feature_frame_sha256
            label_frames.append(pd.read_csv(package / f"labels_p{prefix:03d}.csv"))
        features = pd.concat(feature_frames, ignore_index=True).loc[
            :, [*LANDMARK_ID_COLUMNS, *SHARED_FEATURE_COLUMNS]
        ]
        labels = pd.concat(label_frames, ignore_index=True).loc[:, list(LABEL_COLUMNS)]
        features = features.sort_values(
            list(LANDMARK_ID_COLUMNS), kind="mergesort"
        ).reset_index(drop=True)
        labels = labels.sort_values(
            list(LANDMARK_ID_COLUMNS), kind="mergesort"
        ).reset_index(drop=True)
        feature_name = f"features_{family_slug}.csv"
        label_name = f"labels_{family_slug}.csv"
        _write_csv_new(output / feature_name, features)
        _write_csv_new(output / label_name, labels)
        outcomes = labels.loc[
            :,
            [
                "source_family_id",
                "campaign_id",
                "physical_cell_id",
                "prefix_p",
                "event_observed",
                "is_right_censored",
                "l80_cycle",
                "followup_cycle",
            ],
        ]
        outcome_frames.append(outcomes)
        family_files[family_id] = {
            "package_id": package_manifest["package_id"],
            "package_manifest_content_sha256": package_manifest[
                "manifest_content_sha256"
            ],
            "features_file": feature_name,
            "features_file_sha256": sha256_file(output / feature_name),
            "labels_file": label_name,
            "labels_file_sha256": sha256_file(output / label_name),
            "feature_content_sha256_by_prefix": feature_hash_by_prefix,
            "feature_proxy_rule_id": RELATIVE_RETENTION_RULE_ID,
            "feature_row_count": len(features),
            "label_row_count": len(labels),
        }
    outcome_frame = pd.concat(outcome_frames, ignore_index=True).loc[
        :, list(H1_OUTCOME_COLUMNS)
    ]
    outcome_frame = outcome_frame.sort_values(
        ["source_family_id", "campaign_id", "physical_cell_id", "prefix_p"],
        kind="mergesort",
    ).reset_index(drop=True)
    _write_csv_new(output / "outcomes.csv", outcome_frame)
    payload: dict[str, object] = {
        "schema_version": AUTHORIZED_RUN_SCHEMA_VERSION,
        "stage": "prepared_authorized_development_inputs",
        "authorization_receipt": development_receipt,
        "analysis_authorization_receipt": analysis_receipt,
        "release_record_file_sha256": sha256_file(release_record),
        "development_source_family_ids": sorted(family_files),
        "family_files": family_files,
        "outcomes_file": "outcomes.csv",
        "outcomes_file_sha256": sha256_file(output / "outcomes.csv"),
        "outcome_row_count": len(outcome_frame),
        "assertions": {
            "analysis_lock_validated_before_label_read": True,
            "development_packages_validated_before_label_read": True,
            "prefix_features_contain_no_outcome_columns": True,
            "features_and_labels_physically_separate": True,
            "tongji_rows_received": False,
            "model_training_performed": False,
        },
    }
    manifest = {
        **payload,
        "manifest_content_sha256": canonical_json_sha256(payload),
    }
    _write_json_new(output / "prepare_manifest.json", manifest)
    return manifest


def _load_prepared(
    prepared_directory: Path,
) -> tuple[dict[str, pd.DataFrame], dict[str, pd.DataFrame], dict[str, Any]]:
    manifest = _read_json_with_content_hash(
        prepared_directory / "prepare_manifest.json", "manifest_content_sha256"
    )
    features: dict[str, pd.DataFrame] = {}
    labels: dict[str, pd.DataFrame] = {}
    for family_id, files in manifest["family_files"].items():
        feature_path = prepared_directory / files["features_file"]
        label_path = prepared_directory / files["labels_file"]
        if (
            sha256_file(feature_path) != files["features_file_sha256"]
            or sha256_file(label_path) != files["labels_file_sha256"]
        ):
            raise AuthorizedEarlyCycleRunError("prepared input file hash changed")
        features[family_id] = pd.read_csv(feature_path)
        labels[family_id] = pd.read_csv(label_path)
    return features, labels, manifest


def run_authorized_development_lodo(
    *,
    workspace_root: str | Path,
    prepared_directory: str | Path,
    output_directory: str | Path,
    design_lock: str | Path,
    train_authorization: str | Path,
    development_release_plan: str | Path,
    protocol_freeze_record: str | Path,
    analysis_lock_v2: str | Path,
    execution_lock: str | Path,
) -> dict[str, object]:
    development_receipt, analysis_receipt = authorization_receipts(
        train_authorization=train_authorization,
        development_release_plan=development_release_plan,
        protocol_freeze_record=protocol_freeze_record,
        analysis_lock_v2=analysis_lock_v2,
        workspace_root=workspace_root,
    )
    execution_receipt = _execution_receipt(
        analysis_receipt,
        execution_lock=execution_lock,
        workspace_root=workspace_root,
    )
    grid, model_order = frozen_candidate_grid(design_lock)
    features, labels, prepared_manifest = _load_prepared(
        Path(prepared_directory)
    )
    run = run_development_family_lodo(
        features,
        labels,
        candidate_grid=grid,
        model_order=model_order,
        model_seeds=FROZEN_MODEL_SEEDS,
        split_seeds=FROZEN_SPLIT_SEEDS,
        neighbor_k_grid=(5, 10, 20),
        ambiguity_dispersions=(
            "median_absolute_deviation",
            "interquartile_range",
        ),
        tie_break_seed=FROZEN_TIE_BREAK_SEED,
        execution_scope="authorized_development",
        authorization_receipt=development_receipt,
    )
    output = Path(output_directory)
    if output.exists():
        raise FileExistsError(f"refusing to overwrite LODO output: {output}")
    output.mkdir(parents=True)
    _write_json_new(output / "selection_record.json", run.selection_record)
    fold_rows: list[dict[str, object]] = []
    for index, fold in enumerate(run.fold_outputs):
        filename = f"fold_{index:03d}_predictions.csv"
        _write_csv_new(output / filename, fold.prediction_bundle)
        source, source_labels, target = _prefix_source_target(
            features,
            labels,
            held_out_family=fold.held_out_source_family_id,
            prefix_p=fold.prefix_p,
        )
        predictor = FixedSourcePredictor(
            source,
            source_labels,
            model_id=fold.model_id,
            hyperparameters=fold.selected_hyperparameters,
            random_seed=fold.model_seed,
        )
        replay = predictor.predict(target).sort_values(
            list(LANDMARK_ID_COLUMNS), kind="mergesort"
        ).reset_index(drop=True)
        expected = fold.prediction_bundle.sort_values(
            list(LANDMARK_ID_COLUMNS), kind="mergesort"
        ).reset_index(drop=True)
        if not replay.loc[:, list(LANDMARK_ID_COLUMNS)].equals(
            expected.loc[:, list(LANDMARK_ID_COLUMNS)]
        ) or not np.allclose(
            replay[["predicted_l80_cycle", "uncertainty_log_scale"]].to_numpy(
                dtype=float
            ),
            expected[
                ["predicted_l80_cycle", "uncertainty_log_scale"]
            ].to_numpy(dtype=float),
            rtol=1e-10,
            atol=1e-12,
        ):
            raise AuthorizedEarlyCycleRunError(
                "fixed-pipeline replay does not match formal LODO prediction"
            )
        predictor_name = f"fold_{index:03d}_fixed_predictor.joblib"
        predictor_path = output / predictor_name
        if predictor_path.exists():
            raise FileExistsError(
                f"refusing to overwrite fixed predictor: {predictor_path}"
            )
        joblib.dump(predictor, predictor_path, compress=3)
        source_cv = select_source_only_hyperparameters(
            source,
            source_labels,
            model_id=fold.model_id,
            candidate_hyperparameters=grid[fold.model_id],
            model_seed=fold.model_seed,
            split_seeds=FROZEN_SPLIT_SEEDS,
            execution_scope="authorized_development",
            authorization_receipt=development_receipt,
        )
        if source_cv.selected_hyperparameters != fold.selected_hyperparameters:
            raise AuthorizedEarlyCycleRunError(
                "persisted source CV selected different hyperparameters"
            )
        crossfit_name = f"fold_{index:03d}_source_crossfit.csv"
        _write_csv_new(
            output / crossfit_name, source_cv.cross_fitted_predictions
        )
        fold_rows.append(
            {
                "fold_index": index,
                "held_out_source_family_id": fold.held_out_source_family_id,
                "prefix_p": fold.prefix_p,
                "model_seed": fold.model_seed,
                "model_id": fold.model_id,
                "selected_hyperparameters": fold.selected_hyperparameters,
                "prediction_file": filename,
                "prediction_file_sha256": sha256_file(output / filename),
                "prediction_content_sha256": canonical_frame_sha256(
                    fold.prediction_bundle,
                    columns=LODO_PREDICTION_COLUMNS,
                    sort_by=LANDMARK_ID_COLUMNS,
                ),
                "fixed_predictor_file": predictor_name,
                "fixed_predictor_file_sha256": sha256_file(predictor_path),
                "fixed_predictor_baseline_replay_matches_lodo": True,
                "source_crossfit_file": crossfit_name,
                "source_crossfit_file_sha256": sha256_file(
                    output / crossfit_name
                ),
                "source_crossfit_receipt": source_cv.receipt,
                "receipts": fold.receipts,
            }
        )
    payload: dict[str, object] = {
        "schema_version": AUTHORIZED_RUN_SCHEMA_VERSION,
        "stage": "formal_authorized_development_family_lodo",
        "authorization_receipt": development_receipt,
        "execution_authorization_receipt": execution_receipt,
        "prepared_manifest_content_sha256": prepared_manifest[
            "manifest_content_sha256"
        ],
        "design_lock_file_sha256": sha256_file(design_lock),
        "analysis_lock_v2_file_sha256": sha256_file(analysis_lock_v2),
        "candidate_count_by_model": {
            model_id: len(grid[model_id]) for model_id in model_order
        },
        "model_order": list(model_order),
        "model_seeds": list(FROZEN_MODEL_SEEDS),
        "split_seeds": list(FROZEN_SPLIT_SEEDS),
        "selection_record_file_sha256": sha256_file(
            output / "selection_record.json"
        ),
        "selection_record_content_sha256": run.selection_record[
            "selection_record_content_sha256"
        ],
        "fold_outputs": fold_rows,
        "assertions": {
            "formal_lodo_completed": run.selection_record[
                "formal_lodo_completed"
            ],
            "sealed_holdout_input_received": False,
            "sealed_holdout_truth_received": False,
            "target_labels_passed_to_model_fit_api": False,
            "frozen_candidate_grid_used": True,
            "execution_supplement_validated_before_first_real_fit": True,
        },
    }
    manifest = {
        **payload,
        "manifest_content_sha256": canonical_json_sha256(payload),
    }
    _write_json_new(output / "lodo_manifest.json", manifest)
    return manifest


def _load_lodo(
    lodo_directory: Path,
) -> tuple[dict[str, Any], dict[str, Any], dict[tuple[str, int, int], pd.DataFrame]]:
    manifest = _read_json_with_content_hash(
        lodo_directory / "lodo_manifest.json", "manifest_content_sha256"
    )
    selection_path = lodo_directory / "selection_record.json"
    if sha256_file(selection_path) != manifest["selection_record_file_sha256"]:
        raise AuthorizedEarlyCycleRunError("LODO selection record file hash changed")
    selection = _read_json_with_content_hash(
        selection_path, "selection_record_content_sha256"
    )
    predictions: dict[tuple[str, int, int], pd.DataFrame] = {}
    for row in manifest["fold_outputs"]:
        path = lodo_directory / row["prediction_file"]
        if sha256_file(path) != row["prediction_file_sha256"]:
            raise AuthorizedEarlyCycleRunError("LODO prediction file hash changed")
        frame = _read_frozen_prediction_csv(path, LODO_PREDICTION_COLUMNS)
        key = (
            str(row["held_out_source_family_id"]),
            int(row["prefix_p"]),
            int(row["model_seed"]),
        )
        if key in predictions:
            raise AuthorizedEarlyCycleRunError("LODO fold key is duplicated")
        predictions[key] = frame
    expected = {
        (family_id, prefix, seed)
        for family_id in EXPECTED_PACKAGE_IDS
        for prefix in (50, 100)
        for seed in FROZEN_MODEL_SEEDS
    }
    if set(predictions) != expected:
        raise AuthorizedEarlyCycleRunError("LODO fold grid changed")
    return manifest, selection, predictions


def _load_persisted_crossfit(
    lodo_directory: Path, fold_row: Mapping[str, object]
) -> tuple[pd.DataFrame, Mapping[str, object]]:
    path = lodo_directory / str(fold_row["source_crossfit_file"])
    if sha256_file(path) != fold_row["source_crossfit_file_sha256"]:
        raise AuthorizedEarlyCycleRunError("source crossfit file hash changed")
    frame = _read_frozen_prediction_csv(path, PREDICTION_COLUMNS)
    return frame, fold_row["source_crossfit_receipt"]


def _read_frozen_prediction_csv(
    path: str | Path, columns: Sequence[str]
) -> pd.DataFrame:
    """Reload a frozen prediction CSV without changing serialized float values."""

    return pd.read_csv(path, float_precision="round_trip").loc[:, list(columns)]


def _prefix_source_target(
    features: Mapping[str, pd.DataFrame],
    labels: Mapping[str, pd.DataFrame],
    *,
    held_out_family: str,
    prefix_p: int,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    source_families = sorted(set(features) - {held_out_family})
    if len(source_families) != 1:
        raise AuthorizedEarlyCycleRunError("LODO source family count changed")
    source_family = source_families[0]
    source = features[source_family]
    source = source[source["prefix_p"] == prefix_p].sort_values(
        list(LANDMARK_ID_COLUMNS), kind="mergesort"
    ).reset_index(drop=True)
    source_labels = labels[source_family]
    source_labels = source_labels[source_labels["prefix_p"] == prefix_p].sort_values(
        list(LANDMARK_ID_COLUMNS), kind="mergesort"
    ).reset_index(drop=True)
    target = features[held_out_family]
    target = target[target["prefix_p"] == prefix_p].sort_values(
        list(LANDMARK_ID_COLUMNS), kind="mergesort"
    ).reset_index(drop=True)
    return source, source_labels, target


def _score_configuration(
    selection: Mapping[str, Any], *, prefix_p: int
) -> dict[str, object]:
    selected_model = selection["model_selection_by_prefix"][str(prefix_p)][
        "selected_model_id"
    ]
    selected_score = selection["selective_score_selection_by_prefix"][
        str(prefix_p)
    ]["selected_configuration"]
    return {
        "prefix_p": prefix_p,
        "selected_model_id": selected_model,
        "neighbor_k": int(selected_score["neighbor_k"]),
        "ambiguity_dispersion": str(selected_score["ambiguity_dispersion"]),
        "joint_weights": [float(value) for value in selected_score["joint_weights"]],
        "risk_score_without_ambiguity_formula": (
            "beta_times_domain_percentile_plus_gamma_times_uncertainty_percentile_"
            "without_renormalization"
        ),
    }


def _a2_all_primary_units_nonidentifiable_h1_report(
    h1_scores: pd.DataFrame,
    outcomes: pd.DataFrame,
    *,
    h1_receipts: Mapping[int, Mapping[str, object]],
    configurations: Mapping[int, Mapping[str, object]],
    authorization_id: str,
) -> dict[str, object]:
    identity_columns = [
        "source_family_id",
        "campaign_id",
        "physical_cell_id",
        "prefix_p",
    ]
    merged = h1_scores.merge(
        outcomes,
        on=identity_columns,
        how="inner",
        validate="many_to_one",
        sort=False,
    )
    observed = merged[merged["event_observed"]].copy()
    observed["absolute_log_error"] = np.abs(
        np.log(observed["predicted_l80_cycle"].to_numpy(dtype=float))
        - np.log(observed["l80_cycle"].to_numpy(dtype=float))
    )
    prefix_reports: dict[str, object] = {}
    total_units = 0
    for prefix in (50, 100):
        unit_reports: list[dict[str, object]] = []
        selected = observed[observed["prefix_p"] == prefix]
        for keys, unit in selected.groupby(
            ["source_family_id", "campaign_id", "model_seed"], sort=True
        ):
            risk_unique = int(unit["risk_score_with_ambiguity"].nunique())
            error_unique = int(unit["absolute_log_error"].nunique())
            if risk_unique >= 2 and error_unique >= 2:
                raise AuthorizedEarlyCycleRunError(
                    "A2 conservative H1 recovery requires every primary unit "
                    "to be nonidentifiable"
                )
            unit_reports.append(
                {
                    "source_family_id": keys[0],
                    "campaign_id": keys[1],
                    "model_seed": int(keys[2]),
                    "observed_event_count": len(unit),
                    "unique_joint_risk_score_count": risk_unique,
                    "unique_absolute_log_error_count": error_unique,
                }
            )
        if len(unit_reports) != 10:
            raise AuthorizedEarlyCycleRunError(
                "A2 conservative H1 recovery requires the exact 10-unit prefix grid"
            )
        total_units += len(unit_reports)
        prefix_reports[str(prefix)] = {
            "status": "not_estimable_all_primary_units_constant_joint_risk",
            "h1_supported": False,
            "primary_unit_count": len(unit_reports),
            "primary_unit_reports": unit_reports,
            "spearman_values_imputed": False,
            "primary_units_dropped": False,
            "bootstrap_performed": False,
            "risk_score_or_support_rule_changed": False,
            "score_configuration_sha256": h1_receipts[prefix][
                "score_configuration_sha256"
            ],
            "risk_score_table_content_sha256": h1_receipts[prefix][
                "risk_score_table_content_sha256"
            ],
            "ambiguity_weight": float(configurations[prefix]["joint_weights"][0]),
        }
    if total_units != 20:
        raise AuthorizedEarlyCycleRunError(
            "A2 conservative H1 recovery requires exactly 20 primary units"
        )
    payload: dict[str, object] = {
        "schema_version": H1_SCHEMA_VERSION,
        "execution_scope": "authorized_development_analysis",
        "authorization_id": authorization_id,
        "primary_error": "absolute_natural_log_L80_error",
        "primary_population": "observed_L80_after_landmark_complete_cases",
        "prefix_reports": prefix_reports,
        "h1_supported_for_at_least_one_primary_landmark": False,
        "supported_primary_landmarks": [],
        "failure_action_if_unsupported": (
            "remove_forecastability_as_core_contribution_do_not_redefine_score_after_results"
        ),
        "result_status": "not_estimable_constant_joint_risk_in_all_primary_units",
        "recovery_binding": "FORMAL_H1_H2_20260823_A2",
        "assertions": {
            "right_censored_rows_point_scored": False,
            "target_labels_used_to_construct_risk_scores": False,
            "risk_score_table_hash_validated_before_label_join": True,
            "sealed_holdout_rows_received": False,
            "undefined_spearman_coerced_to_zero": False,
            "undefined_primary_units_dropped": False,
            "h1_retuning_performed": False,
        },
    }
    return {
        **payload,
        "analysis_content_sha256": canonical_json_sha256(payload),
    }


def run_authorized_h1_h2_analysis(
    *,
    workspace_root: str | Path,
    prepared_directory: str | Path,
    lodo_directory: str | Path,
    output_directory: str | Path,
    design_lock: str | Path,
    train_authorization: str | Path,
    development_release_plan: str | Path,
    protocol_freeze_record: str | Path,
    analysis_lock_v2: str | Path,
    execution_lock: str | Path,
) -> dict[str, object]:
    development_receipt, analysis_receipt = authorization_receipts(
        train_authorization=train_authorization,
        development_release_plan=development_release_plan,
        protocol_freeze_record=protocol_freeze_record,
        analysis_lock_v2=analysis_lock_v2,
        workspace_root=workspace_root,
    )
    execution_receipt = _execution_receipt(
        analysis_receipt,
        execution_lock=execution_lock,
        workspace_root=workspace_root,
    )
    grid, _ = frozen_candidate_grid(design_lock)
    features, labels, prepared_manifest = _load_prepared(
        Path(prepared_directory)
    )
    lodo_manifest, selection, lodo_predictions = _load_lodo(
        Path(lodo_directory)
    )

    configurations = {
        prefix: _score_configuration(selection, prefix_p=prefix)
        for prefix in (50, 100)
    }
    configuration_hashes = {
        prefix: canonical_json_sha256(configurations[prefix])
        for prefix in (50, 100)
    }
    prediction_rows: list[pd.DataFrame] = []
    target_score_rows: list[pd.DataFrame] = []
    source_score_rows: list[pd.DataFrame] = []
    target_receipts: dict[tuple[str, int, int], Mapping[str, object]] = {}
    source_receipts: dict[tuple[str, int, int], Mapping[str, object]] = {}
    fold_metadata = {
        (
            str(row["held_out_source_family_id"]),
            int(row["prefix_p"]),
            int(row["model_seed"]),
        ): row
        for row in lodo_manifest["fold_outputs"]
    }
    for held_out_family, prefix_p, model_seed in sorted(lodo_predictions):
        configuration = configurations[prefix_p]
        model_id = str(configuration["selected_model_id"])
        source, source_labels, target = _prefix_source_target(
            features,
            labels,
            held_out_family=held_out_family,
            prefix_p=prefix_p,
        )
        expected_hyperparameters = fold_metadata[
            (held_out_family, prefix_p, model_seed)
        ]["selected_hyperparameters"]
        if model_id != fold_metadata[
            (held_out_family, prefix_p, model_seed)
        ]["model_id"]:
            raise AuthorizedEarlyCycleRunError(
                "selected model differs from the persisted LODO fold"
            )
        crossfit, crossfit_receipt = _load_persisted_crossfit(
            Path(lodo_directory),
            fold_metadata[(held_out_family, prefix_p, model_seed)],
        )
        if crossfit_receipt["model_id"] != model_id or crossfit_receipt[
            "selected_candidate_index"
        ] != grid[model_id].index(expected_hyperparameters):
            raise AuthorizedEarlyCycleRunError(
                "persisted source CV configuration binding changed"
            )
        fold_prediction = lodo_predictions[
            (held_out_family, prefix_p, model_seed)
        ].sort_values(list(LANDMARK_ID_COLUMNS), kind="mergesort").reset_index(
            drop=True
        )
        if not fold_prediction.loc[:, list(LANDMARK_ID_COLUMNS)].equals(
            target.loc[:, list(LANDMARK_ID_COLUMNS)]
        ):
            raise AuthorizedEarlyCycleRunError(
                "LODO prediction and target feature identities differ"
            )
        weights = tuple(float(value) for value in configuration["joint_weights"])
        target_score = build_selective_scores(
            source,
            source_labels,
            target,
            source_cross_fitted_uncertainty=crossfit["uncertainty_log_scale"],
            target_uncertainty=fold_prediction["uncertainty_log_scale"],
            neighbor_k=int(configuration["neighbor_k"]),
            ambiguity_dispersion=str(configuration["ambiguity_dispersion"]),
            joint_weights=weights,
            execution_scope="authorized_development",
            authorization_receipt=development_receipt,
        )
        target_export = target_score.scores.copy()
        target_export.insert(len(LANDMARK_ID_COLUMNS), "model_seed", model_seed)
        target_export = target_export.loc[:, list(H2_TARGET_SCORE_EXPORT_COLUMNS)]
        target_score_rows.append(target_export)
        target_receipts[(held_out_family, prefix_p, model_seed)] = (
            target_score.receipt
        )
        source_score = build_h2_source_scores(
            source,
            source_labels,
            crossfit,
            source_cv_receipt=crossfit_receipt,
            held_out_source_family_id=held_out_family,
            prefix_p=prefix_p,
            model_seed=model_seed,
            neighbor_k=int(configuration["neighbor_k"]),
            ambiguity_dispersion=str(configuration["ambiguity_dispersion"]),
            joint_weights=weights,
            execution_scope="authorized_development",
            authorization_receipt=analysis_receipt,
        )
        source_score_rows.append(source_score.scores)
        source_receipts[(held_out_family, prefix_p, model_seed)] = (
            source_score.receipt
        )
        prediction_export = fold_prediction.copy()
        prediction_export.insert(len(LANDMARK_ID_COLUMNS), "model_seed", model_seed)
        prediction_rows.append(
            prediction_export.loc[:, list(H2_LODO_EXPORT_PREDICTION_COLUMNS)]
        )

    predictions = pd.concat(prediction_rows, ignore_index=True)
    target_scores = pd.concat(target_score_rows, ignore_index=True)
    source_scores = pd.concat(source_score_rows, ignore_index=True).loc[
        :, list(H2_SOURCE_SCORE_COLUMNS)
    ]
    weights_by_prefix = {
        prefix: configurations[prefix]["joint_weights"] for prefix in (50, 100)
    }
    exported = export_truth_free_lodo_to_h2(
        predictions,
        target_scores,
        source_scores,
        target_score_receipts=target_receipts,
        source_score_receipts=source_receipts,
        joint_weights_by_prefix=weights_by_prefix,
        score_configuration_sha256_by_prefix=configuration_hashes,
        execution_scope="authorized_development",
        authorization_receipt=analysis_receipt,
    )

    h1_scores = exported.risk_score_rows.loc[
        :,
        [
            "source_family_id",
            "campaign_id",
            "physical_cell_id",
            "prefix_p",
            "model_seed",
            "predicted_l80_cycle",
            "domain_percentile",
            "uncertainty_percentile",
            "joint_risk_score",
        ],
    ].copy()
    without = np.empty(len(h1_scores), dtype=float)
    for prefix in (50, 100):
        selected = h1_scores["prefix_p"] == prefix
        _, beta, gamma = (
            float(value) for value in configurations[prefix]["joint_weights"]
        )
        without[selected] = (
            beta * h1_scores.loc[selected, "domain_percentile"].to_numpy(dtype=float)
            + gamma
            * h1_scores.loc[selected, "uncertainty_percentile"].to_numpy(dtype=float)
        )
    h1_scores["risk_score_without_ambiguity"] = without
    h1_scores["risk_score_with_ambiguity"] = h1_scores["joint_risk_score"]
    h1_scores = h1_scores.loc[:, list(H1_SCORE_COLUMNS)]
    h1_receipts = {
        prefix: {
            "score_configuration_sha256": configuration_hashes[prefix],
            "risk_score_table_content_sha256": risk_score_table_content_sha256(
                h1_scores, prefix_p=prefix
            ),
            "target_label_count_received": 0,
            "score_frozen_before_label_join": True,
        }
        for prefix in (50, 100)
    }

    output = Path(output_directory)
    if output.exists():
        raise FileExistsError(f"refusing to overwrite H1/H2 output: {output}")
    truth_free = output / "truth_free"
    truth_free.mkdir(parents=True)
    _write_csv_new(truth_free / "lodo_predictions.csv", predictions)
    _write_csv_new(truth_free / "target_selective_scores.csv", target_scores)
    _write_csv_new(truth_free / "source_cross_fitted_scores.csv", source_scores)
    _write_csv_new(truth_free / "h1_risk_scores.csv", h1_scores)
    _write_csv_new(truth_free / "h2_risk_scores.csv", exported.risk_score_rows)
    _write_csv_new(
        truth_free / "h2_source_thresholds.csv", exported.source_threshold_rows
    )
    truth_payload: dict[str, object] = {
        "schema_version": AUTHORIZED_RUN_SCHEMA_VERSION,
        "stage": "truth_free_h1_h2_score_freeze",
        "authorization_receipt": analysis_receipt,
        "execution_authorization_receipt": execution_receipt,
        "configurations_by_prefix": {
            str(prefix): configurations[prefix] for prefix in (50, 100)
        },
        "configuration_sha256_by_prefix": {
            str(prefix): configuration_hashes[prefix] for prefix in (50, 100)
        },
        "h1_score_receipts": {
            str(prefix): h1_receipts[prefix] for prefix in (50, 100)
        },
        "h2_export_receipt": exported.export_receipt,
        "h2_score_receipts": {
            str(prefix): exported.score_receipt_by_prefix[prefix]
            for prefix in (50, 100)
        },
        "files_sha256": {
            path.name: sha256_file(path)
            for path in sorted(truth_free.glob("*.csv"))
        },
        "target_score_receipts": [
            {
                "held_out_source_family_id": key[0],
                "prefix_p": key[1],
                "model_seed": key[2],
                "receipt": dict(value),
            }
            for key, value in sorted(target_receipts.items())
        ],
        "source_score_receipts": [
            {
                "held_out_source_family_id": key[0],
                "prefix_p": key[1],
                "model_seed": key[2],
                "receipt": dict(value),
            }
            for key, value in sorted(source_receipts.items())
        ],
        "assertions": {
            "outcomes_received_by_truth_free_export": False,
            "target_labels_received_by_target_score_builder": False,
            "held_out_rows_received_by_source_threshold_builder": False,
            "score_files_written_before_outcome_join": True,
        },
    }
    truth_manifest = {
        **truth_payload,
        "manifest_content_sha256": canonical_json_sha256(truth_payload),
    }
    _write_json_new(truth_free / "truth_free_manifest.json", truth_manifest)

    outcomes_path = Path(prepared_directory) / prepared_manifest["outcomes_file"]
    if sha256_file(outcomes_path) != prepared_manifest["outcomes_file_sha256"]:
        raise AuthorizedEarlyCycleRunError("prepared outcome file hash changed")
    outcomes = pd.read_csv(outcomes_path).loc[:, list(H1_OUTCOME_COLUMNS)]
    try:
        h1_report = evaluate_h1_development(
            h1_scores,
            outcomes,
            ambiguity_weight_by_prefix={
                prefix: float(configurations[prefix]["joint_weights"][0])
                for prefix in (50, 100)
            },
            score_receipt_by_prefix=h1_receipts,
            execution_scope="authorized_development_analysis",
            authorization_receipt=analysis_receipt,
        )
    except H1AnalysisError as exc:
        if str(exc) != "H1 Spearman is not identifiable in a primary unit":
            raise
        h1_report = _a2_all_primary_units_nonidentifiable_h1_report(
            h1_scores,
            outcomes,
            h1_receipts=h1_receipts,
            configurations=configurations,
            authorization_id=analysis_receipt["authorization_id"],
        )
    h2_report = evaluate_h2_development(
        exported.risk_score_rows,
        exported.source_threshold_rows,
        outcomes,
        score_receipt_by_prefix=exported.score_receipt_by_prefix,
        execution_scope="authorized_development_analysis",
        authorization_receipt=analysis_receipt,
    )
    _write_json_new(output / "h1_report.json", h1_report)
    _write_json_new(output / "h2_development_report.json", h2_report)
    payload: dict[str, object] = {
        "schema_version": AUTHORIZED_RUN_SCHEMA_VERSION,
        "stage": "formal_authorized_h1_h2_development_analysis",
        "authorization_receipt": analysis_receipt,
        "prepared_manifest_content_sha256": prepared_manifest[
            "manifest_content_sha256"
        ],
        "lodo_manifest_content_sha256": lodo_manifest[
            "manifest_content_sha256"
        ],
        "truth_free_manifest_content_sha256": truth_manifest[
            "manifest_content_sha256"
        ],
        "h1_report_file_sha256": sha256_file(output / "h1_report.json"),
        "h1_analysis_content_sha256": h1_report["analysis_content_sha256"],
        "h2_report_file_sha256": sha256_file(
            output / "h2_development_report.json"
        ),
        "h2_analysis_content_sha256": h2_report["analysis_content_sha256"],
        "assertions": {
            "truth_free_scores_frozen_before_outcome_join": True,
            "sealed_holdout_rows_received": False,
            "h2_role_is_development_only_not_confirmatory": True,
            "negative_results_must_be_retained": True,
        },
    }
    manifest = {
        **payload,
        "manifest_content_sha256": canonical_json_sha256(payload),
    }
    _write_json_new(output / "analysis_manifest.json", manifest)
    return manifest


def run_authorized_robustness(
    *,
    workspace_root: str | Path,
    release_record: str | Path,
    prepared_directory: str | Path,
    lodo_directory: str | Path,
    output_directory: str | Path,
    design_lock: str | Path,
    execution_lock: str | Path,
    train_authorization: str | Path,
    development_release_plan: str | Path,
    protocol_freeze_record: str | Path,
    analysis_lock_v2: str | Path,
) -> dict[str, object]:
    development_receipt, analysis_receipt = authorization_receipts(
        train_authorization=train_authorization,
        development_release_plan=development_release_plan,
        protocol_freeze_record=protocol_freeze_record,
        analysis_lock_v2=analysis_lock_v2,
        workspace_root=workspace_root,
    )
    execution_receipt = _execution_receipt(
        analysis_receipt,
        execution_lock=execution_lock,
        workspace_root=workspace_root,
    )
    preflight_authorized_robustness(
        "authorized_development_robustness", execution_receipt
    )
    grid, _ = frozen_candidate_grid(design_lock)
    features, labels, prepared_manifest = _load_prepared(
        Path(prepared_directory)
    )
    lodo_manifest, selection, lodo_predictions = _load_lodo(
        Path(lodo_directory)
    )
    fold_metadata = {
        (
            str(row["held_out_source_family_id"]),
            int(row["prefix_p"]),
            int(row["model_seed"]),
        ): row
        for row in lodo_manifest["fold_outputs"]
    }
    configurations = {
        prefix: _score_configuration(selection, prefix_p=prefix)
        for prefix in (50, 100)
    }
    root = Path(workspace_root).resolve()
    package_by_family: dict[str, Path] = {}
    for row in _package_record_rows(Path(release_record)):
        package, _ = _verify_package(
            root, row, development_receipt["authorization_id"]
        )
        package_by_family[str(row["source_family_id"])] = package
    raw_prefix_by_unit = {
        (family_id, prefix): pd.read_csv(
            package / f"prefix_p{prefix:03d}.csv"
        )
        for family_id, package in package_by_family.items()
        for prefix in (50, 100)
    }

    perturbation_cache: dict[
        tuple[str, int, int, str], AuthorizedPerturbationBundle
    ] = {}
    prediction_rows: list[pd.DataFrame] = []
    for held_out_family, prefix_p, model_seed in sorted(lodo_predictions):
        fold_row = fold_metadata[(held_out_family, prefix_p, model_seed)]
        configuration = configurations[prefix_p]
        if str(fold_row["model_id"]) != configuration["selected_model_id"]:
            raise AuthorizedEarlyCycleRunError(
                "robustness selected model differs from formal LODO"
            )
        predictor_path = Path(lodo_directory) / str(
            fold_row["fixed_predictor_file"]
        )
        if sha256_file(predictor_path) != fold_row[
            "fixed_predictor_file_sha256"
        ]:
            raise AuthorizedEarlyCycleRunError("fixed predictor hash changed")
        predictor = joblib.load(predictor_path)
        if not isinstance(predictor, FixedSourcePredictor):
            raise AuthorizedEarlyCycleRunError("fixed predictor type changed")
        source, source_labels, target = _prefix_source_target(
            features,
            labels,
            held_out_family=held_out_family,
            prefix_p=prefix_p,
        )
        crossfit, crossfit_receipt = _load_persisted_crossfit(
            Path(lodo_directory), fold_row
        )
        expected_hyperparameters = fold_row["selected_hyperparameters"]
        if crossfit_receipt["selected_candidate_index"] != grid[
            str(configuration["selected_model_id"])
        ].index(expected_hyperparameters):
            raise AuthorizedEarlyCycleRunError(
                "robustness source crossfit configuration changed"
            )
        weights = tuple(float(value) for value in configuration["joint_weights"])
        frozen_prediction = lodo_predictions[
            (held_out_family, prefix_p, model_seed)
        ].sort_values(list(LANDMARK_ID_COLUMNS), kind="mergesort").reset_index(
            drop=True
        )
        for robustness_seed in FROZEN_ROBUSTNESS_SEEDS:
            for scenario_id in ROBUSTNESS_SCENARIOS:
                perturbation_key = (
                    held_out_family,
                    prefix_p,
                    robustness_seed,
                    scenario_id,
                )
                if perturbation_key not in perturbation_cache:
                    perturbation_cache[perturbation_key] = (
                        perturb_relative_retention_prefix(
                            raw_prefix_by_unit[(held_out_family, prefix_p)],
                            prefix_p=prefix_p,
                            scenario_id=scenario_id,
                            robustness_seed=robustness_seed,
                        )
                    )
                perturbation = perturbation_cache[perturbation_key]
                valid_target = perturbation.valid_feature_rows.sort_values(
                    list(LANDMARK_ID_COLUMNS), kind="mergesort"
                ).reset_index(drop=True)
                valid_bundle = pd.DataFrame(columns=LODO_PREDICTION_COLUMNS)
                if not valid_target.empty:
                    point_prediction = predictor.predict(valid_target)
                    interval = calibrate_source_log_residual_interval(
                        crossfit,
                        source_labels,
                        point_prediction,
                        nominal_coverage=0.9,
                        execution_scope="authorized_development",
                        authorization_receipt=development_receipt,
                    )
                    score = build_selective_scores(
                        source,
                        source_labels,
                        valid_target,
                        source_cross_fitted_uncertainty=crossfit[
                            "uncertainty_log_scale"
                        ],
                        target_uncertainty=point_prediction[
                            "uncertainty_log_scale"
                        ],
                        neighbor_k=int(configuration["neighbor_k"]),
                        ambiguity_dispersion=str(
                            configuration["ambiguity_dispersion"]
                        ),
                        joint_weights=weights,
                        execution_scope="authorized_development",
                        authorization_receipt=development_receipt,
                    )
                    valid_bundle = _decision_bundle(
                        point_prediction,
                        interval.intervals,
                        score.scores,
                        tie_break_seed=FROZEN_TIE_BREAK_SEED,
                    )
                if scenario_id == "baseline_unperturbed":
                    comparison = valid_bundle.sort_values(
                        list(LANDMARK_ID_COLUMNS), kind="mergesort"
                    ).reset_index(drop=True)
                    numeric = [
                        "predicted_l80_cycle",
                        "lower_l80_cycle",
                        "upper_l80_cycle",
                        "uncertainty_log_scale",
                        "ambiguity_percentile",
                        "domain_percentile",
                        "joint_risk_score",
                    ]
                    if not comparison.loc[
                        :, list(LANDMARK_ID_COLUMNS)
                    ].equals(
                        frozen_prediction.loc[:, list(LANDMARK_ID_COLUMNS)]
                    ) or not np.allclose(
                        comparison[numeric].to_numpy(dtype=float),
                        frozen_prediction[numeric].to_numpy(dtype=float),
                        rtol=1e-10,
                        atol=1e-12,
                    ) or not comparison["decision"].equals(
                        frozen_prediction["decision"]
                    ):
                        raise AuthorizedEarlyCycleRunError(
                            "robustness baseline does not replay formal LODO"
                        )
                target_identities = target.loc[
                    :, list(LANDMARK_ID_COLUMNS)
                ].copy()
                selected = target_identities.merge(
                    valid_bundle.loc[
                        :,
                        [
                            *LANDMARK_ID_COLUMNS,
                            "predicted_l80_cycle",
                            "lower_l80_cycle",
                            "upper_l80_cycle",
                            "joint_risk_score",
                            "decision",
                        ],
                    ],
                    on=list(LANDMARK_ID_COLUMNS),
                    how="left",
                    validate="one_to_one",
                    sort=False,
                )
                selected["perturbed_prefix_valid"] = selected[
                    "predicted_l80_cycle"
                ].notna()
                selected.loc[
                    ~selected["perturbed_prefix_valid"], "decision"
                ] = "not_estimable_invalid_prefix"
                selected["model_seed"] = model_seed
                selected["robustness_seed"] = robustness_seed
                selected["scenario_id"] = scenario_id
                prediction_rows.append(
                    selected.loc[:, list(ROBUSTNESS_PREDICTION_COLUMNS)]
                )
    predictions = pd.concat(prediction_rows, ignore_index=True).loc[
        :, list(ROBUSTNESS_PREDICTION_COLUMNS)
    ]
    pipeline_hashes = {
        prefix: canonical_json_sha256(
            {
                "prefix_p": prefix,
                "configuration": configurations[prefix],
                "feature_proxy_rule_id": RELATIVE_RETENTION_RULE_ID,
                "robustness_scenarios": dict(ROBUSTNESS_SCENARIOS),
                "robustness_seeds": list(FROZEN_ROBUSTNESS_SEEDS),
                "fixed_predictor_files_sha256": sorted(
                    str(row["fixed_predictor_file_sha256"])
                    for row in lodo_manifest["fold_outputs"]
                    if int(row["prefix_p"]) == prefix
                ),
            }
        )
        for prefix in (50, 100)
    }
    prediction_receipts = {
        prefix: {
            "pipeline_configuration_sha256": pipeline_hashes[prefix],
            "robustness_prediction_table_content_sha256": (
                robustness_prediction_table_content_sha256(
                    predictions, prefix_p=prefix
                )
            ),
            "target_label_count_received": 0,
            "prediction_frozen_before_outcome_join": True,
            "source_training_perturbed": False,
            "model_refit_or_reselection_performed": False,
            "score_weight_or_threshold_reselected": False,
            "physical_cell_cohort_replaced": False,
        }
        for prefix in (50, 100)
    }
    output = Path(output_directory)
    if output.exists():
        raise FileExistsError(f"refusing to overwrite robustness output: {output}")
    truth_free = output / "truth_free"
    truth_free.mkdir(parents=True)
    _write_csv_new(truth_free / "robustness_predictions.csv", predictions)
    truth_payload: dict[str, object] = {
        "schema_version": AUTHORIZED_RUN_SCHEMA_VERSION,
        "stage": "truth_free_fixed_pipeline_robustness_prediction_freeze",
        "authorization_receipt": execution_receipt,
        "prediction_receipts": {
            str(prefix): prediction_receipts[prefix] for prefix in (50, 100)
        },
        "prediction_file_sha256": sha256_file(
            truth_free / "robustness_predictions.csv"
        ),
        "prediction_row_count": len(predictions),
        "perturbation_receipts": [
            {
                "held_out_source_family_id": key[0],
                "prefix_p": key[1],
                "robustness_seed": key[2],
                "scenario_id": key[3],
                "receipt": value.receipt,
            }
            for key, value in sorted(perturbation_cache.items())
        ],
        "assertions": {
            "fixed_predictors_loaded_after_hash_validation": True,
            "formal_lodo_baseline_replayed": True,
            "model_fit_or_reselection_during_robustness": False,
            "outcomes_received_before_prediction_freeze": False,
            "tongji_rows_received": False,
        },
    }
    truth_manifest = {
        **truth_payload,
        "manifest_content_sha256": canonical_json_sha256(truth_payload),
    }
    _write_json_new(truth_free / "robustness_truth_free_manifest.json", truth_manifest)
    outcomes_path = Path(prepared_directory) / prepared_manifest["outcomes_file"]
    if sha256_file(outcomes_path) != prepared_manifest["outcomes_file_sha256"]:
        raise AuthorizedEarlyCycleRunError("prepared outcome file hash changed")
    outcomes = pd.read_csv(outcomes_path).loc[:, list(H1_OUTCOME_COLUMNS)]
    report = evaluate_authorized_robustness_sensitivity(
        predictions,
        outcomes,
        prediction_receipt_by_prefix=prediction_receipts,
        execution_scope="authorized_development_robustness",
        authorization_receipt=execution_receipt,
    )
    _write_json_new(output / "robustness_report.json", report)
    payload: dict[str, object] = {
        "schema_version": AUTHORIZED_RUN_SCHEMA_VERSION,
        "stage": "formal_authorized_week13_robustness",
        "authorization_receipt": execution_receipt,
        "truth_free_manifest_content_sha256": truth_manifest[
            "manifest_content_sha256"
        ],
        "robustness_report_file_sha256": sha256_file(
            output / "robustness_report.json"
        ),
        "robustness_report_content_sha256": report["report_content_sha256"],
        "assertions": {
            "binary_robustness_success_claim_defined": False,
            "can_rescue_failed_h1_or_h2": False,
            "sealed_holdout_rows_received": False,
        },
    }
    manifest = {
        **payload,
        "manifest_content_sha256": canonical_json_sha256(payload),
    }
    _write_json_new(output / "robustness_manifest.json", manifest)
    return manifest
