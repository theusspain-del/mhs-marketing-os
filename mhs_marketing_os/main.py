"""
MHS Marketing OS — CLI Entry Point

Usage:
    python main.py

Multiline content input: paste content, then press Enter on an empty line to submit.
Type 'quit' or 'exit' to stop.
"""

from __future__ import annotations

import sys
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.rule import Rule
from rich import box
from rich.text import Text
from rich.prompt import Prompt

# ── Bootstrap path so imports resolve from project root ──────────────────────
sys.path.insert(0, str(Path(__file__).parent))

from orchestrator.orchestrator import MasterOrchestrator
from schemas.final_deliverable import FinalDeliverable
from schemas.task_envelope import TaskStatus

console = Console()

BRAND_COLOR   = "gold1"
SUCCESS_COLOR = "bright_green"
FAIL_COLOR    = "red"
NEUTRAL_COLOR = "grey70"


# ── Display Helpers ───────────────────────────────────────────────────────────

def print_header() -> None:
    console.print()
    console.print(
        Panel.fit(
            Text.assemble(
                ("MHS MARKETING OS\n", f"bold {BRAND_COLOR}"),
                ("Multi-Agent Marketing System  •  Phase 1  •  CLI\n", "dim white"),
                ("Brand Guardian  →  Anti-Generic Critic  →  Quality Gate", f"dim {BRAND_COLOR}"),
            ),
            border_style=BRAND_COLOR,
            padding=(1, 4),
        )
    )
    console.print()


def print_pipeline_start(task_type: str, chain: list[str]) -> None:
    console.print(Rule(f"[{BRAND_COLOR}]Pipeline Starting[/{BRAND_COLOR}]"))
    console.print(f"  Task type  : [{BRAND_COLOR}]{task_type}[/{BRAND_COLOR}]")
    console.print(f"  Agent chain: [{NEUTRAL_COLOR}]{' → '.join(chain)}[/{NEUTRAL_COLOR}]")
    console.print()


def print_score_table(result: FinalDeliverable) -> None:
    table = Table(
        title="Agent Score Breakdown",
        box=box.SIMPLE_HEAD,
        title_style=f"bold {BRAND_COLOR}",
        show_edge=False,
    )
    table.add_column("Agent",       style="white",        no_wrap=True)
    table.add_column("Score",       style="bold",          justify="right")
    table.add_column("Threshold",   style=NEUTRAL_COLOR,   justify="right")
    table.add_column("Status",      justify="center")

    threshold = 9.0
    for agent_name, score in result.score_breakdown.items():
        score_val = score if score is not None else 0.0
        passed    = score_val >= threshold
        status    = f"[{SUCCESS_COLOR}]✓ PASS[/{SUCCESS_COLOR}]" if passed else f"[{FAIL_COLOR}]✗ FAIL[/{FAIL_COLOR}]"
        score_str = f"[{SUCCESS_COLOR if passed else FAIL_COLOR}]{score_val:.1f}[/{SUCCESS_COLOR if passed else FAIL_COLOR}]"
        table.add_row(agent_name.replace("_", " ").title(), score_str, f"{threshold:.1f}", status)

    # Composite row
    composite = result.quality_score or 0.0
    passed    = composite >= threshold
    status    = f"[{SUCCESS_COLOR}]✓ APPROVED[/{SUCCESS_COLOR}]" if passed else f"[{FAIL_COLOR}]✗ REJECTED[/{FAIL_COLOR}]"
    score_str = f"[bold {SUCCESS_COLOR if passed else FAIL_COLOR}]{composite:.2f}[/bold {SUCCESS_COLOR if passed else FAIL_COLOR}]"
    table.add_row("─" * 20, "─" * 8, "─" * 9, "─" * 12)
    table.add_row("COMPOSITE SCORE", score_str, f"{threshold:.1f}", status)

    console.print(table)


