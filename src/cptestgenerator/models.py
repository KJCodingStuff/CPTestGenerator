from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

CaseMode = Literal["random", "min", "max", "edge"]


@dataclass
class IntSpec:
    kind: Literal["int"] = "int"
    name: str = ""
    min: int = 0
    max: int = 0
    mode: CaseMode = "random"


@dataclass
class StringSpec:
    kind: Literal["string"] = "string"
    name: str = ""
    min_len: int = 1
    max_len: int = 1
    charset: str = "lower"
    custom: str = ""
    mode: CaseMode = "random"


@dataclass
class ArraySpec:
    kind: Literal["array"] = "array"
    name: str = ""
    min_size: int = 1
    max_size: int = 1
    size_ref: str | None = None
    item: "Spec" = field(default_factory=lambda: IntSpec(min=0, max=1))
    distinct: bool = False
    sorted_order: Literal["none", "asc", "desc"] = "none"
    mode: CaseMode = "random"


@dataclass
class PermutationSpec:
    kind: Literal["permutation"] = "permutation"
    name: str = ""
    n: int | None = None
    n_ref: str | None = None
    start: int = 1


@dataclass
class MatrixSpec:
    kind: Literal["matrix"] = "matrix"
    name: str = ""
    rows: int | None = None
    cols: int | None = None
    rows_ref: str | None = None
    cols_ref: str | None = None
    item: "Spec" = field(default_factory=lambda: IntSpec(min=0, max=1))
    mode: CaseMode = "random"


@dataclass
class TreeSpec:
    kind: Literal["tree"] = "tree"
    name: str = ""
    n: int | None = None
    n_ref: str | None = None
    start: int = 1
    weighted: bool = False
    weight_min: int = 1
    weight_max: int = 1
    mode: CaseMode = "random"


@dataclass
class GraphSpec:
    kind: Literal["graph"] = "graph"
    name: str = ""
    n: int | None = None
    m: int | None = None
    n_ref: str | None = None
    m_ref: str | None = None
    start: int = 1
    directed: bool = False
    connected: bool = False
    simple: bool = True
    weighted: bool = False
    weight_min: int = 1
    weight_max: int = 1
    mode: CaseMode = "random"


Spec = IntSpec | StringSpec | ArraySpec | PermutationSpec | MatrixSpec | TreeSpec | GraphSpec


@dataclass
class FieldSpec:
    id: str
    spec: Spec
    per_testcase: bool = True
    print_value: bool = True


@dataclass
class TestcaseSpec:
    t: int = 1
    seed: int | None = None
    print_t: bool = True
    fields: list[FieldSpec] = field(default_factory=list)
    layout: list[list[str]] = field(default_factory=list)  # each line: field ids or tokens
