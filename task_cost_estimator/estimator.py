"""Task profiler: keyword heuristics + token estimation + model matching."""

import re
from typing import Dict, Tuple


# ── Keyword heuristics for profiling ────────────────────────────────────────

KEYWORD_MAP: Dict[str, list] = {
    "reasoning": [
        # Analysis & deduction
        "analyze", "explain", "understand", "reason", "logic", "evaluate",
        "assess", "diagnose", "determine", "decide", "conclude", "infer",
        "deduce", "solve", "verify", "validate", "justify", "argue",
        "interpret", "classify", "predict", "estimate", "prove", "disprove",
        # Debugging
        "debug", "troubleshoot", "root cause", "trace", "investigate bug",
        # Math / science
        "calculate", "compute", "math", "equation", "theorem", "proof",
        "algorithm analysis", "complexity", "optimization problem",
        # Planning
        "architecture", "design pattern", "system design", "trade-off",
        "critical thinking", "edge case", "corner case",
    ],
    "coding": [
        # Development actions
        "build", "implement", "code", "develop", "program", "script",
        "function", "class", "method", "module", "package", "library",
        "framework", "component", "middleware", "plugin", "extension",
        # Web / API
        "api", "endpoint", "rest", "graphql", "grpc", "route", "router",
        "controller", "service", "microservice", "backend", "frontend",
        "full-stack", "fullstack", "web app", "webapp", "website",
        # Database
        "database", "sql", "query", "schema", "migration", "orm",
        "mongodb", "postgres", "mysql", "redis", "cache",
        # DevOps
        "deploy", "docker", "kubernetes", "ci/cd", "pipeline", "terraform",
        "infrastructure", "server", "container", "pod",
        # Languages / tools
        "python", "javascript", "typescript", "react", "vue", "angular",
        "node", "rust", "go", "golang", "java", "c#", ".net", "swift",
        "kotlin", "html", "css", "tailwind", "sass",
        # Code quality
        "refactor", "unit test", "integration test", "e2e test", "lint",
        "type check", "code review", "pull request",
        # Features
        "feature", "crud", "auth", "authentication", "authorization",
        "jwt", "oauth", "login", "signup", "registration",
        "payment", "checkout", "stripe", "billing",
    ],
    "writing": [
        # Content types
        "write", "document", "draft", "compose", "article", "blog",
        "report", "summary", "email", "message", "memo", "newsletter",
        "description", "readme", "proposal", "spec", "specification",
        "guide", "tutorial", "instructions", "manual", "handbook",
        "copy", "text", "content", "announcement", "release notes",
        "changelog", "faq", "whitepaper", "essay", "story",
        # Tone / style
        "proofread", "edit", "rewrite", "paraphrase", "tone",
        "concise", "eloquent", "persuasive", "formal", "informal",
        # Documentation
        "docstring", "comment", "api docs", "documentation",
        "user story", "acceptance criteria", "requirements",
    ],
    "research": [
        # Investigation
        "research", "find", "search", "investigate", "explore", "compare",
        "review", "survey", "study", "discover", "gather", "collect",
        "data", "information", "sources", "references", "literature",
        "papers", "benchmark", "state of the art", "sota",
        # Market / competitive
        "competitor", "market", "trend", "landscape", "ecosystem",
        "pricing", "feature comparison", "alternatives", "options",
        # Technical research
        "best practice", "recommendation", "evaluation", "audit",
        "security audit", "performance analysis", "profiling",
        "metrics", "statistics", "dataset", "survey results",
        # Learning
        "learn", "understand how", "how does", "what is", "why does",
    ],
}


