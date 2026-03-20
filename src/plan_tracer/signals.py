"""Signal detectors - OPTIMIZED for bulk scanning using simple string matching.

Performance: Matches bash script approach exactly - JSON parsing + 'in' operator (NO REGEX).
"""

from __future__ import annotations

import json
from pathlib import Path

# ← CORE DEPENDENCY: Import from claude-plans
from claude_plans.models import Plan as PlanDict
from .models import SessionHit, SignalType


class BulkSignalDetector:
    """Optimized detector using simple string matching (matches bash approach).

    Uses Python's built-in 'in' operator which is highly optimized C code.
    This matches the bash script's embedded Python exactly.
    """

    MIN_TITLE_LENGTH = 20

    def __init__(self, plans: list[PlanDict]):
        """Build lookup sets for simple string matching."""
        self.plans = plans

        # Store filenames for simple 'in' checking
        self.plan_filenames: set[str] = {plan.filename for plan in plans}

        # Store title -> filename mapping (only long titles)
        self.plan_titles: dict[str, str] = {
            plan.title: plan.filename
            for plan in plans
            if len(plan.title) >= self.MIN_TITLE_LENGTH
        }

    def scan_session_file(
        self,
        session_id: str,
        session_file: Path,
        first_prompt: str = ""
    ) -> list[SessionHit]:
        """Scan session file using simple string matching (MATCHES BASH SCRIPT EXACTLY).

        Uses Python's built-in 'in' operator - highly optimized C implementation.
        This is the same approach as the bash script's embedded Python.
        """
        hits = []

        # Track what we've found to avoid duplicates
        seen: set[tuple[str, SignalType]] = set()

        # Stream file line by line (FAST - no memory load)
        with open(session_file, 'r') as f:
            for line_no, line in enumerate(f, start=1):
                line = line.strip()
                if not line:
                    continue

                # Try to parse as JSON to check for tool_use (MATCHES BASH)
                try:
                    obj = json.loads(line)
                    # Check for tool_use in message content
                    msg = obj.get("message", {})
                    content = msg.get("content", [])
                    if isinstance(content, list):
                        for item in content:
                            if isinstance(item, dict) and item.get("type") == "tool_use":
                                tool_name = item.get("name", "")
                                tool_input = item.get("input", {})
                                if isinstance(tool_input, dict):
                                    file_path = tool_input.get("file_path", "")
                                    if tool_name in ("Write", "Edit") and ".claude/plans/" in file_path:
                                        for fn in self.plan_filenames:
                                            if fn in file_path:
                                                key = (fn, SignalType.WRITE_TOOL)
                                                if key not in seen:
                                                    seen.add(key)
                                                    hits.append(SessionHit(
                                                        plan_filename=fn,
                                                        session_id=session_id,
                                                        signal_type=SignalType.WRITE_TOOL,
                                                        line_no=line_no,
                                                        snippet=f"{tool_name} to {file_path}"[:150],
                                                    ))
                except json.JSONDecodeError:
                    pass  # Not JSON, skip

                # Simple 'in' operator for filename matching (MATCHES BASH)
                for fn in self.plan_filenames:
                    if fn in line:
                        key = (fn, SignalType.FILENAME_MATCH)
                        if key not in seen:
                            seen.add(key)
                            hits.append(SessionHit(
                                plan_filename=fn,
                                session_id=session_id,
                                signal_type=SignalType.FILENAME_MATCH,
                                line_no=line_no,
                                snippet=line[:150],
                            ))

                # Simple 'in' operator for title matching (MATCHES BASH)
                for title, fn in self.plan_titles.items():
                    if title in line:
                        key = (fn, SignalType.TITLE_MATCH)
                        if key not in seen:
                            seen.add(key)
                            hits.append(SessionHit(
                                plan_filename=fn,
                                session_id=session_id,
                                signal_type=SignalType.TITLE_MATCH,
                                line_no=line_no,
                                snippet=line[:150],
                            ))

        # Check first_prompt for all plans
        if first_prompt:
            for plan in self.plans:
                if plan.filename in first_prompt or plan.title in first_prompt:
                    key = (plan.filename, SignalType.FIRST_PROMPT_INJECT)
                    if key not in seen:
                        seen.add(key)
                        hits.append(SessionHit(
                            plan_filename=plan.filename,
                            session_id=session_id,
                            signal_type=SignalType.FIRST_PROMPT_INJECT,
                            line_no=0,
                            snippet=first_prompt[:150],
                        ))

        return hits


