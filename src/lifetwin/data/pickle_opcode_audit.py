from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import pickletools
from typing import BinaryIO


class PickleOpcodeAuditError(ValueError):
    """Raised when a Pickle stream cannot be statically inventoried fail-closed."""


@dataclass(frozen=True, order=True)
class PickleGlobalReference:
    module: str
    name: str


@dataclass(frozen=True)
class PickleOpcodeAudit:
    protocol: int | None
    opcode_count: int
    opcode_counts: tuple[tuple[str, int], ...]
    global_references: tuple[PickleGlobalReference, ...]
    persistent_reference_opcode_count: int
    extension_opcode_count: int
    out_of_band_buffer_opcode_count: int
    reduce_opcode_count: int
    build_opcode_count: int
    stop_opcode_count: int
    trailing_byte_count_at_least_one: int


_STRING_OPCODES = frozenset(
    {
        "UNICODE",
        "BINUNICODE",
        "SHORT_BINUNICODE",
        "BINUNICODE8",
    }
)
_GET_OPCODES = frozenset({"GET", "BINGET", "LONG_BINGET"})
_PUT_OPCODES = frozenset({"PUT", "BINPUT", "LONG_BINPUT"})
_STACK_GLOBAL_BRIDGE_OPCODES = frozenset(
    {"MEMOIZE", "PUT", "BINPUT", "LONG_BINPUT", "FRAME"}
)
_PERSISTENT_REFERENCE_OPCODES = frozenset({"PERSID", "BINPERSID"})
_EXTENSION_OPCODES = frozenset({"EXT1", "EXT2", "EXT4"})
_OUT_OF_BAND_BUFFER_OPCODES = frozenset({"NEXT_BUFFER", "READONLY_BUFFER"})
_UNKNOWN = object()


def _memo_index(value: object, *, opcode_name: str) -> int:
    try:
        index = int(value)
    except (TypeError, ValueError) as exc:
        raise PickleOpcodeAuditError(
            f"{opcode_name} contains a non-integer memo index"
        ) from exc
    if index < 0:
        raise PickleOpcodeAuditError(
            f"{opcode_name} contains a negative memo index"
        )
    return index


def _direct_global(value: object) -> PickleGlobalReference:
    if not isinstance(value, str):
        raise PickleOpcodeAuditError("GLOBAL contains a non-string argument")
    parts = value.split(" ", 1)
    if len(parts) != 2 or not all(parts):
        raise PickleOpcodeAuditError("GLOBAL module/name encoding is invalid")
    return PickleGlobalReference(module=parts[0], name=parts[1])


def audit_pickle_opcodes(stream: BinaryIO) -> PickleOpcodeAudit:
    """Inventory Pickle opcodes without importing globals or rebuilding objects."""

    memo: dict[int, object] = {}
    current_top: object = _UNKNOWN
    recent_stack_global_operands: list[object] = []
    opcode_counts: Counter[str] = Counter()
    global_references: set[PickleGlobalReference] = set()
    protocol: int | None = None
    previous_opcode: str | None = None

    try:
        operations = pickletools.genops(stream)
        for opcode, argument, _position in operations:
            name = opcode.name
            opcode_counts[name] += 1
            if name == "PROTO":
                if protocol is not None:
                    raise PickleOpcodeAuditError("Pickle stream has repeated PROTO")
                protocol = int(argument)

            if name in _STRING_OPCODES:
                if not isinstance(argument, str):
                    raise PickleOpcodeAuditError(
                        f"{name} decoded to a non-string argument"
                    )
                if previous_opcode not in (
                    _STRING_OPCODES
                    | _GET_OPCODES
                    | _STACK_GLOBAL_BRIDGE_OPCODES
                ):
                    recent_stack_global_operands.clear()
                current_top = argument
                recent_stack_global_operands.append(argument)
            elif name in _GET_OPCODES:
                if previous_opcode not in (
                    _STRING_OPCODES
                    | _GET_OPCODES
                    | _STACK_GLOBAL_BRIDGE_OPCODES
                ):
                    recent_stack_global_operands.clear()
                current_top = memo.get(
                    _memo_index(argument, opcode_name=name), _UNKNOWN
                )
                recent_stack_global_operands.append(current_top)
            elif name == "MEMOIZE":
                memo[len(memo)] = current_top
            elif name in _PUT_OPCODES:
                memo[_memo_index(argument, opcode_name=name)] = current_top
            elif name == "GLOBAL":
                reference = _direct_global(argument)
                global_references.add(reference)
                current_top = reference
                recent_stack_global_operands.clear()
            elif name == "STACK_GLOBAL":
                if len(recent_stack_global_operands) < 2:
                    raise PickleOpcodeAuditError(
                        "STACK_GLOBAL operands cannot be resolved statically"
                    )
                module, symbol = recent_stack_global_operands[-2:]
                if not isinstance(module, str) or not isinstance(symbol, str):
                    raise PickleOpcodeAuditError(
                        "STACK_GLOBAL operands are not memoized strings"
                    )
                reference = PickleGlobalReference(module=module, name=symbol)
                global_references.add(reference)
                current_top = reference
                recent_stack_global_operands.clear()
            elif name not in _STACK_GLOBAL_BRIDGE_OPCODES:
                current_top = _UNKNOWN
                recent_stack_global_operands.clear()

            previous_opcode = name
    except PickleOpcodeAuditError:
        raise
    except (EOFError, ValueError) as exc:
        raise PickleOpcodeAuditError("Pickle opcode stream is malformed") from exc

    if opcode_counts["STOP"] != 1:
        raise PickleOpcodeAuditError("Pickle stream must contain exactly one STOP")
    trailing = int(stream.read(1) != b"")
    return PickleOpcodeAudit(
        protocol=protocol,
        opcode_count=sum(opcode_counts.values()),
        opcode_counts=tuple(sorted(opcode_counts.items())),
        global_references=tuple(sorted(global_references)),
        persistent_reference_opcode_count=sum(
            opcode_counts[name] for name in _PERSISTENT_REFERENCE_OPCODES
        ),
        extension_opcode_count=sum(
            opcode_counts[name] for name in _EXTENSION_OPCODES
        ),
        out_of_band_buffer_opcode_count=sum(
            opcode_counts[name] for name in _OUT_OF_BAND_BUFFER_OPCODES
        ),
        reduce_opcode_count=opcode_counts["REDUCE"],
        build_opcode_count=opcode_counts["BUILD"],
        stop_opcode_count=opcode_counts["STOP"],
        trailing_byte_count_at_least_one=trailing,
    )
