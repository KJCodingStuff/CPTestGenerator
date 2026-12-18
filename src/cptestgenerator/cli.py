from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .generate import generate_testcases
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
from .prompts import prompt_testcase_spec
from .screens import start_screen
from .validate import SpecError


def _spec_from_dict(data: dict[str, Any]):
    kind = str(data.get("kind", "")).lower()
    mode = data.get("mode", "random")
    if kind == "int":
        return IntSpec(name=data.get("name", ""), min=int(data["min"]), max=int(data["max"]), mode=mode)
    if kind == "string":
        return StringSpec(
            name=data.get("name", ""),
            min_len=int(data.get("min_len", data.get("length", 1))),
            max_len=int(data.get("max_len", data.get("length", 1))),
            charset=str(data.get("charset", "lower")),
            custom=str(data.get("custom", "")),
            mode=mode,
        )
    if kind == "array":
        item = _spec_from_dict(data["item"])
        return ArraySpec(
            name=data.get("name", ""),
            min_size=int(data.get("min_size", data.get("size", 0))),
            max_size=int(data.get("max_size", data.get("size", 0))),
            size_ref=data.get("size_ref"),
            item=item,
            distinct=bool(data.get("distinct", False)),
            sorted_order=data.get("sorted_order", "none"),
            mode=mode,
        )
    if kind == "permutation":
        return PermutationSpec(name=data.get("name", ""), n=data.get("n"), n_ref=data.get("n_ref"), start=int(data.get("start", 1)))
    if kind == "matrix":
        return MatrixSpec(
            name=data.get("name", ""),
            rows=data.get("rows"),
            cols=data.get("cols"),
            rows_ref=data.get("rows_ref"),
            cols_ref=data.get("cols_ref"),
            item=_spec_from_dict(data["item"]),
            mode=mode,
        )
    if kind == "tree":
        return TreeSpec(
            name=data.get("name", ""),
            n=data.get("n"),
            n_ref=data.get("n_ref"),
            start=int(data.get("start", 1)),
            weighted=bool(data.get("weighted", False)),
            weight_min=int(data.get("weight_min", 1)),
            weight_max=int(data.get("weight_max", 1)),
            mode=mode,
        )
    if kind == "graph":
        return GraphSpec(
            name=data.get("name", ""),
            n=data.get("n"),
            m=data.get("m"),
            n_ref=data.get("n_ref"),
            m_ref=data.get("m_ref"),
            start=int(data.get("start", 1)),
            directed=bool(data.get("directed", False)),
            connected=bool(data.get("connected", False)),
            simple=bool(data.get("simple", True)),
            weighted=bool(data.get("weighted", False)),
            weight_min=int(data.get("weight_min", 1)),
            weight_max=int(data.get("weight_max", 1)),
            mode=mode,
        )
    raise SpecError(f"Unknown field kind: {kind!r}")


def load_testcase_spec(path: str | Path) -> TestcaseSpec:
    data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    fields = []
    for item in data.get("fields", []):
        spec_data = dict(item)
        spec_data.setdefault("name", item.get("id", ""))
        fields.append(
            FieldSpec(
                id=item["id"],
                spec=_spec_from_dict(spec_data),
                per_testcase=bool(item.get("per_testcase", True)),
                print_value=bool(item.get("print_value", True)),
            )
        )
    layout = data.get("layout")
    if layout is not None:
        layout = [[str(tok) for tok in row] for row in layout]
    else:
        layout = []
    return TestcaseSpec(
        t=int(data.get("t", 1)),
        seed=data.get("seed"),
        print_t=bool(data.get("print_t", True)),
        fields=fields,
        layout=layout,
    )


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="cptestgenerator", description="Competitive programming testcase generator")
    p.add_argument("--config", help="Path to JSON spec config")
    p.add_argument("--out", help="Write output to file instead of stdout")
    p.add_argument("--seed", type=int, help="Override seed")
    p.add_argument("--t", type=int, help="Override number of test cases")
    p.add_argument("--print-seed", action="store_true", help="Print seed to stderr")
    p.add_argument("--interactive", action="store_true", help="Force interactive mode")
    p.add_argument("--no-banner", action="store_true", help="Do not print banner in interactive mode")
    return p


def run(args: argparse.Namespace) -> int:
    try:
        if args.config:
            spec = load_testcase_spec(args.config)
        else:
            if not args.no_banner:
                start_screen()
            spec = prompt_testcase_spec()

        if args.seed is not None:
            spec.seed = args.seed
        if args.t is not None:
            spec.t = args.t

        output, used_seed = generate_testcases(spec)

        if args.out:
            Path(args.out).write_text(output, encoding="utf-8")
            if args.print_seed or args.seed is None:
                print(f"Seed: {used_seed}", file=sys.stderr)
                print(f"Wrote: {args.out}", file=sys.stderr)
        else:
            sys.stdout.write(output)
            if args.print_seed or (args.config is None and spec.seed is None):
                print(f"Seed: {used_seed}", file=sys.stderr)
        return 0
    except SpecError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("\nCancelled.", file=sys.stderr)
        return 130


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    # default to interactive when no config provided
    return run(args)

