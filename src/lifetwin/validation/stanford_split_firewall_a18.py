"""Fail-closed firewall for third-party BatteryLife Stanford split metadata."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from typing import Any


FORBIDDEN_FIELD_MARKERS = {
    "batterylife_split",
    "batterylife_train",
    "batterylife_validation",
    "batterylife_test",
    "stanford_train_files",
    "stanford_val_files",
    "stanford_test_files",
    "third_party_split_label",
}
MODEL_INPUT_ROLES = (
    "feature_inputs",
    "outer_fold_inputs",
    "inner_fold_inputs",
    "selector_inputs",
    "threshold_inputs",
    "calibration_inputs",
    "evaluation_inputs",
    "standardized_release_columns",
)


class StanfordSplitFirewallA18Error(ValueError):
    """Raised when third-party split metadata reaches a modeling role."""


def _normalized(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", value.casefold()).strip("_")


def _strings(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, Mapping):
        result: list[str] = []
        for key, item in value.items():
            result.extend(_strings(str(key)))
            result.extend(_strings(item))
        return result
    if isinstance(value, Sequence) and not isinstance(value, (bytes, bytearray)):
        result = []
        for item in value:
            result.extend(_strings(item))
        return result
    return []


def validate_stanford_split_firewall_a18(plan: Mapping[str, Any]) -> None:
    """Validate all model-facing roles against the frozen metadata-only rule."""
    if set(plan) != {
        *MODEL_INPUT_ROLES,
        "outer_evaluation_unit",
        "stanford_source_family_count",
        "third_party_split_metadata_role",
        "unknown_alias_policy",
    }:
        raise StanfordSplitFirewallA18Error("A18 firewall plan keys drifted")
    if plan["outer_evaluation_unit"] != "source_family_id":
        raise StanfordSplitFirewallA18Error("Stanford outer unit is not source family")
    if plan["stanford_source_family_count"] != 1:
        raise StanfordSplitFirewallA18Error("Stanford was split into multiple families")
    if plan["third_party_split_metadata_role"] != "wrapper_provenance_only":
        raise StanfordSplitFirewallA18Error("third-party split role drifted")
    if plan["unknown_alias_policy"] != "fail_closed":
        raise StanfordSplitFirewallA18Error("unknown alias policy drifted")
    normalized_forbidden = {_normalized(value) for value in FORBIDDEN_FIELD_MARKERS}
    for role in MODEL_INPUT_ROLES:
        values = _strings(plan[role])
        for value in values:
            normalized = _normalized(value)
            if normalized in normalized_forbidden or (
                "batterylife" in normalized and any(
                    token in normalized for token in ("split", "train", "val", "test")
                )
            ):
                raise StanfordSplitFirewallA18Error(
                    f"third-party split metadata reached {role}"
                )