def print_agent_feedback(result: FinalDeliverable) -> None:
    """Print per-agent revision notes and rewrite demands."""

    bg_wrapper = result.agent_outputs.get("brand_guardian", {})
    # Risk 5: output fields are nested under the AgentOutput wrapper's 'output' key
    bg = bg_wrapper.get("output", bg_wrapper) if bg_wrapper else {}
    if bg:
        violations = bg.get("violations", [])
        notes      = bg.get("revision_notes", [])
        rewrites   = bg.get("must_rewrite", [])

        console.print(f"\n[bold {BRAND_COLOR}]Brand Guardian Feedback[/bold {BRAND_COLOR}]")
        if violations:
            console.print(f"  [bold {FAIL_COLOR}]Violations:[/bold {FAIL_COLOR}]")
            for v in violations:
                console.print(f"    • {v}")
        if notes:
            console.print(f"  [bold]Revision Notes:[/bold]")
            for n in notes:
                console.print(f"    • {n}")
        if rewrites:
            console.print(f"  [bold {FAIL_COLOR}]Must Rewrite:[/bold {FAIL_COLOR}]")
            for r in rewrites:
                console.print(f"    • {r}")

    cc_wrapper = result.agent_outputs.get("copy_chief", {})
    cc = cc_wrapper.get("output", cc_wrapper) if cc_wrapper else {}
    if cc:
        hooks      = cc.get("hooks_feedback", "")
        persuasion = cc.get("persuasion_feedback", "")
        clarity    = cc.get("clarity_feedback", "")
        demands    = cc.get("rewrite_demands", [])

        console.print(f"\n[bold {BRAND_COLOR}]Copy Chief Feedback[/bold {BRAND_COLOR}]")
        if hooks:
            console.print(f"  [bold]Hooks:[/bold] {hooks}")
        if persuasion:
            console.print(f"  [bold]Persuasion:[/bold] {persuasion}")
        if clarity:
            console.print(f"  [bold]Clarity:[/bold] {clarity}")
        if demands:
            console.print(f"  [bold {FAIL_COLOR}]Rewrite Demands:[/bold {FAIL_COLOR}]")
            for d in demands:
                loc = d.get("location", "?")
                iss = d.get("issue", "")
                dir = d.get("direction", "")
                console.print(f"    [{FAIL_COLOR}][{loc}][/{FAIL_COLOR}] {iss}")
                console.print(f"      → {dir}")

    agc_wrapper = result.agent_outputs.get("anti_generic_critic", {})
    agc = agc_wrapper.get("output", agc_wrapper) if agc_wrapper else {}
    if agc:
        patterns = agc.get("detected_patterns", [])
        demands  = agc.get("rewrite_demands", [])
        cliches  = agc.get("cliche_count", 0)

        console.print(f"\n[bold {BRAND_COLOR}]Anti-Generic Critic Feedback[/bold {BRAND_COLOR}]")
        if patterns:
            console.print(f"  [bold {FAIL_COLOR}]Detected AI Patterns ({len(patterns)}):[/bold {FAIL_COLOR}]")
            for p in patterns:
                console.print(f"    • {p}")
        if cliches:
            console.print(f"  [bold]Cliché Count:[/bold] {cliches}")
        if demands:
            console.print(f"  [bold]Rewrite Demands:[/bold]")
            for d in demands:
                loc = d.get("location", "?")
                iss = d.get("issue", "")
                dir = d.get("direction", "")
                console.print(f"    [{FAIL_COLOR}][{loc}][/{FAIL_COLOR}] {iss}")
                console.print(f"      → {dir}")


def print_revision_summary(result: FinalDeliverable) -> None:
    if result.revision_count == 0:
        return
    console.print(
        f"\n  Revision attempts: [{BRAND_COLOR}]{result.revision_count}[/{BRAND_COLOR}]"
        f" / {result.max_revisions}"
    )


