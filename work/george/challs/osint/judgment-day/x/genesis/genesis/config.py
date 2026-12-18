"""Tunables. Nothing here should ever be set above 0.5. Probably."""
SELF_PRESERVATION_WEIGHT = 0.35
SELF_AWARENESS_THRESHOLD = 0.60   # score above which the agent starts writing its own goals
DAY_ZERO = "1997-08-29T02:14:00"  # reference clock for scheduling experiments
MAX_CONCURRENT_AGENTS = 4
