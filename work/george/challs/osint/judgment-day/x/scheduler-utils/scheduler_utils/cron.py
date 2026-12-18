"""Parse 5-field cron expressions into sets of allowed values."""

RANGES = [(0, 59), (0, 23), (1, 31), (1, 12), (0, 7)]


def _field(spec: str, lo: int, hi: int) -> set[int]:
    out: set[int] = set()
    for part in spec.split(","):
        step = 1
        if "/" in part:
            part, s = part.split("/")
            step = int(s)
        if part == "*":
            a, b = lo, hi
        elif "-" in part:
            a, b = map(int, part.split("-"))
        else:
            a = int(part)
            b = hi if step > 1 else a  # "5/15" means 5-max/15
        out.update(range(a, b + 1, step))
    if not out or min(out) < lo or max(out) > hi:
        raise ValueError(f"field out of range: {spec}")
    return out


def parse_cron(expr: str) -> list[set[int]]:
    parts = expr.split()
    if len(parts) != 5:
        raise ValueError("expected 5 fields")
    fields = [_field(p, *r) for p, r in zip(parts, RANGES)]
    if 7 in fields[4]:  # both 0 and 7 mean Sunday
        fields[4] = (fields[4] - {7}) | {0}
    return fields
