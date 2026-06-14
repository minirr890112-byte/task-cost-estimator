"""Model database with capability vectors and pricing.

Each model has:
  - capabilities: dict of {reasoning, coding, writing, research} scores (0-10)
  - pricing: dict of {input, output} in USD per million tokens
  - provider: string
  - local: bool (True for free / locally-runnable models)
"""

from dataclasses import dataclass, field
from typing import Dict, List, Tuple


@dataclass
class Model:
    name: str
    capabilities: Dict[str, int]  # {'reasoning': 8, 'coding': 7, ...}
    pricing: Dict[str, float]     # {'input': 2.00, 'output': 8.00} per MTok
    provider: str
    local: bool = False

    def cost_per_run(self, input_tokens: int, output_tokens: int) -> float:
        """Calculate estimated cost in USD for a run with given token counts."""
        input_cost = (input_tokens / 1_000_000) * self.pricing["input"]
        output_cost = (output_tokens / 1_000_000) * self.pricing["output"]
        return round(input_cost + output_cost, 6)

    def meets_capability(self, dimension: str, required: int) -> bool:
        """Check if model meets or exceeds a capability requirement."""
        return self.capabilities.get(dimension, 0) >= required


# ── 20 models with real (approximate) capability scores and pricing ──────────

MODELS_DB: List[Model] = [
    # ── OpenAI ───────────────────────────────────────────────────────────
    Model(
        name="GPT-4.1",
        capabilities={"reasoning": 9, "coding": 8, "writing": 9, "research": 9},
        pricing={"input": 2.00, "output": 8.00},
        provider="OpenAI",
    ),
    Model(
        name="GPT-4o",
        capabilities={"reasoning": 8, "coding": 7, "writing": 8, "research": 7},
        pricing={"input": 2.50, "output": 10.00},
        provider="OpenAI",
    ),
    Model(
        name="GPT-4o Mini",
        capabilities={"reasoning": 6, "coding": 6, "writing": 7, "research": 5},
        pricing={"input": 0.15, "output": 0.60},
        provider="OpenAI",
    ),
    Model(
        name="o4-mini",
        capabilities={"reasoning": 9, "coding": 9, "writing": 5, "research": 6},
        pricing={"input": 1.10, "output": 4.40},
        provider="OpenAI",
    ),
    Model(
        name="o3",
        capabilities={"reasoning": 10, "coding": 8, "writing": 5, "research": 9},
        pricing={"input": 10.00, "output": 40.00},
        provider="OpenAI",
    ),

    # ── Anthropic ────────────────────────────────────────────────────────
    Model(
        name="Claude Sonnet 4",
        capabilities={"reasoning": 9, "coding": 9, "writing": 8, "research": 8},
        pricing={"input": 3.00, "output": 15.00},
        provider="Anthropic",
    ),
    Model(
        name="Claude Haiku 3.5",
        capabilities={"reasoning": 6, "coding": 7, "writing": 6, "research": 5},
        pricing={"input": 0.25, "output": 1.25},
        provider="Anthropic",
    ),
    Model(
        name="Claude Opus 4",
        capabilities={"reasoning": 10, "coding": 9, "writing": 9, "research": 10},
        pricing={"input": 15.00, "output": 75.00},
        provider="Anthropic",
    ),

    # ── Google ───────────────────────────────────────────────────────────
    Model(
        name="Gemini 2.5 Pro",
        capabilities={"reasoning": 9, "coding": 8, "writing": 7, "research": 9},
        pricing={"input": 1.25, "output": 5.00},
        provider="Google",
    ),
    Model(
        name="Gemini 2.5 Flash",
        capabilities={"reasoning": 7, "coding": 7, "writing": 6, "research": 7},
        pricing={"input": 0.15, "output": 0.60},
        provider="Google",
    ),

    # ── DeepSeek ─────────────────────────────────────────────────────────
    Model(
        name="DeepSeek V4 Pro",
        capabilities={"reasoning": 9, "coding": 9, "writing": 7, "research": 8},
        pricing={"input": 0.55, "output": 2.19},
        provider="DeepSeek",
    ),
    Model(
        name="DeepSeek V4 Flash",
        capabilities={"reasoning": 7, "coding": 8, "writing": 6, "research": 6},
        pricing={"input": 0.27, "output": 1.10},
        provider="DeepSeek",
    ),
    Model(
        name="DeepSeek R1",
        capabilities={"reasoning": 10, "coding": 7, "writing": 5, "research": 9},
        pricing={"input": 0.55, "output": 2.19},
        provider="DeepSeek",
    ),

    # ── Meta (Llama) ─────────────────────────────────────────────────────
    Model(
        name="Llama 4 Maverick",
        capabilities={"reasoning": 8, "coding": 8, "writing": 7, "research": 7},
        pricing={"input": 0.60, "output": 2.40},
        provider="Meta",
    ),
    Model(
        name="Llama 4 Scout",
        capabilities={"reasoning": 7, "coding": 7, "writing": 6, "research": 6},
        pricing={"input": 0.20, "output": 0.80},
        provider="Meta",
    ),

    # ── Mistral ──────────────────────────────────────────────────────────
    Model(
        name="Mistral Large 2",
        capabilities={"reasoning": 8, "coding": 8, "writing": 8, "research": 7},
        pricing={"input": 2.00, "output": 6.00},
        provider="Mistral",
    ),

    # ── xAI ──────────────────────────────────────────────────────────────
    Model(
        name="Grok 3",
        capabilities={"reasoning": 8, "coding": 7, "writing": 8, "research": 8},
        pricing={"input": 2.00, "output": 8.00},
        provider="xAI",
    ),

    # ── Cohere ───────────────────────────────────────────────────────────
    Model(
        name="Command R+",
        capabilities={"reasoning": 7, "coding": 6, "writing": 7, "research": 8},
        pricing={"input": 1.50, "output": 6.00},
        provider="Cohere",
    ),

    # ── Microsoft ────────────────────────────────────────────────────────
    Model(
        name="Phi-4",
        capabilities={"reasoning": 7, "coding": 6, "writing": 5, "research": 5},
        pricing={"input": 0.10, "output": 0.40},
        provider="Microsoft",
    ),

    # ── Local / Free ─────────────────────────────────────────────────────
    Model(
        name="Llama 3.3 70B (local)",
        capabilities={"reasoning": 7, "coding": 7, "writing": 6, "research": 6},
        pricing={"input": 0.0, "output": 0.0},
        provider="Meta (local)",
        local=True,
    ),
    Model(
        name="Qwen 2.5 Coder 32B (local)",
        capabilities={"reasoning": 6, "coding": 8, "writing": 4, "research": 4},
        pricing={"input": 0.0, "output": 0.0},
        provider="Alibaba (local)",
        local=True,
    ),
]


