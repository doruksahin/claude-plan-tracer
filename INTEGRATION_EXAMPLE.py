"""
Example showing how claude-plan-tracer uses claude-plans as dependency.

This file demonstrates the "screaming architecture" - it's obvious
that we depend on claude_plans and don't duplicate anything.
"""

# ═══════════════════════════════════════════════════════════════
# CORE DEPENDENCY: Import from claude-plans (not local copies)
# ═══════════════════════════════════════════════════════════════

from claude_plans.loader import load_plans  # ← Plan loading from source
from claude_plans.models import PlanStatus  # ← Enum from source

# ═══════════════════════════════════════════════════════════════
# OUR CODE: Custom analysis (not in claude-plans)
# ═══════════════════════════════════════════════════════════════

from plan_tracer.signals import BulkSignalDetector  # ← Session scanning
from plan_tracer.classifiers import ClassifierPipeline  # ← Heuristics
from plan_tracer.models import TraceLog  # ← Trace format


def run_trace_pipeline(plans_dir, sessions_dir):
    """Example pipeline showing dependency usage."""

    # ──────────────────────────────────────────────────────────
    # Step 1: Load plans FROM claude-plans (not subprocess)
    # ──────────────────────────────────────────────────────────
    plans = load_plans(plans_dir)  # ← Uses claude_plans.loader

    # ──────────────────────────────────────────────────────────
    # Step 2: Get valid statuses FROM claude-plans enum
    # ──────────────────────────────────────────────────────────
    valid_statuses = [s.value for s in PlanStatus]  # ← Uses claude_plans.models
    print(f"Valid statuses from claude-plans: {valid_statuses}")

    # ──────────────────────────────────────────────────────────
    # Step 3: OUR custom logic (session scanning)
    # ──────────────────────────────────────────────────────────
    detector = BulkSignalDetector(plans)  # ← Our code
    hits = detector.scan_sessions(sessions_dir)  # ← Our code

    # ──────────────────────────────────────────────────────────
    # Step 4: OUR custom logic (classification)
    # ──────────────────────────────────────────────────────────
    classifier = ClassifierPipeline()  # ← Our code
    classifications = classifier.classify(hits)  # ← Our code

    # ──────────────────────────────────────────────────────────
    # Step 5: Update status USING claude-plans CLI
    # ──────────────────────────────────────────────────────────
    import subprocess

    for plan_filename, status in [("plan.md", "completed")]:
        subprocess.run(
            ["claude-plans", "status", plan_filename, status],  # ← CLI from claude-plans
            check=True,
        )

    return classifications


# ═══════════════════════════════════════════════════════════════
# ARCHITECTURE SUMMARY
# ═══════════════════════════════════════════════════════════════
#
# claude_plans provides:    We provide:
# ├─ PlanStatus enum    →   ├─ BulkSignalDetector
# ├─ load_plans()       →   ├─ ClassifierPipeline
# ├─ claude-plans CLI   →   ├─ TraceLog format
# └─ JSON Schema        →   └─ Custom heuristics
#
# We IMPORT from them, we DON'T duplicate.
# ═══════════════════════════════════════════════════════════════
