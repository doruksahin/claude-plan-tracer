"""Classifiers - determine session roles (creating/implementing/etc) from signals."""

from __future__ import annotations

from collections import Counter

from .models import Classification, ClassificationMethod, ClassificationRole, SessionHit, SignalType


class HeuristicClassifier:
    """Rule-based classifier using signal patterns."""

    def classify(self, plan_filename: str, session_id: str, hits: list[SessionHit]) -> Classification:
        """Classify based on heuristic rules."""
        if not hits:
            return Classification(
                plan_filename=plan_filename,
                session_id=session_id,
                role=ClassificationRole.INCIDENTAL,
                method=ClassificationMethod.DETERMINISTIC,
                confidence=1.0,
                reasoning="No hits found",
            )

        signal_counts = Counter(hit.signal_type for hit in hits)

        # Rule 1: write_tool → creating or implementing
        has_write = signal_counts[SignalType.WRITE_TOOL] > 0
        has_first_prompt = signal_counts[SignalType.FIRST_PROMPT_INJECT] > 0

        if has_write:
            # If first occurrence is a write_tool early in session → creating
            write_hits = [h for h in hits if h.signal_type == SignalType.WRITE_TOOL]
            first_write_line = min(h.line_no for h in write_hits)

            if first_write_line < 2000:  # Early in transcript
                role = ClassificationRole.CREATING_AND_IMPLEMENTING
                reasoning = f"write_tool at line {first_write_line} (early) → creating+implementing"
            else:
                role = ClassificationRole.IMPLEMENTING
                reasoning = f"write_tool at line {first_write_line} (late) → implementing"
        elif has_first_prompt:
            # Plan injected via first_prompt but no writes → implementing in child session
            role = ClassificationRole.IMPLEMENTING
            reasoning = "first_prompt injection without writes → implementing"
        else:
            # Only title/filename matches → incidental mention
            role = ClassificationRole.INCIDENTAL
            reasoning = f"Only {len(hits)} passive references → incidental"

        return Classification(
            plan_filename=plan_filename,
            session_id=session_id,
            role=role,
            method=ClassificationMethod.DETERMINISTIC,
            confidence=0.9 if has_write else 0.7,
            reasoning=reasoning,
        )


class LLMClassifier:
    """LLM-based classifier for ambiguous cases (placeholder for now)."""

    def classify(self, plan_filename: str, session_id: str, hits: list[SessionHit]) -> Classification:
        """Classify using LLM (mock implementation)."""
        # TODO: Implement real LLM classification
        # For now, fall back to heuristic
        fallback = HeuristicClassifier()
        classification = fallback.classify(plan_filename, session_id, hits)
        return Classification(
            plan_filename=classification.plan_filename,
            session_id=classification.session_id,
            role=classification.role,
            method=ClassificationMethod.LLM,
            confidence=classification.confidence,
            reasoning=f"LLM (mock): {classification.reasoning}",
        )


class ClassifierPipeline:
    """Orchestrates classification strategy."""

    def __init__(self, use_llm: bool = False):
        self.classifier = LLMClassifier() if use_llm else HeuristicClassifier()

    def classify_all(
        self, hits_by_session: dict[tuple[str, str], list[SessionHit]]
    ) -> list[Classification]:
        """Classify all session-plan pairs."""
        classifications = []
        for (plan_filename, session_id), hits in hits_by_session.items():
            classification = self.classifier.classify(plan_filename, session_id, hits)
            classifications.append(classification)
        return classifications