# Legacy classes for backwards compatibility (unused in optimized pipeline)

class WriteToolDetector:
    """Detects Write/Edit tool calls referencing plan files."""

    def detect(self, plan: PlanDict, session_id: str, session_lines: list[str]) -> list[SessionHit]:
        """Find write_tool signals."""
        hits = []
        plan_filename = plan.filename

        for line_no, line in enumerate(session_lines, start=1):
            if re.search(rf"\b(?:Write|Edit) to.*{re.escape(plan_filename)}", line):
                hits.append(
                    SessionHit(
                        plan_filename=plan_filename,
                        session_id=session_id,
                        signal_type=SignalType.WRITE_TOOL,
                        line_no=line_no,
                        snippet=line.strip()[:150],
                    )
                )

        return hits


class TitleMatchDetector:
    """Detects plan title mentions in session text."""

    MIN_TITLE_LENGTH = 20

    def detect(self, plan: PlanDict, session_id: str, session_lines: list[str]) -> list[SessionHit]:
        """Find title_match signals."""
        if len(plan.title) < self.MIN_TITLE_LENGTH:
            return []

        hits = []
        title_pattern = re.escape(plan.title)

        for line_no, line in enumerate(session_lines, start=1):
            if re.search(title_pattern, line, re.IGNORECASE):
                hits.append(
                    SessionHit(
                        plan_filename=plan.filename,
                        session_id=session_id,
                        signal_type=SignalType.TITLE_MATCH,
                        line_no=line_no,
                        snippet=line.strip()[:150],
                    )
                )

        return hits


class FilenameMatchDetector:
    """Detects plan filename mentions in session text."""

    def detect(self, plan: PlanDict, session_id: str, session_lines: list[str]) -> list[SessionHit]:
        """Find filename_match signals."""
        hits = []
        filename_pattern = re.escape(plan.filename)

        for line_no, line in enumerate(session_lines, start=1):
            if re.search(filename_pattern, line):
                hits.append(
                    SessionHit(
                        plan_filename=plan.filename,
                        session_id=session_id,
                        signal_type=SignalType.FILENAME_MATCH,
                        line_no=line_no,
                        snippet=line.strip()[:150],
                    )
                )

        return hits


class FirstPromptDetector:
    """Detects plan injection via first_prompt from claude-sessions."""

    def detect_from_session_info(
        self, plan: PlanDict, session_id: str, first_prompt: str
    ) -> SessionHit | None:
        """Check if plan was injected in first_prompt."""
        if plan.filename in first_prompt or plan.title in first_prompt:
            return SessionHit(
                plan_filename=plan.filename,
                session_id=session_id,
                signal_type=SignalType.FIRST_PROMPT_INJECT,
                line_no=0,
                snippet=first_prompt[:150],
            )
        return None


class SignalPipeline:
    """Orchestrates multiple signal detectors (LEGACY - slow version)."""

    def __init__(
        self,
        detectors: list[WriteToolDetector | TitleMatchDetector | FilenameMatchDetector] | None = None,
    ):
        self.detectors = detectors or [
            WriteToolDetector(),
            TitleMatchDetector(),
            FilenameMatchDetector(),
        ]
        self.first_prompt_detector = FirstPromptDetector()

    def detect_all(
        self,
        plan: PlanDict,
        session_id: str,
        session_lines: list[str],
        first_prompt: str = "",
    ) -> list[SessionHit]:
        """Run all detectors and return combined results."""
        hits = []

        # Run transcript detectors
        for detector in self.detectors:
            hits.extend(detector.detect(plan, session_id, session_lines))

        # Check first_prompt injection
        if first_prompt:
            fp_hit = self.first_prompt_detector.detect_from_session_info(
                plan, session_id, first_prompt
            )
            if fp_hit:
                hits.append(fp_hit)

        # Deduplicate: same session + plan + signal_type → keep first occurrence
        seen = set()
        unique_hits = []
        for hit in hits:
            key = (hit.session_id, hit.plan_filename, hit.signal_type)
            if key not in seen:
                seen.add(key)
                unique_hits.append(hit)

        return unique_hits