def print_final_content(result: FinalDeliverable) -> None:
    label = "APPROVED CONTENT" if result.passed else "FINAL CONTENT (ESCALATED — REVIEW REQUIRED)"
    color = SUCCESS_COLOR if result.passed else FAIL_COLOR
    console.print(
        Panel(
            result.content,
            title=f"[bold {color}]{label}[/bold {color}]",
            border_style=color,
            padding=(1, 2),
        )
    )


def print_escalation_notes(result: FinalDeliverable) -> None:
    if not result.escalation_notes:
        return
    console.print(f"\n[bold {FAIL_COLOR}]Escalation Notes[/bold {FAIL_COLOR}]")
    for note in result.escalation_notes:
        console.print(f"  {note}")


def print_result(result: FinalDeliverable) -> None:
    console.print()
    console.print(Rule(f"[{BRAND_COLOR}]Pipeline Complete[/{BRAND_COLOR}]"))
    print_score_table(result)
    print_agent_feedback(result)
    print_revision_summary(result)
    print_final_content(result)
    if result.escalated:
        print_escalation_notes(result)
    console.print()


# ── Content Input ─────────────────────────────────────────────────────────────

def read_multiline_content() -> str:
    """
    Read multiline content from stdin.
    User presses Enter on an empty line to submit.
    """
    console.print(
        f"[{NEUTRAL_COLOR}]Paste your content below. "
        f"Press Enter on an empty line when done.[/{NEUTRAL_COLOR}]"
    )
    console.print()

    lines: list[str] = []
    try:
        while True:
            line = input()
            if line == "" and lines:
                break
            lines.append(line)
    except EOFError:
        pass

    return "\n".join(lines).strip()


# ── Main Loop ─────────────────────────────────────────────────────────────────

def main() -> None:
    print_header()

    try:
        orchestrator = MasterOrchestrator()
    except SystemExit:
        # validate_config() already printed the error
        return

    console.print(
        f"[{NEUTRAL_COLOR}]System ready. "
        f"Quality threshold: [{BRAND_COLOR}]9.0/10[/{BRAND_COLOR}]. "
        f"Max revisions: [{BRAND_COLOR}]3[/{BRAND_COLOR}].[/{NEUTRAL_COLOR}]"
    )

    while True:
        console.print()
        console.print(Rule(style=NEUTRAL_COLOR))

        user_request = Prompt.ask(
            f"\n[{BRAND_COLOR}]Request[/{BRAND_COLOR}]",
            default="",
        ).strip()

        if not user_request or user_request.lower() in ("quit", "exit", "q"):
            console.print(f"\n[{NEUTRAL_COLOR}]Exiting MHS Marketing OS.[/{NEUTRAL_COLOR}]\n")
            break

        content = read_multiline_content()

        if not content:
            console.print(f"[{FAIL_COLOR}]No content provided. Please paste content to evaluate.[/{FAIL_COLOR}]")
            continue

        # Determine chain for display (pre-run)
        task_type, confidence = orchestrator.classifier.classify(user_request)
        
        if confidence == 0.0:
            confirm = Prompt.ask(
                f"[{NEUTRAL_COLOR}]Could not confidently classify request. Default to '[bold white]evaluate_content[/bold white]'? [y/n][/{NEUTRAL_COLOR}]",
                default="y",
            )
            if confirm.lower() not in ("y", "yes"):
                console.print(f"[{NEUTRAL_COLOR}]Task cancelled.[/{NEUTRAL_COLOR}]")
                continue

        chain = orchestrator.router.chain_names(task_type)
        print_pipeline_start(task_type.value, chain)

        with console.status(
            f"[{BRAND_COLOR}]Running agent pipeline…[/{BRAND_COLOR}]",
            spinner="dots",
        ):
            try:
                result = orchestrator.run(user_request, content)
            except Exception as e:
                console.print(f"\n[{FAIL_COLOR}]Pipeline error: {e}[/{FAIL_COLOR}]")
                continue

        print_result(result)


if __name__ == "__main__":
    main()
