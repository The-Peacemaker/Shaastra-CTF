# scheduler-utils

small cron + retry helpers, pulled out of the job runner of an internal project (TECHCOM)
so I could test them on their own. no dependencies, python 3.11+

```python
from datetime import datetime, timezone
from scheduler_utils import next_run, retry

next_run("*/5 9-17 * * 1-5", datetime.now(timezone.utc), tz="America/Los_Angeles")
retry(flaky_call, tries=5)
```

- `parse_cron`: 5 fields, lists/ranges/steps, `5/15` style too. 0 and 7 are both sunday
- `next_run`: next matching minute in a timezone. if both day-of-month and day-of-week
  are set, either one matching is enough (same as vixie cron, which surprised me)
- `retry`: exponential backoff with jitter

no @reboot, no seconds field, no L/W/#.

```
pip install -e . && pytest
```
