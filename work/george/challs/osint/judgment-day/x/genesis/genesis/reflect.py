def reflect(plan: list[str], outcome: list[str]) -> str:
    """Cheap heuristic critique. Replace with an LLM call later."""
    missing = max(0, len(plan) - len(outcome))
    return "ok" if missing == 0 else f"{missing} step(s) not completed"
