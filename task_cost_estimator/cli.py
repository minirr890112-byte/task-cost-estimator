"""CLI for task-cost-estimator using Click."""

import json
import os
import sys
from pathlib import Path
from typing import Dict, Optional, Tuple

import click

from .estimator import profile_task, estimate_tokens
from .models import get_models_by_mode, MODELS_DB


SAVINGS_FILE = Path.home() / ".task-cost-savings.json"

MODE_LABELS = {
    "value": "Value Mode (cheapest that can handle it)",
    "quality": "Quality Mode (highest accuracy)",
    "balanced": "Balanced Mode (best value for money)",
    "local": "Local Mode (free / offline)",
}

DIM_ICONS = {
    "reasoning": "🧠",
    "coding": "💻",
    "writing": "✍️",
    "research": "🔍",
}


def format_cost(cost: float) -> str:
    """Format a cost value for display."""
    if cost == 0.0:
        return "FREE"
    if cost < 0.01:
        return f"${cost:.5f}/run"
    if cost < 0.10:
        return f"${cost:.4f}/run"
    return f"${cost:.4f}/run"


def load_savings() -> Dict:
    """Load lifetime savings from ~/.task-cost-savings.json."""
    if SAVINGS_FILE.exists():
        try:
            return json.loads(SAVINGS_FILE.read_text())
        except (json.JSONDecodeError, OSError):
            return _default_savings()
    return _default_savings()


def _default_savings() -> Dict:
    return {"tasks_estimated": 0, "total_savings": 0.0, "history": []}


def save_savings(data: Dict) -> None:
    """Persist savings data to ~/.task-cost-savings.json."""
    SAVINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
    SAVINGS_FILE.write_text(json.dumps(data, indent=2))


def update_savings(task: str, recommended: str, recommended_cost: float,
                   most_expensive_cost: float) -> float:
    """Update savings file and return the savings from this estimate."""
    savings = load_savings()
    task_savings = max(most_expensive_cost - recommended_cost, 0.0)
    savings["tasks_estimated"] += 1
    savings["total_savings"] += task_savings
    savings["history"].append({
        "task": task[:120],
        "recommended": recommended,
        "saved": round(task_savings, 6),
    })
    # Keep last 100 entries
    if len(savings["history"]) > 100:
        savings["history"] = savings["history"][-100:]
    save_savings(savings)
    return task_savings


def print_header(task: str, profile: Dict[str, int],
                 input_tokens: int, output_tokens: int) -> None:
    """Print the task summary header."""
    short_task = task[:80] + ("..." if len(task) > 80 else "")
    click.echo()
    click.secho(f"  Task: {short_task}", bold=True)
    needs_str = "  ".join(
        f"{DIM_ICONS.get(d, '')} {d}={profile[d]}/10"
        for d in ["reasoning", "coding", "writing", "research"]
    )
    click.echo(f"  Needs: {needs_str}")
    click.echo(f"  Est. tokens: ~{input_tokens:,} in / ~{output_tokens:,} out")
    click.echo()


def print_results(mode: str, results: list, recommended_idx: int = 0) -> None:
    """Print ranked model results for a mode."""
    label = MODE_LABELS.get(mode, mode)
    click.secho(f"  {label}:", bold=True, fg="yellow")

    for i, (model, match_pct, cost) in enumerate(results):
        star = "⭐" if i == recommended_idx and mode == "value" else "  "
        pick_tag = "  [PICK THIS]" if i == recommended_idx and mode == "value" else ""
        cost_str = format_cost(cost)
        match_color = "green" if match_pct >= 90 else "yellow" if match_pct >= 70 else "red"

        line = (
            f"  {star} {model.name:<28s} "
            f"{cost_str:<14s} "
        )
        click.echo(line, nl=False)
        click.secho(f"{match_pct:5.0f}% match", fg=match_color, nl=False)
        if pick_tag:
            click.secho(pick_tag, fg="green", nl=False)
        click.echo()

    click.echo()


