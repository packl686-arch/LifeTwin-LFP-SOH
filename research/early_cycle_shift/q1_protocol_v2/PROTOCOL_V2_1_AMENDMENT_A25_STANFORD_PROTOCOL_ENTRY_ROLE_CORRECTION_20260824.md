# LifeTwin V2.1/A25 — Stanford protocol-entry role correction

Frozen at 2026-08-24 11:02:06 CST while A23 was running (last seen 160/181), before its final aggregate, before A24 execution, and before A25 implementation.

A22 found six anonymous unknown mapping-key hashes in all 181 members. A deterministic SHA-256 comparison against `HUST_RESTRICTED_SCHEMA_PROBE_V0.json`—written on 2026-08-22, before A23/A24—maps them exactly to `end_soc`, `end_voltage_in_V`, `power_in_W`, `rate_in_C`, `start_soc`, and `start_voltage_in_V`. That preexisting schema also fixes `current_in_A` and `voltage_in_V` as protocol-entry fields. No Stanford numeric value or endpoint was opened to make this correction.

A23 and A24 recognize only root, cycle-record, and auxiliary roles, so they would falsely treat valid `charge_protocol` and `discharge_protocol` entries as unknown or misplaced. A23 continues unchanged and its files remain immutable; its hierarchy is superseded for protocol-role completeness. A24 was never executed and its run ID is retired without execution.

A25 adds two direct-root optional roles: if `charge_protocol` or `discharge_protocol` exists, it must be a nonempty list whose direct entries are mappings containing exactly the eight preexisting required fields. Protocol `current_in_A` and `voltage_in_V` neither count as misplaced nor satisfy a cycle record. The six operating-condition fields are legal only in protocol entries. All unmatched keys and forbidden outcome/split keys still fail closed.

A25 inherits A24 callsite provenance but remains nonexecuting and nonnumeric. It does not establish endpoint support, measurement comparability, source count, model performance, or JCR Q1 readiness.
