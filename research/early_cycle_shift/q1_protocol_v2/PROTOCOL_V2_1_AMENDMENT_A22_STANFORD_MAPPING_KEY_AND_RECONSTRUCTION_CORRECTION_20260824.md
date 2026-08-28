# LifeTwin V2.1/A22 — mapping-key and reconstruction correction

Frozen at 2026-08-24 09:19 CST while A21 was still running (last seen 50/181), before its final aggregate and before A22 implementation.

Two adversarial facts already invalidate A21's intended interpretation: a documented string used only as a value is falsely counted as a key, and an ordinary NumPy protocol-4 Pickle legitimately uses `STACK_GLOBAL`, `REDUCE`, and `BUILD`. A21 therefore continues unchanged but is inventory-only regardless of its internal gate label.

A22 counts a key only at proven mapping-key stack positions. Required core, optional allowed, forbidden leakage/outcome, and unknown fields are frozen separately. NumPy reconstruction globals in the exact prelisted allowlist are classified as `requires_known_reconstruction_not_malicious`; unknown globals block future deserialization. Container/CRC, schema, and reconstruction dependency decisions are separate.

A22 still executes no reconstruction and interprets no numeric values. Passing it cannot establish endpoint support, measurement comparability, source count, model performance, or JCR Q1 readiness.
