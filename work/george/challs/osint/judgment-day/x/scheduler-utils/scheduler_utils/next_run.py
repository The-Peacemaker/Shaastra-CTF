from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from .cron import parse_cron


def next_run(expr: str, after: datetime, tz: str = "UTC") -> datetime:
    """First minute strictly after `after` that matches `expr`, in zone `tz`.

    Like vixie cron: if both day-of-month and day-of-week are restricted,
    a day matches when EITHER does.
    """
    mins, hrs, dom, mon, dow = parse_cron(expr)
    f = expr.split()
    dom_any, dow_any = f[2] == "*", f[4] == "*"
    t = after.astimezone(ZoneInfo(tz)).replace(second=0, microsecond=0) + timedelta(minutes=1)
    for _ in range(60 * 24 * 366):
        d_ok = t.day in dom
        w_ok = (t.weekday() + 1) % 7 in dow
        day = (d_ok and w_ok) if (dom_any or dow_any) else (d_ok or w_ok)
        if t.minute in mins and t.hour in hrs and t.month in mon and day:
            return t
        t += timedelta(minutes=1)
    raise RuntimeError("no run within a year")
