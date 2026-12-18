from __future__ import annotations

import string as _string
from typing import Any

from .models import (
    ArraySpec,
    FieldSpec,
    GraphSpec,
    IntSpec,
    MatrixSpec,
    PermutationSpec,
    StringSpec,
    TestcaseSpec,
    TreeSpec,
)

STRING_PRESETS = {
    "lower": _string.ascii_lowercase,
    "alphalower": _string.ascii_lowercase,
    "upper": _string.ascii_uppercase,
    "alphaupper": _string.ascii_uppercase,
    "alpha": _string.ascii_letters,
    "alnum": _string.ascii_letters + _string.digits,
    "alphanumeric": _string.ascii_letters + _string.digits,
    "digits": _string.digits,
    "numeric": _string.digits,
    "binary": "01",
}

MAX_NESTING_DEPTH = 3
MAX_GENERATED_ITEMS = 2_000_000


class SpecError(ValueError):
    pass


def _err(msg: str) -> None:
    raise SpecError(msg)


def _check_range(name: str, lo: int, hi: int) -> None:
    if lo > hi:
        _err(f"{name}: min ({lo}) must be <= max ({hi})")


def validate_int(spec: IntSpec, path: str) -> None:
    _check_range(path, spec.min, spec.max)
    if spec.mode not in {"random", "min", "max", "edge"}:
        _err(f"{path}: invalid mode {spec.mode!r}")


def resolve_charset(spec: StringSpec) -> str:
    key = spec.charset.strip().lower()
    if key == "custom":
        if not spec.custom:
            _err("string.custom charset must not be empty")
        return spec.custom
    if key not in STRING_PRESETS:
        _err(f"string.charset must be one of {sorted(STRING_PRESETS)} or 'custom'")
    return STRING_PRESETS[key]


def validate_string(spec: StringSpec, path: str) -> None:
    if spec.min_len < 0 or spec.max_len < 0:
        _err(f"{path}: string lengths must be non-negative")
    _check_range(f"{path}.length", spec.min_len, spec.max_len)
    charset = resolve_charset(spec)
    if not charset:
        _err(f"{path}: charset must not be empty")
    if spec.mode not in {"random", "min", "max", "edge"}:
        _err(f"{path}: invalid mode {spec.mode!r}")


def _resolve_ref(name: str | None, ctx: dict[str, Any], path: str) -> int | None:
    if name is None:
        return None
    if name not in ctx:
        _err(f"{path}: reference '{name}' is not defined before use")
    val = ctx[name]
    if not isinstance(val, int):
        _err(f"{path}: reference '{name}' must resolve to int, got {type(val).__name__}")
    return val


def _resolve_size(value: int | None, ref: str | None, ctx: dict[str, Any], path: str) -> int:
    resolved = _resolve_ref(ref, ctx, path) if ref else None
    if resolved is not None:
        if value is not None and value != resolved:
            # explicit value acts as default only when ref missing; ref wins
            pass
        value = resolved
    if value is None:
        _err(f"{path}: size/value is required")
    return value


def validate_array(spec: ArraySpec, path: str, depth: int = 0, ctx_keys: set[str] | None = None) -> None:
    if depth > MAX_NESTING_DEPTH:
        _err(f"{path}: nesting depth exceeds {MAX_NESTING_DEPTH}")
    if spec.size_ref is None:
        if spec.min_size < 0 or spec.max_size < 0:
            _err(f"{path}: sizes must be non-negative")
        _check_range(f"{path}.size", spec.min_size, spec.max_size)
    if spec.sorted_order not in {"none", "asc", "desc"}:
        _err(f"{path}: invalid sorted_order {spec.sorted_order!r}")
    if spec.mode not in {"random", "min", "max", "edge"}:
        _err(f"{path}: invalid mode {spec.mode!r}")
    validate_spec(spec.item, f"{path}.item", depth + 1, ctx_keys)
    if spec.distinct:
        if not isinstance(spec.item, IntSpec):
            _err(f"{path}: distinct is only supported for integer arrays")
        # feasibility checked at generation when size known; static check for fixed sizes
        if spec.size_ref is None:
            max_size = spec.max_size
            span = spec.item.max - spec.item.min + 1
            if max_size > span:
                _err(f"{path}: distinct array needs size <= value span ({max_size} > {span})")


def validate_permutation(spec: PermutationSpec, path: str) -> None:
    if spec.n is None and spec.n_ref is None:
        _err(f"{path}: n is required")
    if spec.n is not None and spec.n < 0:
        _err(f"{path}: n must be non-negative")
    # start can be any int (including 0 or negative) if user wants; no constraint


