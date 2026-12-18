from __future__ import annotations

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
from .utils import enter_bool, enter_choice, enter_count, enter_line, enter_non_negative, enter_positive, enter_range, enter_type, normalize


def _prompt_mode() -> str:
    return enter_choice("generation mode (random/min/max/edge)", ["random", "min", "max", "edge"])


def prompt_int(name: str) -> IntSpec:
    lo, hi = enter_range("integer value", allow_negative=True)
    mode = _prompt_mode()
    return IntSpec(name=name, min=lo, max=hi, mode=mode)


def prompt_string(name: str) -> StringSpec:
    min_len = enter_non_negative("Enter minimum string length:")
    max_len = enter_non_negative("Enter maximum string length:")
    while max_len < min_len:
        print("Invalid range! max must be >= min.")
        max_len = enter_non_negative("Enter maximum string length:")
    charset = enter_choice(
        "string charset (lower/upper/alpha/alnum/digits/binary/custom)",
        ["lower", "alphalower", "upper", "alphaupper", "alpha", "alnum", "alphanumeric", "digits", "numeric", "binary", "custom"],
    )
    custom = ""
    if charset == "custom":
        while not custom:
            custom = enter_line("Enter custom charset (characters):").strip()
            if not custom:
                print("Custom charset must not be empty.")
    mode = _prompt_mode()
    return StringSpec(name=name, min_len=min_len, max_len=max_len, charset=charset, custom=custom, mode=mode)


def prompt_array(name: str, depth: int = 0, known_ids: list[str] | None = None) -> ArraySpec:
    known_ids = known_ids or []
    if depth > 2:
        print("Max nesting depth reached; using integer items.")
        item = prompt_int(name + "_item")
        lo, hi = enter_range("array size", validator=lambda x: x >= 0)
        return ArraySpec(name=name, min_size=lo, max_size=hi, item=item)

    use_ref = False
    if known_ids:
        use_ref = enter_bool("Use an existing field as array size reference?", default=False)
    size_ref = None
    min_size = max_size = 0
    if use_ref:
        size_ref = enter_choice(f"size reference ({', '.join(known_ids)})", known_ids)
    else:
        min_size, max_size = enter_range("array size", validator=lambda x: x >= 0)

    print("Array item type options: int, string")
    if depth < 2:
        print("  (nested arrays also supported)")
    item_kind = enter_choice("array item type", ["int", "string", "array"] if depth < 2 else ["int", "string"])
    if item_kind == "int":
        item = prompt_int(name + "_item")
    elif item_kind == "string":
        item = prompt_string(name + "_item")
    else:
        item = prompt_array(name + "_item", depth + 1, known_ids)

    distinct = False
    sorted_order = "none"
    if isinstance(item, IntSpec):
        distinct = enter_bool("Require distinct integers?", default=False)
        if enter_bool("Sort array?", default=False):
            sorted_order = enter_choice("sort order (asc/desc)", ["asc", "desc"])
    mode = _prompt_mode()
    return ArraySpec(name=name, min_size=min_size, max_size=max_size, size_ref=size_ref, item=item, distinct=distinct, sorted_order=sorted_order, mode=mode)


def prompt_permutation(name: str, known_ids: list[str] | None = None) -> PermutationSpec:
    known_ids = known_ids or []
    n_ref = None
    n = None
    if known_ids and enter_bool("Use an existing field as n reference?", default=False):
        n_ref = enter_choice(f"n reference ({', '.join(known_ids)})", known_ids)
    else:
        n = enter_positive("Enter n (permutation size):")
    start = 1
    if enter_bool("Use 0-based permutation?", default=False):
        start = 0
    return PermutationSpec(name=name, n=n, n_ref=n_ref, start=start)


def prompt_matrix(name: str, known_ids: list[str] | None = None) -> MatrixSpec:
    known_ids = known_ids or []
    rows_ref = cols_ref = None
    rows = cols = None
    if known_ids and enter_bool("Use existing field for rows?", default=False):
        rows_ref = enter_choice(f"rows reference ({', '.join(known_ids)})", known_ids)
    else:
        rows = enter_non_negative("Enter rows:")
    if known_ids and enter_bool("Use existing field for cols?", default=False):
        cols_ref = enter_choice(f"cols reference ({', '.join(known_ids)})", known_ids)
    else:
        cols = enter_non_negative("Enter cols:")
    item_kind = enter_choice("matrix item type (int/string)", ["int", "string"])
    item = prompt_int(name + "_item") if item_kind == "int" else prompt_string(name + "_item")
    return MatrixSpec(name=name, rows=rows, cols=cols, rows_ref=rows_ref, cols_ref=cols_ref, item=item)


