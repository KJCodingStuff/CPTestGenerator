from __future__ import annotations

import random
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
from .validate import (
    MAX_GENERATED_ITEMS,
    SpecError,
    _max_simple_edges,
    resolve_charset,
    validate_testcase,
)


def _pick_mode(rng: random.Random, mode: str, lo: int, hi: int) -> int:
    if lo > hi:
        raise SpecError(f"invalid range: {lo} > {hi}")
    if mode == "min":
        return lo
    if mode == "max":
        return hi
    if mode == "edge":
        candidates = [lo, hi]
        if lo + 1 <= hi:
            candidates.append(lo + 1)
        if hi - 1 >= lo:
            candidates.append(hi - 1)
        candidates.append((lo + hi) // 2)
        uniq = []
        seen = set()
        for c in candidates:
            if lo <= c <= hi and c not in seen:
                seen.add(c)
                uniq.append(c)
        return rng.choice(uniq)
    return rng.randint(lo, hi)


def _resolve_int(value: int | None, ref: str | None, ctx: dict[str, Any], path: str) -> int:
    if ref is not None:
        if ref not in ctx:
            raise SpecError(f"{path}: reference '{ref}' is not defined")
        v = ctx[ref]
        if not isinstance(v, int):
            raise SpecError(f"{path}: reference '{ref}' must resolve to int")
        return v
    if value is None:
        raise SpecError(f"{path}: value is required")
    return value


def gen_int(spec: IntSpec, rng: random.Random) -> int:
    return _pick_mode(rng, spec.mode, spec.min, spec.max)


def gen_string(spec: StringSpec, rng: random.Random) -> str:
    charset = resolve_charset(spec)
    length = _pick_mode(rng, spec.mode, spec.min_len, spec.max_len)
    if length < 0:
        raise SpecError("string length must be non-negative")
    if not charset:
        raise SpecError("string charset must not be empty")
    if spec.mode == "edge" and length > 1:
        pattern = rng.choice(["random", "same", "alt"])
        if pattern == "same":
            return rng.choice(charset) * length
        if pattern == "alt" and len(charset) > 1:
            a, b = rng.sample(list(charset), 2)
            return "".join(a if i % 2 == 0 else b for i in range(length))
    return "".join(rng.choice(charset) for _ in range(length))


def _ensure_total(count: int, path: str) -> None:
    if count > MAX_GENERATED_ITEMS:
        raise SpecError(f"{path}: generated item count {count} exceeds limit {MAX_GENERATED_ITEMS}")


def gen_array(spec: ArraySpec, rng: random.Random, ctx: dict[str, Any], path: str) -> list[Any]:
    if spec.size_ref is not None:
        size = _resolve_int(None, spec.size_ref, ctx, path + ".size")
        if size < 0:
            raise SpecError(f"{path}.size: must be non-negative")
    else:
        size = _pick_mode(rng, spec.mode, spec.min_size, spec.max_size)
    _ensure_total(size, path)

    if spec.distinct:
        if not isinstance(spec.item, IntSpec):
            raise SpecError(f"{path}: distinct is only supported for integer arrays")
        lo, hi = spec.item.min, spec.item.max
        span = hi - lo + 1
        if size > span:
            raise SpecError(f"{path}: cannot generate {size} distinct ints from range of size {span}")
        if span > size * 6 and span > 100000:
            seen: set[int] = set()
            out: list[int] = []
            while len(out) < size:
                v = rng.randint(lo, hi)
                if v not in seen:
                    seen.add(v)
                    out.append(v)
            items: list[Any] = out
        else:
            items = list(rng.sample(range(lo, hi + 1), size))
    else:
        items = [generate_spec(spec.item, rng, ctx, f"{path}.item") for _ in range(size)]

    if spec.sorted_order == "asc":
        items = sorted(items)
    elif spec.sorted_order == "desc":
        items = sorted(items, reverse=True)
    return items


def gen_permutation(spec: PermutationSpec, rng: random.Random, ctx: dict[str, Any], path: str) -> list[int]:
    n = _resolve_int(spec.n, spec.n_ref, ctx, path + ".n")
    if n < 0:
        raise SpecError(f"{path}.n must be non-negative")
    _ensure_total(n, path)
    items = list(range(spec.start, spec.start + n))
    rng.shuffle(items)
    return items


def gen_matrix(spec: MatrixSpec, rng: random.Random, ctx: dict[str, Any], path: str) -> list[list[Any]]:
    rows = _resolve_int(spec.rows, spec.rows_ref, ctx, path + ".rows")
    cols = _resolve_int(spec.cols, spec.cols_ref, ctx, path + ".cols")
    if rows < 0 or cols < 0:
        raise SpecError(f"{path}: rows/cols must be non-negative")
    _ensure_total(rows * cols, path)
    return [[generate_spec(spec.item, rng, ctx, f"{path}.item") for _ in range(cols)] for _ in range(rows)]


def gen_tree(spec: TreeSpec, rng: random.Random, ctx: dict[str, Any], path: str) -> list[tuple[int, ...]]:
    n = _resolve_int(spec.n, spec.n_ref, ctx, path + ".n")
    if n < 0:
        raise SpecError(f"{path}.n must be non-negative")
    _ensure_total(max(0, n - 1), path)
    if n <= 1:
        return []
    nodes = list(range(spec.start, spec.start + n))
    edges: list[tuple[int, ...]] = []
    for i in range(1, n):
        u = nodes[i]
        v = nodes[rng.randrange(0, i)]
        if rng.choice([True, False]):
            u, v = v, u
        if spec.weighted:
            w = _pick_mode(rng, spec.mode, spec.weight_min, spec.weight_max)
            edges.append((u, v, w))
        else:
            edges.append((u, v))
    return edges


def gen_graph(spec: GraphSpec, rng: random.Random, ctx: dict[str, Any], path: str) -> list[tuple[int, ...]]:
    n = _resolve_int(spec.n, spec.n_ref, ctx, path + ".n")
    m = _resolve_int(spec.m, spec.m_ref, ctx, path + ".m")
    if n < 0 or m < 0:
        raise SpecError(f"{path}: n/m must be non-negative")
    if spec.simple and m > _max_simple_edges(n, spec.directed):
        raise SpecError(f"{path}: m={m} exceeds max simple edges for n={n}")
    if spec.connected and n > 1 and m < n - 1:
        raise SpecError(f"{path}: connected graph requires m >= n-1")
    if spec.connected and n <= 1 and m > 0 and spec.simple:
        raise SpecError(f"{path}: impossible connected simple graph")
    _ensure_total(m, path)

    nodes = list(range(spec.start, spec.start + n))
    edges: list[tuple[int, int]] = []
    seen: set[tuple[int, int]] = set()

    def key(u: int, v: int) -> tuple[int, int]:
        return (u, v) if spec.directed else (min(u, v), max(u, v))

    def add_edge(u: int, v: int) -> bool:
        if spec.simple:
            if u == v:
                return False
            k = key(u, v)
            if k in seen:
                return False
            seen.add(k)
        edges.append((u, v))
        return True

    if spec.connected and n > 1:
        for i in range(1, n):
            u = nodes[i]
            v = nodes[rng.randrange(0, i)]
            if not spec.directed and rng.choice([True, False]):
                u, v = v, u
            add_edge(u, v)

    attempts = 0
    max_attempts = max(1000, m * 20)
    while len(edges) < m:
        if attempts > max_attempts:
            if spec.simple and n <= 3000:
                candidates: list[tuple[int, int]] = []
                for i in range(n):
                    if spec.directed:
                        for j in range(n):
                            if i == j:
                                continue
                            u, v = nodes[i], nodes[j]
                            if key(u, v) not in seen:
                                candidates.append((u, v))
                    else:
                        for j in range(i + 1, n):
                            u, v = nodes[i], nodes[j]
                            if key(u, v) not in seen:
                                candidates.append((u, v))
                rng.shuffle(candidates)
                for u, v in candidates:
                    if len(edges) >= m:
                        break
                    add_edge(u, v)
                if len(edges) < m:
                    raise SpecError(f"{path}: unable to generate requested edges (got {len(edges)}/{m})")
                break
            raise SpecError(f"{path}: failed to generate graph within attempt limit; constraints may be too tight")
        attempts += 1
        if n == 0:
            raise SpecError(f"{path}: cannot generate edges for empty graph")
        u = nodes[rng.randrange(0, n)]
        v = nodes[rng.randrange(0, n)]
        add_edge(u, v)

    out: list[tuple[int, ...]] = []
    for u, v in edges:
        if spec.weighted:
            w = _pick_mode(rng, spec.mode, spec.weight_min, spec.weight_max)
            out.append((u, v, w))
        else:
            out.append((u, v))
    return out


def generate_spec(spec: Any, rng: random.Random, ctx: dict[str, Any], path: str = "spec") -> Any:
    if isinstance(spec, IntSpec):
        return gen_int(spec, rng)
    if isinstance(spec, StringSpec):
        return gen_string(spec, rng)
    if isinstance(spec, ArraySpec):
        return gen_array(spec, rng, ctx, path)
    if isinstance(spec, PermutationSpec):
        return gen_permutation(spec, rng, ctx, path)
    if isinstance(spec, MatrixSpec):
        return gen_matrix(spec, rng, ctx, path)
    if isinstance(spec, TreeSpec):
        return gen_tree(spec, rng, ctx, path)
    if isinstance(spec, GraphSpec):
        return gen_graph(spec, rng, ctx, path)
    raise SpecError(f"{path}: unknown spec type {type(spec).__name__}")


def format_value(value: Any) -> list[str]:
    if isinstance(value, list):
        if len(value) == 0:
            return []
        if all(isinstance(x, list) for x in value):
            lines: list[str] = []
            for row in value:
                row_lines = format_value(row)
                lines.extend(row_lines if row_lines else [""])
            return lines
        if all(isinstance(x, tuple) for x in value):
            return [" ".join(map(str, row)) for row in value]
        return [" ".join(map(str, value))]
    if isinstance(value, tuple):
        return [" ".join(map(str, value))]
    return [str(value)]


def generate_testcases(spec: TestcaseSpec) -> tuple[str, int]:
    validate_testcase(spec)
    seed = spec.seed if spec.seed is not None else random.SystemRandom().randrange(0, 2**32)
    rng = random.Random(seed)

    lines: list[str] = []
    if spec.print_t:
        lines.append(str(spec.t))

    layout = spec.layout or [[f.id] for f in spec.fields if f.print_value]

    for _ in range(spec.t):
        ctx: dict[str, Any] = {}
        for field in spec.fields:
            ctx[field.id] = generate_spec(field.spec, rng, ctx, field.id)

        for row in layout:
            row_lines: list[list[str]] = []
            for token in row:
                if token not in ctx:
                    raise SpecError(f"layout references unknown field {token!r}")
                row_lines.append(format_value(ctx[token]))

            if row_lines and all(len(x) == 1 for x in row_lines):
                lines.append(" ".join(x[0] for x in row_lines))
            else:
                for part in row_lines:
                    if not part:
                        lines.append("")
                    else:
                        lines.extend(part)

    return "\n".join(lines) + "\n", seed
