"""CLI entry point for trace-plan-sessions pipeline."""

import sys
from pathlib import Path

import click
from rich.console import Console

from .pipeline import TracePlansPipeline

console = Console()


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
    "--output",
    "-o",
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
):
    """Run the plan tracing pipeline."""
    try:
        pipeline = TracePlansPipeline(
            plans_dir=plans_dir,
            sessions_dir=sessions_dir,
            use_llm=use_llm,
        )

        pipeline.run(output_json=output, trace_dir=trace_dir)

        console.print("\n[bold green]✓ Pipeline complete![/bold green]")

    except Exception as e:
        console.print(f"\n[bold red]Error: {e}[/bold red]")
        sys.exit(1)


if __name__ == "__main__":
    main()