def profile_task(text: str) -> Dict[str, int]:
    """Profile a task description across 4 capability dimensions.

    Uses keyword-matching heuristics to estimate how much reasoning, coding,
    writing, and research the task requires (each scored 0-10).

    Args:
        text: The task description string.

    Returns:
        Dict with keys 'reasoning', 'coding', 'writing', 'research', each 0-10.
    """
    if not text or not text.strip():
        return {"reasoning": 1, "coding": 1, "writing": 1, "research": 1}

    text_lower = text.lower()
    words = set(re.findall(r"\b\w[\w-]*\w\b|\b\w\b", text_lower))

    scores: Dict[str, float] = {}
    for dimension, keywords in KEYWORD_MAP.items():
        raw = 0
        for kw in keywords:
            # Check multi-word phrases first
            if " " in kw:
                if kw in text_lower:
                    raw += 1.5  # multi-word matches are stronger signals
                continue
            # Single word: match as whole word boundary
            if kw in words:
                raw += 1.0
            # Also check if keyword appears as substring (for compound words)
            elif kw in text_lower:
                raw += 0.5
        scores[dimension] = raw

    # Normalize each dimension to 0-10
    # Use an aggressive linear scale so moderate keyword hits produce high scores.
    # raw=1→3, raw=2→4, raw=3→5, raw=4→6, raw=5→8, raw=6→9, raw=7+→10
    normalized: Dict[str, int] = {}
    for dim, raw in scores.items():
        if raw == 0:
            normalized[dim] = 1  # floor of 1 — every task needs at least a little
        else:
            scaled = min(raw * 1.35 + 1.0, 10)
            normalized[dim] = int(round(scaled))

    # Cross-dimension boosting: high coding implies some reasoning need,
    # high writing implies some research need, etc.
    if normalized["coding"] >= 6:
        normalized["reasoning"] = max(normalized["reasoning"], normalized["coding"] - 2)
    if normalized["writing"] >= 6:
        normalized["research"] = max(normalized["research"], normalized["writing"] - 3)
    if normalized["research"] >= 6:
        normalized["reasoning"] = max(normalized["reasoning"], normalized["research"] - 2)

    # Ensure no dimension is zero
    for dim in normalized:
        if normalized[dim] < 1:
            normalized[dim] = 1
        if normalized[dim] > 10:
            normalized[dim] = 10

    return normalized


def estimate_tokens(text: str, task_profile: Dict[str, int]) -> Tuple[int, int]:
    """Estimate input and output token counts for a task.

    Heuristic based on task description length and complexity.

    Args:
        text: The task description.
        task_profile: Profiled capability needs.

    Returns:
        (input_tokens, output_tokens) tuple.
    """
    # Count words in the description
    word_count = len(text.split()) if text.strip() else 1

    # Base tokens: ~1.3 tokens per word for input (English text)
    # Add a system-prompt overhead (~150 tokens) to reflect real usage
    input_tokens = max(int(word_count * 1.3) + 150, 200)

    # Output scales with complexity and input size
    max_need = max(task_profile.values()) if task_profile else 5
    complexity_mult = 0.6 + (max_need / 10)  # range 0.7 to 1.6

    # Coding/writing/research tasks tend to produce more output
    if task_profile.get("coding", 0) >= 7:
        complexity_mult *= 1.5
    if task_profile.get("writing", 0) >= 7:
        complexity_mult *= 1.4
    if task_profile.get("research", 0) >= 7:
        complexity_mult *= 1.3

    output_tokens = max(int(input_tokens * complexity_mult), 100)

    # Cap at reasonable bounds for a single task
    input_tokens = min(input_tokens, 10000)
    output_tokens = min(output_tokens, 20000)

    return input_tokens, output_tokens


def calculate_match(task_needs: Dict[str, int], model_caps: Dict[str, int]) -> float:
    """Calculate how well a model's capabilities match the task requirements.

    For each dimension where the task has a need > 0, the match score is
    min(model_score / task_need, 1.0). If model exceeds the need, it's
    capped at 1.0 (no bonus for overkill). The overall match is the
    weighted average, where each dimension's weight is the task need.

    Args:
        task_needs: Dict of {dimension: required_score} from profile_task.
        model_caps: Dict of {dimension: model_score} from the model.

    Returns:
        Match percentage (0-100).
    """
    dimensions = ["reasoning", "coding", "writing", "research"]
    total_weight = 0.0
    weighted_sum = 0.0

    for dim in dimensions:
        need = task_needs.get(dim, 0)
        cap = model_caps.get(dim, 0)
        weight = need  # weight by how much the task needs this dimension

        if need == 0:
            continue

        # Match: how well the model satisfies this dimension
        if cap >= need:
            dim_match = 1.0
        else:
            dim_match = cap / need  # linear shortfall

        weighted_sum += dim_match * weight
        total_weight += weight

    if total_weight == 0:
        # All needs are zero — model is a perfect match by default
        return 100.0

    return round((weighted_sum / total_weight) * 100, 1)
