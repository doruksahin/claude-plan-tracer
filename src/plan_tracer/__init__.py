"""Type-safe plan implementation tracing pipeline.

Single Source of Truth: claude-plans and claude-sessions JSON schemas.
Types are auto-generated via codegen.py - no manual duplication.
"""

from .classifiers import ClassifierPipeline, HeuristicClassifier, LLMClassifier
# ← CORE DEPENDENCY: Import from claude-plans (not local copies)
from claude_plans.models import Plan as PlanDict, PlanStatus
from .models import (
    Classification,
    ClassificationMethod,
    ClassificationRole,
    PlanOutput,
    SessionEvidence,
    SessionHit,
    SignalType,
    TraceLog,
)
from .pipeline import TracePlansPipeline
from .signals import (
    FilenameMatchDetector,
    FirstPromptDetector,
    SignalPipeline,
    TitleMatchDetector,
    WriteToolDetector,
)

__version__ = "2.0.0"  # Schema-driven version

__all__ = [
    # Main pipeline
    "TracePlansPipeline",
    # Generated types (SSOT from upstream)
    "PlanDict",
    "PlanStatus",
    "SessionDict",
    "OldSessionDict",
    # Pipeline-specific models
    "SignalType",
    "SessionHit",
    "Classification",
    "ClassificationRole",
    "ClassificationMethod",
    "TraceLog",
    "SessionEvidence",
    "PlanOutput",
    # Signal detection
    "SignalPipeline",
    "WriteToolDetector",
    "TitleMatchDetector",
    "FilenameMatchDetector",
    "FirstPromptDetector",
    # Classification
    "ClassifierPipeline",
    "HeuristicClassifier",
    "LLMClassifier",
]
