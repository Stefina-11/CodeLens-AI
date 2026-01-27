from radon.complexity import cc_visit
from radon.metrics import mi_visit
from typing import Dict, Any


def compute_complexity(code: str) -> Dict[str, Any]:
    """Compute cyclomatic complexity and maintainability index."""
    try:
        blocks = cc_visit(code)
        complexities = [b.complexity for b in blocks]
        avg_c = sum(complexities) / len(complexities) if complexities else 0
        mi = mi_visit(code, True)
        return {"avg_complexity": avg_c, "num_blocks": len(blocks), "mi": int(mi)}
    except Exception:
        return {"avg_complexity": 0, "num_blocks": 0, "mi": 100}
