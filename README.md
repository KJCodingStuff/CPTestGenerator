# CPTestGenerator

Generate custom test cases for competitive programming problems.

## What it supports

- Deterministic generation with `--seed` (reproducible)
- Multiple test cases (`t`)
- Field kinds: `int`, `string`, `array`, `permutation`, `matrix`, `tree`, `graph`
- Case modes: `random`, `min`, `max`, `edge`
- Size/value references between fields (e.g. array size uses generated `n`)
- JSON config mode (non-interactive) and interactive prompt mode

## Run

From the repo root:

```powershell
$env:PYTHONPATH = "src"
python -m cptestgenerator --config examples/array.json --print-seed
```

Write to a file:

```powershell
$env:PYTHONPATH = "src"
python -m cptestgenerator --config examples/graph.json --out out.txt --print-seed
```

Interactive mode:

```powershell
$env:PYTHONPATH = "src"
python -m cptestgenerator --interactive
```

## Config format (JSON)

```json
{
  "t": 3,
  "seed": 42,
  "print_t": true,
  "fields": [
    {"id": "n", "kind": "int", "min": 1, "max": 5},
    {"id": "arr", "kind": "array", "size_ref": "n", "item": {"kind": "int", "min": -5, "max": 5}}
  ],
  "layout": [["n"], ["arr"]]
}
```

Notes:
- `layout` controls output lines per test case. Each token is a field id.
- If `layout` is omitted, each printable field is emitted in order.
- `seed` can be omitted; the tool picks one and can print it with `--print-seed`.

## Field kinds

- `int`: `{ "kind":"int", "min":-10, "max":10, "mode":"random|min|max|edge" }`
- `string`: `{ "kind":"string", "min_len":1, "max_len":10, "charset":"lower|upper|alpha|alnum|digits|binary|custom", "custom":"abc" }`
- `array`: `{ "kind":"array", "min_size":1, "max_size":5, "item":{...}, "distinct":false, "sorted_order":"none|asc|desc" }`
- `permutation`: `{ "kind":"permutation", "n":5, "start":1 }`
- `matrix`: `{ "kind":"matrix", "rows":2, "cols":3, "item":{...} }`
- `tree`: `{ "kind":"tree", "n":5, "start":1, "weighted":false }`
- `graph`: `{ "kind":"graph", "n":5, "m":6, "directed":false, "connected":true, "simple":true, "weighted":false }`

`n/m/rows/cols/size` can reference previous int fields using `*_ref` (e.g. `"size_ref":"n"`).

## Examples

See `examples/`:
- `examples/array.json`
- `examples/permutation.json`
- `examples/graph.json`
