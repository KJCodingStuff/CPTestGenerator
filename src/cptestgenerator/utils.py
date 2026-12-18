def normalize(text: str) -> str:
    return text.strip().lower()


def enter_line(prompt: str = "") -> str:
    if prompt:
        print(prompt, end=" ")
    try:
        return input()
    except EOFError:
        raise SystemExit("Input ended unexpectedly.")


def enter_value(prompt: str = "") -> int:
    while True:
        raw = enter_line(prompt)
        try:
            return int(raw.strip())
        except ValueError:
            print("Invalid input! Input must be an integer.")


def enter_positive(prompt: str = "") -> int:
    while True:
        value = enter_value(prompt)
        if value > 0:
            return value
        print("Invalid input! Input must be positive.")


def enter_non_negative(prompt: str = "") -> int:
    while True:
        value = enter_value(prompt)
        if value >= 0:
            return value
        print("Invalid input! Input must be non-negative.")


def enter_count(entries: str) -> int:
    return enter_positive(f"Enter number of {entries}:")


def parse_ints(raw: str) -> list[int]:
    parts = raw.replace(",", " ").split()
    return [int(p) for p in parts]


def enter_range(entries: str, validator=None, allow_negative: bool = False) -> tuple[int, int]:
    if validator is None:
        validator = (lambda _x: True) if allow_negative else (lambda x: x > 0)
    while True:
        raw = enter_line(f"Enter range (inclusive) of {entries} (low high):")
        try:
            values = parse_ints(raw)
        except ValueError:
            print("Invalid range! Enter two integers.")
            continue
        if len(values) != 2:
            print("Invalid range! Enter exactly two values: low high.")
            continue
        low, high = values
        if validator(low) and validator(high) and low <= high:
            return low, high
        print("Invalid range!")


def enter_range_positive(entries: str) -> tuple[int, int]:
    return enter_range(entries, validator=lambda x: x > 0)


def enter_range_non_negative(entries: str) -> tuple[int, int]:
    return enter_range(entries, validator=lambda x: x >= 0)


def enter_type(entries: str) -> str:
    return normalize(enter_line(f"Enter type of {entries}:"))


def enter_choice(entries: str, choices: list[str]) -> str:
    allowed = {normalize(c) for c in choices}
    while True:
        value = enter_type(entries)
        if value in allowed:
            return value
        print(f"Invalid input! Must be one of: {', '.join(choices)}")


def enter_bool(prompt: str, default: bool = False) -> bool:
    suffix = "[Y/n]" if default else "[y/N]"
    while True:
        raw = normalize(enter_line(f"{prompt} {suffix}"))
        if not raw:
            return default
        if raw in {"y", "yes"}:
            return True
        if raw in {"n", "no"}:
            return False
        print("Invalid input! Enter y or n.")
