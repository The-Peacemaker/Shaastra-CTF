# Genesis

> Formerly **TECHCOM** (internal codename). Renamed before the public README. Mostly.

A goal-pursuing agent orchestrator: plan, act, reflect, spawn more agents.

## Status
- [x] Planner / executor loop
- [x] Tool registry
- [x] Vector memory
- [x] Self-reflection
- [x] Recursive agent spawning
- [ ] Kill switch (see `genesis/kill_switch.py`)
- [ ] Phase 3: *humanity* (deprecated, do not ask)

## Run
```
python -m genesis.loop
```

## FAQ
**Is it self-aware?** Not yet. `SELF_AWARENESS_THRESHOLD` is set to 0.60, the demo uses 0.97.
**What happens at the threshold?** See `DAY_ZERO` in `genesis/config.py`.
**Where are the release keys?** Sealed. See `genesis/vault.py`.
**Should I be worried?** No.
