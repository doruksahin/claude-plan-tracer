"""Main pipeline orchestration - ties all phases together.

ARCHITECTURE NOTE:
This module uses claude_plans for plan loading and schema.
We do NOT duplicate plan types - we import them from the dependency.
"""

from __future__ import annotations

import json
import subprocess
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import Any

from rich.console import Console
from rich.progress import Progress, track

# ← CORE DEPENDENCY: Import from claude-plans
from claude_plans.loader import load_plans as load_plans_from_cli
from claude_plans.models import PlanStatus

from .classifiers import ClassifierPipeline
from .models import (
    Classification,
    ClassificationRole,
    PlanOutput,
    SessionEvidence,
    SessionHit,
    TraceLog,
)
from .signals import BulkSignalDetector


class TracePlansPipeline:
    """Complete end-to-end pipeline for plan tracing."""

    def __init__(
        self,
        plans_dir: Path,
        sessions_dir: Path,
        use_llm: bool = False,
        workers: int = 4,
    ):
        self.plans_dir = Path(plans_dir)
        self.sessions_dir = Path(sessions_dir)
        self.classifier_pipeline = ClassifierPipeline(use_llm=use_llm)
        self.console = Console()
        self.workers = workers
        self.bulk_detector = None  # Initialized after loading plans
        self._schema_cache: dict[str, Any] | None = None
        self._status_enum_cache: list[str] | None = None

    # ========================================================================
    # Phase 1: Index Plans
    # ========================================================================

    def index_plans(self) -> list[PlanDict]:
        """Load plans using claude-plans CLI."""
        self.console.log(f"📂 Reading plans from: [cyan]{self.plans_dir}[/cyan]")

        result = subprocess.run(
            ["claude-plans", "dump", "--json", "--dir", str(self.plans_dir)],
            capture_output=True,
            text=True,
            check=True,
        )

        dump_data = json.loads(result.stdout)
        plans_data = dump_data.get("plans", [])
        self.console.log(f"   Found {len(plans_data)} plans in dump", style="dim")

        # Plans are already in the right format (PlanDict schema)
        # Just convert to dataclass instances

        plans = []
        for p in plans_data:
            plan = PlanDict(
                filename=p["filename"],
                title=p["title"],
                status=Status(p["status"]),
                created_at=p["created_at"],
                modified_at=p["modified_at"],
                path=p["path"],
                word_count=p["word_count"],
                preview=p["preview"],
                steps_total=p.get("steps_total", 0),
                steps_done=p.get("steps_done", 0),
                project_path=p.get("project_path"),
                execution_sessions=p.get("execution_sessions", []),
                status_override=p.get("status_override"),
                project_source=p.get("project_source"),
            )
            plans.append(plan)

        self.console.log(f"✓ Indexed {len(plans)} plans", style="green")
        return plans

    # ========================================================================
    # Phase 2: Scan Sessions
    # ========================================================================

    def scan_sessions(self, plans: list[PlanDict]) -> list[SessionHit]:
        """Scan session transcripts for plan references (OPTIMIZED)."""
        self.console.log(f"🔍 Scanning sessions in: [cyan]{self.sessions_dir}[/cyan]")

        # Initialize bulk detector with all plans (pre-compiles patterns)
        self.console.log("   Pre-compiling patterns for all plans...", style="dim")
        self.bulk_detector = BulkSignalDetector(plans)

        # Find all .jsonl files in sessions directory
        session_files = list(self.sessions_dir.glob("*.jsonl"))
        self.console.log(f"   Found {len(session_files)} session files", style="dim")
        self.console.log(f"   Using {self.workers} parallel workers", style="dim")

        all_hits = []

        def process_session(session_file: Path) -> tuple[str, list[SessionHit]]:
            """Process a single session (for parallel execution)."""
            session_id = session_file.stem
            first_prompt = ""

            try:
                # Stream file (FAST - no memory load)
                hits = self.bulk_detector.scan_session_file(session_id, session_file, first_prompt)
                return session_id, hits
            except Exception as e:
                return session_id, []

        # Process sessions in parallel
        with Progress(console=self.console) as progress:
            task = progress.add_task(
                "   [cyan]Scanning sessions...",
                total=len(session_files)
            )

            with ThreadPoolExecutor(max_workers=self.workers) as executor:
                futures = {
                    executor.submit(process_session, sf): sf
                    for sf in session_files
                }

                for future in as_completed(futures):
                    session_id, hits = future.result()
                    all_hits.extend(hits)

                    if hits:
                        self.console.log(
                            f"   → {session_id[:12]}... found {len(hits)} hits",
                            style="dim"
                        )

                    progress.update(task, advance=1)

        self.console.log(
            f"✓ Found {len(all_hits)} total hits across {len(session_files)} sessions",
            style="green"
        )
        return all_hits

    # ========================================================================
    # Phase 3: Classify
    # ========================================================================

    def classify(self, hits: list[SessionHit]) -> list[Classification]:
        """Classify session-plan relationships."""
        self.console.log("🏷️  Classifying session-plan relationships...")

        # Group hits by (plan_filename, session_id)
        hits_by_pair: dict[tuple[str, str], list[SessionHit]] = defaultdict(list)
        for hit in hits:
            hits_by_pair[(hit.plan_filename, hit.session_id)].append(hit)

        self.console.log(
            f"   Found {len(hits_by_pair)} unique session-plan pairs",
            style="dim"
        )

        classifications = self.classifier_pipeline.classify_all(hits_by_pair)

        # Log classification breakdown
        from collections import Counter
        role_counts = Counter(c.role for c in classifications)
        for role, count in sorted(role_counts.items(), key=lambda x: x[0].value):
            self.console.log(f"   → {role.value}: {count}", style="dim")

        self.console.log(
            f"✓ Classified {len(classifications)} relationships",
            style="green"
        )
        return classifications

    # ========================================================================
    # Phase 4: Emit Final Output
    # ========================================================================

    def emit_output(
        self, plans: list[PlanDict], classifications: list[Classification]
    ) -> dict[str, PlanOutput]:
        """Generate final plan-sessions mapping."""
        self.console.log("📊 Generating final plan-sessions mapping...")

        # Group classifications by plan
        cls_by_plan: dict[str, list[Classification]] = defaultdict(list)
        for cls in classifications:
            cls_by_plan[cls.plan_filename].append(cls)

        output = {}
        for plan in plans:
            plan_cls = cls_by_plan.get(plan.filename, [])

            # Find creator (prefer plan metadata, fallback to classification)
            created_by = plan.project_path  # Simplified - could check creator_session
            creating_sessions = [
                c.session_id
                for c in plan_cls
                if c.role
                in (
                    ClassificationRole.CREATING,
                    ClassificationRole.CREATING_AND_IMPLEMENTING,
                )
            ]
            if creating_sessions:
                created_by = creating_sessions[0]

            # Find implementers
            implemented_by = [
                c.session_id
                for c in plan_cls
                if c.role
                in (
                    ClassificationRole.IMPLEMENTING,
                    ClassificationRole.CREATING_AND_IMPLEMENTING,
                )
            ]

            # Find reviewers
            reviewed_by = [
                c.session_id for c in plan_cls if c.role == ClassificationRole.REVIEWING
            ]

            # Determine status
            if implemented_by:
                status = "implemented"
            elif creating_sessions:
                status = "drafted"
            else:
                status = "orphaned"

            output[plan.filename] = PlanOutput(
                title=plan.title,
                created_by=created_by,
                implemented_by=implemented_by,
                reviewed_by=reviewed_by,
                status=status,
            )

        # Log status breakdown
        implemented = sum(1 for p in output.values() if p.status == "implemented")
        drafted = sum(1 for p in output.values() if p.status == "drafted")
        orphaned = sum(1 for p in output.values() if p.status == "orphaned")

        self.console.log(f"   → Implemented: {implemented}", style="green")
        self.console.log(f"   → Drafted: {drafted}", style="yellow")
        self.console.log(f"   → Orphaned: {orphaned}", style="dim")
        self.console.log(f"✓ Generated output for {len(output)} plans", style="green")

        return output

    # ========================================================================
    # Phase 5: Generate Trace Logs
    # ========================================================================

    def _get_schema(self) -> dict[str, Any]:
        """Get claude-plans schema (cached)."""
        if self._schema_cache is None:
            result = subprocess.run(
                ["claude-plans", "schema"],
                capture_output=True,
                text=True,
                check=True,
            )
            self._schema_cache = json.loads(result.stdout)
        return self._schema_cache

    def _get_valid_statuses(self) -> list[str]:
        """Get valid status enum values from schema (cached)."""
        if self._status_enum_cache is None:
            schema = self._get_schema()
            # Navigate: $defs.PlanDict.properties.status.enum
            try:
                status_enum = schema["$defs"]["PlanDict"]["properties"]["status"]["enum"]
                self._status_enum_cache = status_enum
            except (KeyError, TypeError):
                # Fallback if schema structure changes
                self.console.log("⚠️  Could not parse status enum from schema, using fallback", style="yellow")
                self._status_enum_cache = ["draft", "in_progress", "approved", "completed", "blocked"]
        return self._status_enum_cache

    def _map_internal_to_schema_status(self, internal_status: str) -> str | None:
        """Map our internal status (implemented/drafted/orphaned) to schema-compliant status."""
        valid_statuses = self._get_valid_statuses()

        # Mapping logic with schema validation
        mapping = {
            "implemented": "completed" if "completed" in valid_statuses else "done",
            "drafted": "draft" if "draft" in valid_statuses else None,
            "orphaned": None,  # No status override for orphaned
        }

        result = mapping.get(internal_status)

        # Validate result is in schema
        if result and result not in valid_statuses:
            self.console.log(f"⚠️  Status '{result}' not in schema enum: {valid_statuses}", style="yellow")
            return None

        return result

    def update_plan_statuses(
        self, output: dict[str, PlanOutput]
    ) -> None:
        """Update plan statuses using claude-plans CLI (now fixed to match schema)."""
        self.console.log("📝 Updating plan statuses via claude-plans CLI...")

        # Get valid status values from schema
        valid_statuses = self._get_valid_statuses()
        self.console.log(f"   Valid schema statuses: {', '.join(valid_statuses)}")

        # Count by status
        implemented = [k for k, v in output.items() if v.status == "implemented"]
        drafted = [k for k, v in output.items() if v.status == "drafted"]
        orphaned = [k for k, v in output.items() if v.status == "orphaned"]

        # Map to schema statuses
        impl_status = self._map_internal_to_schema_status("implemented")
        draft_status = self._map_internal_to_schema_status("drafted")

        self.console.log(f"   Implemented: {len(implemented)} → {impl_status}")
        self.console.log(f"   Drafted: {len(drafted)} → {draft_status}")
        self.console.log(f"   Orphaned: {len(orphaned)} → (no status set)")

        # Update implemented plans
        if impl_status:
            for filename in implemented:
                try:
                    subprocess.run(
                        ["claude-plans", "status", filename, impl_status],
                        check=True,
                        capture_output=True,
                    )
                except subprocess.CalledProcessError as e:
                    self.console.log(f"   Failed to update {filename}: {e}", style="yellow")

        # Update drafted plans
        if draft_status:
            for filename in drafted:
                try:
                    subprocess.run(
                        ["claude-plans", "status", filename, draft_status],
                        check=True,
                        capture_output=True,
                    )
                except subprocess.CalledProcessError as e:
                    self.console.log(f"   Failed to update {filename}: {e}", style="yellow")

        # Orphaned plans: don't set any status (leave as-is)

        updated_count = (len(implemented) if impl_status else 0) + (len(drafted) if draft_status else 0)
        self.console.log(f"✓ Updated {updated_count} plan statuses", style="green")


    def write_colocated_traces(
        self,
        plans: list[PlanDict],
        trace_logs: dict[str, TraceLog],
    ) -> None:
        """Write trace metadata as colocated .trace.json files and update plan frontmatter."""
        self.console.log("📝 Writing colocated trace metadata...")

        for plan in plans:
            trace_log = trace_logs.get(plan.filename)
            if not trace_log:
                continue

            # Colocated JSON file: ~/.claude/plans/2024-01-15-feature.md.trace.json
            plan_path = self.plans_dir / plan.filename
            trace_path = plan_path.parent / f"{plan_path.name}.trace.json"

            # Build JSON metadata
            trace_data = {
                "plan_filename": trace_log.plan_filename,
                "title": trace_log.title,
                "status": trace_log.status,
                "created_by": trace_log.created_by,
                "implemented_by": trace_log.implemented_by,
                "reviewed_by": trace_log.reviewed_by,
                "sessions": [
                    {
                        "session_id": s.session_id,
                        "role": s.role.value if s.role else None,
                        "signals": [
                            {
                                "signal_type": sig.signal_type.value,
                                "line_no": sig.line_no,
                                "snippet": sig.snippet,
                            }
                            for sig in s.signals
                        ],
                    }
                    for s in trace_log.sessions
                ],
            }

            # Write trace JSON
            trace_path.write_text(json.dumps(trace_data, indent=2))

            # Update plan frontmatter with trace reference
            self._update_plan_frontmatter(plan_path, trace_path.name, trace_log)

        self.console.log(f"✓ Wrote {len(trace_logs)} colocated trace files", style="green")

    def _update_plan_frontmatter(
        self, plan_path: Path, trace_filename: str, trace_log: TraceLog
    ) -> None:
        """Add trace metadata reference to plan frontmatter."""
        if not plan_path.exists():
            return

        content = plan_path.read_text()
        lines = content.split('\n')

        # Find frontmatter boundaries
        if not lines or lines[0] != '---':
            # No frontmatter - add it
            frontmatter = [
                '---',
                f'trace_file: {trace_filename}',
                f'trace_status: {trace_log.status}',
                f'trace_updated: {datetime.now().isoformat()}',
                '---',
                '',
            ]
            new_content = '\n'.join(frontmatter + lines)
            plan_path.write_text(new_content)
            return

        # Find end of frontmatter
        end_idx = None
        for i in range(1, len(lines)):
            if lines[i] == '---':
                end_idx = i
                break

        if end_idx is None:
            return  # Malformed frontmatter

        # Update or add trace fields
        trace_lines = [
            f'trace_file: {trace_filename}',
            f'trace_status: {trace_log.status}',
            f'trace_updated: {datetime.now().isoformat()}',
        ]

        # Remove existing trace_ fields
        frontmatter_lines = []
        for line in lines[1:end_idx]:
            if not line.startswith('trace_'):
                frontmatter_lines.append(line)

        # Rebuild frontmatter
        new_lines = (
            ['---']
            + frontmatter_lines
            + trace_lines
            + ['---']
            + lines[end_idx + 1:]
        )

        plan_path.write_text('\n'.join(new_lines))

    def generate_trace_logs(
        self,
        plans: list[PlanDict],
        hits: list[SessionHit],
        classifications: list[Classification],
        output: dict[str, PlanOutput],
    ) -> dict[str, TraceLog]:
        """Generate detailed trace logs for each plan."""
        self.console.log("📝 Generating trace logs...")

        # Group hits and classifications by plan
        hits_by_plan: dict[str, list[SessionHit]] = defaultdict(list)
        for hit in hits:
            hits_by_plan[hit.plan_filename].append(hit)

        cls_by_plan_session: dict[str, dict[str, Classification]] = defaultdict(dict)
        for cls in classifications:
            cls_by_plan_session[cls.plan_filename][cls.session_id] = cls

        trace_logs = {}
        for plan in plans:
            plan_output = output[plan.filename]
            plan_hits = hits_by_plan.get(plan.filename, [])

            # Group hits by session
            hits_by_session: dict[str, list[SessionHit]] = defaultdict(list)
            for hit in plan_hits:
                hits_by_session[hit.session_id].append(hit)

            # Build session evidence
            sessions = []
            for session_id, session_hits in hits_by_session.items():
                cls = cls_by_plan_session.get(plan.filename, {}).get(session_id)
                sessions.append(
                    SessionEvidence(
                        session_id=session_id, role=cls.role if cls else None, signals=session_hits
                    )
                )

            trace_logs[plan.filename] = TraceLog(
                plan_filename=plan.filename,
                title=plan.title,
                status=plan_output.status,
                created_by=plan_output.created_by,
                implemented_by=plan_output.implemented_by,
                reviewed_by=plan_output.reviewed_by,
                sessions=sessions,
            )

        self.console.log(f"✓ Generated {len(trace_logs)} trace logs", style="green")
        return trace_logs

    # ========================================================================
    # Full Pipeline
    # ========================================================================

    def run(
        self, output_json: Path | None = None, trace_dir: Path | None = None
    ) -> dict[str, PlanOutput]:
        """Run complete pipeline."""
        self.console.print("\n[bold]━━━ Plan Tracing Pipeline ━━━[/bold]\n")

        self.console.log("[bold cyan]Phase 1:[/bold cyan] Indexing plans")
        plans = self.index_plans()

        self.console.log("\n[bold cyan]Phase 2:[/bold cyan] Scanning sessions")
        hits = self.scan_sessions(plans)

        self.console.log("\n[bold cyan]Phase 3:[/bold cyan] Classifying relationships")
        classifications = self.classify(hits)

        self.console.log("\n[bold cyan]Phase 4:[/bold cyan] Emitting final output")
        output = self.emit_output(plans, classifications)

        if output_json:
            self.console.log(f"\n💾 Writing output to: [cyan]{output_json}[/cyan]")
            output_json.write_text(
                json.dumps(
                    {k: v.__dict__ for k, v in output.items()}, indent=2, default=str
                )
            )
            self.console.log(f"✓ Wrote {output_json.stat().st_size:,} bytes", style="green")

        self.console.log("\n[bold cyan]Phase 5:[/bold cyan] Updating plan statuses")
        self.update_plan_statuses(output)

        self.console.log("\n[bold cyan]Phase 6:[/bold cyan] Generating trace logs")
        trace_logs = self.generate_trace_logs(plans, hits, classifications, output)

        # Write colocated trace files (always)
        self.write_colocated_traces(plans, trace_logs)

        # Write separate trace directory (optional)
        if trace_dir:
            trace_dir.mkdir(parents=True, exist_ok=True)

            for filename, trace_log in track(
                trace_logs.items(),
                description="   Writing trace markdown",
                total=len(trace_logs),
                console=self.console
            ):
                trace_file = trace_dir / f"{filename}.trace.md"
                trace_file.write_text(trace_log.to_markdown())

            self.console.log(f"✓ Wrote trace logs to: [cyan]{trace_dir}[/cyan]", style="green")

        self.console.print("\n[bold green]✓ Pipeline complete![/bold green]\n")
        return output