# Convenience lookup
MODELS_BY_NAME: Dict[str, Model] = {m.name: m for m in MODELS_DB}
MODELS = MODELS_DB  # alias for public API


def get_models_by_mode(
    mode: str,
    task_needs: Dict[str, int],
    input_tokens: int,
    output_tokens: int,
    match_threshold: float = 0.70,
) -> List[Tuple[Model, float, float]]:
    """Return models ranked by the given mode, with match % and cost.

    Args:
        mode: 'value', 'quality', 'balanced', or 'local'
        task_needs: dict of {reasoning, coding, writing, research} requirements
        input_tokens: estimated input token count
        output_tokens: estimated output token count
        match_threshold: minimum match % for value mode filtering

    Returns:
        List of (Model, match_percent, cost) tuples, sorted per mode
    """
    from .estimator import calculate_match

    scored: List[Tuple[Model, float, float]] = []
    for model in MODELS_DB:
        match_pct = calculate_match(task_needs, model.capabilities)
        cost = model.cost_per_run(input_tokens, output_tokens)
        scored.append((model, match_pct, cost))

    if mode == "value":
        # Cheapest capable cloud models (exclude local — they have their own mode)
        candidates = [
            (m, p, c) for m, p, c in scored
            if not m.local and p >= match_threshold * 100
        ]
        candidates.sort(key=lambda x: x[2])  # sort by cost ascending
        return candidates[:3]

    elif mode == "quality":
        # Highest match %, cloud models only
        candidates = [(m, p, c) for m, p, c in scored if not m.local]
        candidates.sort(key=lambda x: x[1], reverse=True)
        return candidates[:3]

    elif mode == "balanced":
        # Best match-per-dollar: match / (cost + epsilon), cloud only
        EPS = 0.0001
        candidates = [(m, p, c) for m, p, c in scored if not m.local]
        candidates.sort(key=lambda x: x[1] / (x[2] + EPS), reverse=True)
        return candidates[:3]

    elif mode == "local":
        # Only free/local models, sorted by match
        candidates = [(m, p, c) for m, p, c in scored if m.local]
        candidates.sort(key=lambda x: x[1], reverse=True)
        return candidates[:3]

    else:
        raise ValueError(f"Unknown mode: {mode}. Use value|quality|balanced|local")
