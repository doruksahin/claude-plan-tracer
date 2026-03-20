"""CLI entry point for claude-plan-tracer.

ARCHITECTURE NOTE:
This CLI wraps the TracePlansPipeline and exposes it as a command.
All plan loading/schema access goes through claude_plans (dependency).
"""

from pathlib import Path

import click
from rich.console import Console

from .pipeline import TracePlansPipeline


@click.command()
@click.option(
    "--plans-dir",
    type=click.Path(exists=True, file_okay=False, path_type=Path),
    default=Path.home() / ".claude" / "plans",
    help="Plans directory",
)
@click.option(
    "--sessions-dir",
    type=click.Path(exists=True, file_okay=False, path_type=Path),
    required=True,
    help="Sessions directory (from claude-sessions)",
)
@click.option(
    "-o",
    "--output",
    type=click.Path(path_type=Path),
    help="Output JSON file",
)
@click.option(
    "--trace-dir",
    type=click.Path(path_type=Path),
    help="Directory to write trace logs",
)
@click.option(
    "--use-llm/--no-llm",
    default=False,
    help="Use LLM for classification (slower, more accurate)",
)
def main(
    plans_dir: Path,
    sessions_dir: Path,
    output: Path | None,
    trace_dir: Path | None,
    use_llm: bool,
) -> None:
    """Run the plan tracing pipeline.

    This tool depends on claude-plans for schema and plan loading.
    """
    console = Console()

    pipeline = TracePlansPipeline(
        plans_dir=plans_dir,
        sessions_dir=sessions_dir,
        use_llm=use_llm,
    )

    start = pipeline.console.get_datetime()

    result = pipeline.run(
        output_json=output,
        trace_dir=trace_dir,
    )

    elapsed = (pipeline.console.get_datetime() - start).total_seconds()
    console.print(f"\n[bold]⏱️  Total time: {elapsed:.1f} seconds[/bold]\n")


if __name__ == "__main__":
    main()
