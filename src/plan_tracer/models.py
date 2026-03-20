"""Pipeline-specific models.

ARCHITECTURE NOTE:
Upstream types come from claude_plans (dependency), NOT local generated/.
This module only defines pipeline-specific types.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from enum import Enum

# ← CORE DEPENDENCY: Import from claude-plans (not local copies)
from claude_plans.models import Plan as PlanDict, PlanStatus

__all__ = [
    # Re-export upstream types (from claude-plans)
    "PlanDict",
    "PlanStatus",
    # Pipeline-specific types (ours)
    "SignalType",
    "SessionHit",
    "ClassificationRole",
    "ClassificationMethod",
    "Classification",
    "TraceLog",
    "SessionEvidence",
    "PlanOutput",
]


# ============================================================================
# Signal Detection
# ============================================================================


class SignalType(Enum):
    """Types of signals that indicate plan references in session transcripts."""

    WRITE_TOOL = "write_tool"
    TITLE_MATCH = "title_match"
    FILENAME_MATCH = "filename_match"
    FIRST_PROMPT_INJECT = "first_prompt_inject"


@dataclass(frozen=True)
class SessionHit:
    """A signal found in a session transcript indicating a plan reference."""

    plan_filename: str
    session_id: str
    signal_type: SignalType
    line_no: int
    snippet: str


# ============================================================================
# Classification
# ============================================================================


class ClassificationRole(Enum):
    """Role of a session relative to a plan."""

    CREATING = "creating"
    IMPLEMENTING = "implementing"
    CREATING_AND_IMPLEMENTING = "creating+implementing"
    REVIEWING = "reviewing"
    INCIDENTAL = "incidental"


class ClassificationMethod(Enum):
    """Method used to determine classification."""

    DETERMINISTIC = "deterministic"
    LLM = "llm"
    MANUAL = "manual"


@dataclass(frozen=True)
class Classification:
    """Classification result for a session-plan pair."""

    plan_filename: str
    session_id: str
    role: ClassificationRole
    method: ClassificationMethod
    confidence: float = 1.0
    reasoning: str = ""


# ============================================================================
# Trace Logs
# ============================================================================


@dataclass
class SessionEvidence:
    """Evidence from a single session for trace logs."""

    session_id: str
    role: ClassificationRole | None
    signals: list[SessionHit]


@dataclass
class TraceLog:
    """Trace log for a single plan showing classification reasoning."""

    plan_filename: str
    title: str
    status: str  # implemented, drafted, orphaned
    created_by: str | None
    implemented_by: list[str]
    reviewed_by: list[str]
    sessions: list[SessionEvidence]

    def to_markdown(self) -> str:
        """Render trace log as markdown."""
        lines = [
            f"# Trace Log: {self.plan_filename}",
            "",
            f"**Title:** {self.title}",
            f"**Status:** `{self.status.upper()}`",
            "",
            "## Decision Summary",
            "",
        ]

        if self.status == "implemented":
            lines.append(f"✅ **Implemented** — Found {len(self.implemented_by)} implementing session(s)")
            if self.created_by:
                lines.append(f"   - Created in: `{self.created_by}`")
            for sid in self.implemented_by:
                lines.append(f"   - Implemented in: `{sid}`")
        elif self.status == "drafted":
            lines.append("📝 **Drafted** — Created but not yet implemented")
            if self.created_by:
                lines.append(f"   - Created in: `{self.created_by}`")
        else:
            lines.append("❓ **Orphaned** — No session references found")

        lines.append("")

        if not self.sessions:
            lines.append("_(No session references found)_")
        else:
            lines.append("## Evidence by Session")
            lines.append("")

            for session_ev in self.sessions:
                lines.append(f"### Session `{session_ev.session_id}`")
                lines.append("")

                if session_ev.role:
                    lines.append(f"**Role:** `{session_ev.role.value}`")
                    lines.append("")

                # Signal breakdown
                signal_counts = Counter(hit.signal_type for hit in session_ev.signals)

                lines.append("**Signals found:**")
                for signal_type, count in sorted(signal_counts.items(), key=lambda x: x[0].value):
                    lines.append(f"- `{signal_type.value}`: {count} occurrence(s)")
                lines.append("")

                # Snippets
                lines.append("<details>")
                lines.append("<summary>Evidence snippets</summary>")
                lines.append("")
                for hit in sorted(session_ev.signals, key=lambda h: h.line_no):
                    snippet = hit.snippet.strip()[:120]
                    lines.append(f"**Line {hit.line_no}** (`{hit.signal_type.value}`):")
                    lines.append("```")
                    lines.append(snippet)
                    lines.append("```")
                    lines.append("")
                lines.append("</details>")
                lines.append("")

        lines.append("---")
        lines.append("*Generated by trace-plan-sessions pipeline*")

        return "\n".join(lines)


# ============================================================================
# Pipeline Output
# ============================================================================


@dataclass
class PlanOutput:
    """Final output for a single plan."""

    title: str
    created_by: str | None
    implemented_by: list[str]
    reviewed_by: list[str]
    status: str  # implemented, drafted, orphaned
