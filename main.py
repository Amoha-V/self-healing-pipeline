"""
main.py
-------
Entry point for the Self-Healing Data Pipeline Agent.
"""

import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint
from pathlib import Path

from orchestrator import run_pipeline

app = typer.Typer(help="Self-Healing Data Pipeline Agent")
console = Console()


@app.command()
def run(
    data_path: str = typer.Argument(
        "data/broken/sales_v2_type.csv",
        help="Path to the (possibly broken) data file to process",
    ),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Print full state at end"),
):
    """
    Run the self-healing pipeline on a data file.
    """
    console.rule("[bold blue]Self-Healing Data Pipeline Agent")
    rprint(f"\n[cyan]Input file:[/cyan] {data_path}\n")

    if not Path(data_path).exists():
        rprint(f"[red]Error:[/red] File not found: {data_path}")
        raise typer.Exit(1)

    final_state = run_pipeline(data_path)

    _print_summary(final_state, verbose)


def _print_summary(state: dict, verbose: bool):
    console.rule("[bold green]Run Complete")

    # Monitoring
    mon = state.get("monitoring_result", {})
    status_color = "green" if mon.get("status") == "ok" else "red"
    rprint(f"\n[bold]Pipeline Status:[/bold] [{status_color}]{mon.get('status', 'unknown').upper()}[/{status_color}]")

    if mon.get("status") == "ok":
        rprint("[green]✅ No issues detected. Pipeline is healthy.[/green]")
        return

    # Root Cause
    rc = state.get("root_cause", {})
    if rc:
        rprint(f"\n[bold]Root Cause:[/bold] {rc.get('category')} (confidence: {rc.get('confidence', 0):.0%})")
        rprint(f"[dim]{rc.get('summary')}[/dim]")

    # Schema Report
    sr = state.get("schema_report", {})
    issues = sr.get("issues", [])
    if issues:
        table = Table(title="Schema Issues", show_header=True)
        table.add_column("Type", style="yellow")
        table.add_column("Column")
        table.add_column("Detail")
        for issue in issues:
            table.add_row(issue["issue_type"], issue["column"], issue["detail"])
        console.print(table)

    # Repair
    repair = state.get("repair_result", {})
    if repair:
        rprint(f"\n[bold]Fix Script:[/bold] {repair.get('fix_script')}")

    # Validation
    val = state.get("validation_result", {})
    if val:
        passed = val.get("passed", False)
        icon = "✅" if passed else "❌"
        color = "green" if passed else "red"
        rprint(f"\n[bold]Validation:[/bold] [{color}]{icon} {val.get('reason')}[/{color}]")

    # GitHub
    if state.get("aborted"):
        rprint(f"\n[yellow]⚠️  PR not created:[/yellow] {state.get('abort_reason')}")
    else:
        gh = state.get("github_result", {})
        if gh:
            if gh.get("status") == "dry_run":
                rprint("\n[dim]DRY_RUN=true — PR not actually created[/dim]")
            elif gh.get("pr_url"):
                rprint(f"\n[bold green]🔗 Pull Request:[/bold green] {gh['pr_url']}")

    if verbose:
        console.rule("Full State")
        import json
        rprint(json.dumps(state, indent=2, default=str))


if __name__ == "__main__":
    app()
