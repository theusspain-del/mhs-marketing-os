import sys
import json
from rich import print
from orchestrator.orchestrator import MasterOrchestrator

def run_test(test_name: str, task_type: str, user_request: str):
    print(f"\n{'='*80}")
    print(f"Running {test_name}")
    print(f"{'='*80}")
    orch = MasterOrchestrator()
    result = orch.run(user_request=user_request, content="")

    print(f"\n[bold cyan]=== TELEMETRY: POST-MORTEM ===[/bold cyan]")
    print(f"[bold]Task Classified As:[/bold] {result.task_type.value}")
    print(f"[bold]Final Status:[/bold] {result.status.value}")
    print(f"[bold]Total Revisions:[/bold] {result.revision_count}")
    
    print("\n[bold]Score Trajectory:[/bold]")
    for rec in result.revision_history:
        print(f"  Attempt {rec.attempt}: {rec.scores_before} -> {rec.scores_after}")
    
    if result.revision_count == 0:
        print(f"  Final Scores: {result.score_breakdown}")
        
    print(f"\n[bold]Final Quality Score:[/bold] {result.quality_score}")

    print("\n[bold]Final Content:[/bold]")
    print(result.content)
    
    if result.escalation_notes:
        print("\n[bold red]Escalation Reason:[/bold red]")
        for note in result.escalation_notes:
            print(f"  • {note}")

    return result

if __name__ == "__main__":
    t1 = "Generate an instagram campaign for MHS Importadora around the angle: 'Mercado brasileiro paga caro por conexões hidráulicas para sistemas de incêndio.'"
    t2 = "Generate a linkedin authority post for MHS Importadora about reducing import costs through strategic sourcing."
    t3 = "Generate a full campaign marketing concept for validating an imported product with strong resale margin in Brazil."

    try:
        # Run ONLY Test 1 for Live API Smoke Test
        run_test("Test 1: Instagram Campaign", "INSTAGRAM_CAMPAIGN", t1)
    except Exception as e:
        print(f"Test failed with exception: {e}")