def validate_matrix(spec: MatrixSpec, path: str, depth: int = 0, ctx_keys: set[str] | None = None) -> None:
    if depth > MAX_NESTING_DEPTH:
        _err(f"{path}: nesting depth exceeds {MAX_NESTING_DEPTH}")
    for label, val, ref in [("rows", spec.rows, spec.rows_ref), ("cols", spec.cols, spec.cols_ref)]:
        if val is None and ref is None:
            _err(f"{path}: {label} is required")
        if val is not None and val < 0:
            _err(f"{path}: {label} must be non-negative")
    validate_spec(spec.item, f"{path}.item", depth + 1, ctx_keys)


def validate_tree(spec: TreeSpec, path: str) -> None:
    if spec.n is None and spec.n_ref is None:
        _err(f"{path}: n is required")
    if spec.n is not None and spec.n < 1 and not (spec.n == 0):
        # allow 0? no, tree with 0 nodes is unusual; keep >=1 unless explicit
        _err(f"{path}: n must be >= 1")
    if spec.weighted:
        _check_range(f"{path}.weight", spec.weight_min, spec.weight_max)
    if spec.mode not in {"random", "min", "max", "edge"}:
        _err(f"{path}: invalid mode {spec.mode!r}")


def _max_simple_edges(n: int, directed: bool) -> int:
    if n <= 0:
        return 0
    return n * (n - 1) if directed else n * (n - 1) // 2


def validate_graph(spec: GraphSpec, path: str) -> None:
    if spec.n is None and spec.n_ref is None:
        _err(f"{path}: n is required")
    if spec.m is None and spec.m_ref is None:
        _err(f"{path}: m is required")
    if spec.n is not None and spec.n < 0:
        _err(f"{path}: n must be non-negative")
    if spec.m is not None and spec.m < 0:
        _err(f"{path}: m must be non-negative")
    if spec.weighted:
        _check_range(f"{path}.weight", spec.weight_min, spec.weight_max)
    if spec.mode not in {"random", "min", "max", "edge"}:
        _err(f"{path}: invalid mode {spec.mode!r}")
    # static feasibility when fixed
    if spec.n is not None and spec.m is not None:
        n, m = spec.n, spec.m
        if spec.simple and m > _max_simple_edges(n, spec.directed):
            _err(f"{path}: m={m} exceeds max simple edges for n={n} ({_max_simple_edges(n, spec.directed)})")
        if spec.connected:
            if n == 0:
                if m != 0:
                    _err(f"{path}: empty graph cannot have edges")
            elif n == 1:
                if spec.simple and m > 0:
                    _err(f"{path}: single-node simple graph cannot have edges")
            else:
                if m < n - 1:
                    _err(f"{path}: connected graph requires m >= n-1 ({m} < {n-1})")


def validate_spec(spec: Any, path: str = "spec", depth: int = 0, ctx_keys: set[str] | None = None) -> None:
    if isinstance(spec, IntSpec):
        validate_int(spec, path)
    elif isinstance(spec, StringSpec):
        validate_string(spec, path)
    elif isinstance(spec, ArraySpec):
        validate_array(spec, path, depth, ctx_keys)
    elif isinstance(spec, PermutationSpec):
        validate_permutation(spec, path)
    elif isinstance(spec, MatrixSpec):
        validate_matrix(spec, path, depth, ctx_keys)
    elif isinstance(spec, TreeSpec):
        validate_tree(spec, path)
    elif isinstance(spec, GraphSpec):
        validate_graph(spec, path)
    else:
        _err(f"{path}: unknown spec type {type(spec).__name__}")


def validate_testcase(spec: TestcaseSpec) -> None:
    if spec.t < 1:
        _err("t must be >= 1")
    seen: set[str] = set()
    for i, field in enumerate(spec.fields):
        if not field.id:
            _err(f"fields[{i}]: id is required")
        if field.id in seen:
            _err(f"fields[{i}]: duplicate id {field.id!r}")
        seen.add(field.id)
        validate_spec(field.spec, f"fields[{i}]({field.id})", ctx_keys=seen)
    if spec.layout:
        for row in spec.layout:
            for token in row:
                if token not in seen and not token.startswith("$"):
                    # allow literal tokens? keep strict for now
                    _err(f"layout references unknown field {token!r}")
    # basic sanity for total size is done at generation
