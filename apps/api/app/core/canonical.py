"""P3 shared strict canonical JSON / hashing helpers (D05 §5.1).

P3-only helper. P1/P2 frozen canonical/request_hash behavior is intentionally
NOT changed and NOT reused by P3 code. Strict JSON type tree only:
dict (str keys), list, str, int, bool, None. Floats (including NaN/Infinity),
Decimal, bytes, UUID/date/datetime instances, enums, tuples, sets and custom
objects are rejected fail-closed with SerializationError.
"""

from __future__ import annotations

import hashlib
import json
from enum import Enum
from typing import Final, cast

SHA256_HEX_LENGTH: Final = 64


class SerializationError(ValueError):
    """Input is outside the strict JSON type tree; no hash may be produced."""


def validate_json_tree(value: object) -> None:
    value_type = type(value)
    if value is None or value_type is bool or value_type is str:
        return
    if value_type is int:
        return
    if value_type is list:
        for item in cast(list[object], value):
            validate_json_tree(item)
        return
    if value_type is dict:
        for key, item in cast(dict[object, object], value).items():
            if type(key) is not str:
                raise SerializationError("object keys must be plain str")
            validate_json_tree(item)
        return
    if isinstance(value, Enum):
        raise SerializationError("unprojected enum instance is not allowed")
    raise SerializationError(f"type {value_type.__name__} is not allowed in strict JSON")


def canonical_json_strict(obj: object) -> bytes:
    validate_json_tree(obj)
    return json.dumps(
        obj,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def sha256_hex(obj: object) -> str:
    return hashlib.sha256(canonical_json_strict(obj)).hexdigest()


def is_sha256_hex(value: str) -> bool:
    return len(value) == SHA256_HEX_LENGTH and all(ch in "0123456789abcdef" for ch in value)
