"""task-cost-estimator: Find the most cost-effective AI model for any task.

Profiles a task across 4 dimensions (reasoning, coding, writing, research),
matches against 20+ AI models, and recommends the best one by cost or quality.
"""

__version__ = "1.2.0"
__author__ = "minirr890112-byte"

from .estimator import profile_task, estimate_tokens, calculate_match
from .models import MODELS, get_models_by_mode

__all__ = [
    "__version__",
    "profile_task",
    "estimate_tokens",
    "calculate_match",
    "MODELS",
    "get_models_by_mode",
]