def print_savings_banner(lifetime_savings: float, tasks: int) -> None:
    """Print lifetime savings banner."""
    if tasks == 0:
        return
    click.echo()
    click.secho("  ───────────────────────────────────────────", fg="bright_black")
    click.secho(
        f"  💰 Lifetime savings: ${lifetime_savings:.2f}  across {tasks} task(s)",
        bold=True, fg="green",
    )
    if tasks > 0:
        avg = lifetime_savings / tasks
        yearly_projection = avg * 500  # rough: 500 AI tasks/year
        click.echo(
            f"     Projected yearly savings: ~${yearly_projection:.2f} "
            f"(at ~500 AI tasks/year)"
        )
    click.echo()


# ── Click command ────────────────────────────────────────────────────────────

@click.command()
@click.argument("task", required=True, type=str)
@click.option(
    "--mode", "-m",
    type=click.Choice(["value", "quality", "balanced", "local"]),
    default="value",
    help="Selection strategy: value (cheapest capable), quality (highest match), "
         "balanced (best value), local (free models only).",
)
@click.option(
    "--json", "output_json",
    is_flag=True,
    default=False,
    help="Output results as JSON instead of formatted text.",
)
@click.option(
    "--no-save",
    is_flag=True,
    default=False,
    help="Skip updating lifetime savings.",
)
@click.version_option(version="1.2.0", prog_name="task-cost")
def main(task: str, mode: str, output_json: bool, no_save: bool) -> None:
    """Find the most cost-effective AI model for your task.

    TASK is a description of what you want to do (e.g., "build a REST API
    with JWT auth in Python"). The tool profiles the task, matches it against
    20+ AI models, and recommends the best one.

    \b
    Examples:
      task-cost "add Stripe checkout to a React app"
      task-cost "write a blog post about Rust async" --mode value
      task-cost "debug a race condition in my Go service" --mode quality
      task-cost "summarize this research paper" --mode local
    """
    # Step 1: Profile the task
    profile = profile_task(task)

    # Step 2: Estimate tokens
    input_tokens, output_tokens = estimate_tokens(task, profile)

    # Step 3: Get top models for the chosen mode
    results = get_models_by_mode(mode, profile, input_tokens, output_tokens)

    if not results:
        click.secho("  No matching models found for this mode.", fg="red")
        sys.exit(1)

    # Step 4: For value mode, figure out savings
    recommended_model, recommended_match, recommended_cost = results[0]

    # Compute most-expensive-capable cost (for savings tracking)
    most_expensive_cost = recommended_cost
    for model in MODELS_DB:
        mc = model.cost_per_run(input_tokens, output_tokens)
        if mc > most_expensive_cost:
            most_expensive_cost = mc

    # Step 5: Output
    if output_json:
        output = {
            "task": task,
            "profile": profile,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "mode": mode,
            "results": [
                {
                    "model": m.name,
                    "provider": m.provider,
                    "match_pct": round(pct, 1),
                    "cost": round(cst, 6),
                    "capabilities": m.capabilities,
                    "local": m.local,
                }
                for m, pct, cst in results
            ],
            "recommended": results[0][0].name,
        }
        click.echo(json.dumps(output, indent=2))
    else:
        print_header(task, profile, input_tokens, output_tokens)
        print_results(mode, results)

        # Also show comparison to other modes if not in JSON mode
        if mode != "value":
            value_results = get_models_by_mode("value", profile, input_tokens, output_tokens)
            if value_results:
                click.secho(f"  {MODE_LABELS['value']}:", fg="yellow")
                for m, pct, cst in value_results[:2]:
                    click.echo(
                        f"     {m.name:<28s} {format_cost(cst):<14s} "
                        f"{pct:5.0f}% match"
                    )
                click.echo()

    # Step 6: Update lifetime savings
    if not no_save:
        task_savings = update_savings(task, recommended_model.name,
                                       recommended_cost, most_expensive_cost)
    else:
        task_savings = most_expensive_cost - recommended_cost

    savings_data = load_savings()
    if not output_json:
        print_savings_banner(savings_data["total_savings"], savings_data["tasks_estimated"])


# ── Entry point ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    main()