def prompt_tree(name: str, known_ids: list[str] | None = None) -> TreeSpec:
    known_ids = known_ids or []
    n_ref = None
    n = None
    if known_ids and enter_bool("Use existing field as n reference?", default=False):
        n_ref = enter_choice(f"n reference ({', '.join(known_ids)})", known_ids)
    else:
        n = enter_positive("Enter n (number of nodes):")
    start = 0 if enter_bool("Use 0-based node labels?", default=False) else 1
    weighted = enter_bool("Weighted tree?", default=False)
    wmin = wmax = 1
    if weighted:
        wmin, wmax = enter_range("edge weight", allow_negative=True)
    mode = _prompt_mode()
    return TreeSpec(name=name, n=n, n_ref=n_ref, start=start, weighted=weighted, weight_min=wmin, weight_max=wmax, mode=mode)


def prompt_graph(name: str, known_ids: list[str] | None = None) -> GraphSpec:
    known_ids = known_ids or []
    n_ref = m_ref = None
    n = m = None
    if known_ids and enter_bool("Use existing field as n reference?", default=False):
        n_ref = enter_choice(f"n reference ({', '.join(known_ids)})", known_ids)
    else:
        n = enter_non_negative("Enter n (number of nodes):")
    if known_ids and enter_bool("Use existing field as m reference?", default=False):
        m_ref = enter_choice(f"m reference ({', '.join(known_ids)})", known_ids)
    else:
        m = enter_non_negative("Enter m (number of edges):")
    start = 0 if enter_bool("Use 0-based node labels?", default=False) else 1
    directed = enter_bool("Directed graph?", default=False)
    connected = enter_bool("Force connected? (uses a spanning tree base)", default=False)
    simple = enter_bool("Simple graph (no self-loops/multi-edges)?", default=True)
    weighted = enter_bool("Weighted graph?", default=False)
    wmin = wmax = 1
    if weighted:
        wmin, wmax = enter_range("edge weight", allow_negative=True)
    mode = _prompt_mode()
    return GraphSpec(name=name, n=n, m=m, n_ref=n_ref, m_ref=m_ref, start=start, directed=directed, connected=connected, simple=simple, weighted=weighted, weight_min=wmin, weight_max=wmax, mode=mode)


def prompt_field(known_ids: list[str]) -> FieldSpec:
    field_id = ""
    while not field_id:
        field_id = normalize(enter_line("Enter field id (e.g. n, arr, s):"))
        if not field_id:
            print("Field id is required.")
        elif field_id in known_ids:
            print("Field id must be unique.")
            field_id = ""
    kind = enter_choice("field kind (int/string/array/permutation/matrix/tree/graph)", ["int", "string", "array", "permutation", "matrix", "tree", "graph"])
    if kind == "int":
        spec = prompt_int(field_id)
    elif kind == "string":
        spec = prompt_string(field_id)
    elif kind == "array":
        spec = prompt_array(field_id, 0, known_ids)
    elif kind == "permutation":
        spec = prompt_permutation(field_id, known_ids)
    elif kind == "matrix":
        spec = prompt_matrix(field_id, known_ids)
    elif kind == "tree":
        spec = prompt_tree(field_id, known_ids)
    else:
        spec = prompt_graph(field_id, known_ids)
    per_testcase = enter_bool("Generate per test case?", default=True)
    return FieldSpec(id=field_id, spec=spec, per_testcase=per_testcase, print_value=True)


def prompt_testcase_spec() -> TestcaseSpec:
    t = enter_count("test cases")
    print_t = enter_bool("Print t on the first line?", default=True)
    seed_raw = enter_line("Enter seed (blank for random):").strip()
    seed = int(seed_raw) if seed_raw else None

    fields: list[FieldSpec] = []
    known_ids: list[str] = []
    n_fields = enter_positive("Enter number of fields to generate:")
    for i in range(n_fields):
        print(f"--- Field {i + 1}/{n_fields} ---")
        field = prompt_field(known_ids)
        fields.append(field)
        known_ids.append(field.id)

    # Layout
    layout: list[list[str]] = []
    print("Layout: define output lines per test case.")
    print("Enter field ids for each line separated by space (e.g. 'n m' or 'arr').")
    print("Enter a blank line to finish. If no layout is given, each field is printed on its own line.")
    while True:
        line = enter_line("layout line:")
        if not line.strip():
            break
        tokens = [normalize(x) for x in line.replace(",", " ").split()]
        bad = [tok for tok in tokens if tok not in known_ids]
        if bad:
            print(f"Unknown field id(s): {', '.join(bad)}")
            continue
        layout.append(tokens)

    return TestcaseSpec(t=t, seed=seed, print_t=print_t, fields=fields, layout=layout)
