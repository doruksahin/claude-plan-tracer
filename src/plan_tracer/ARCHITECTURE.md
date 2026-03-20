# Architecture: trace-plan-sessions (Python)

## Design Principles

✅ **DRY** - No duplication, reuses upstream types
✅ **SRP** - Each module has one clear responsibility
✅ **Extensible** - Strategy pattern for signals and classifiers
✅ **Type-safe** - Full type annotations, uses dataclasses and enums

## Package Structure

```
trace_plan_sessions_py/
├── compat.py          # Compatibility layer (upstream types + fallback stubs)
├── models.py          # Pipeline-specific models + re-exports
├── signals.py         # Signal detection strategies
├── classifiers.py     # Classification strategies
├── pipeline.py        # Main orchestration
├── __init__.py        # Public API
└── __main__.py        # CLI entry point
```

**Total:** ~500 lines of clean, focused code

## Type Reuse Strategy

### Upstream Types (via compat.py)

```python
from claude_plans.models import Plan, PlanStatus
from claude_sessions.models import SessionInfo, SessionStatus
```

**Fallback:** If packages not installed, uses stub definitions that match the real schemas.

**Benefit:** Type compatibility with upstream CLIs, no schema drift.

### Pipeline-Specific Types (models.py)

Only defines types that are specific to the tracing pipeline:

- `SignalType` - Enum for hit types
- `SessionHit` - A single signal occurrence (frozen dataclass)
- `ClassificationRole` - Enum for session roles
- `Classification` - Classification result (frozen dataclass)
- `TraceLog` - Rendered trace log with markdown export
- `PlanOutput` - Final per-plan output

## Extensibility Patterns

### 1. Strategy Pattern: Signal Detectors

```python
class WriteToolDetector:
    def detect(self, plan, session_id, session_lines) -> list[SessionHit]:
        ...

class TitleMatchDetector:
    def detect(self, plan, session_id, session_lines) -> list[SessionHit]:
        ...

# Add custom detector
class MyDetector:
    def detect(self, plan, session_id, session_lines) -> list[SessionHit]:
        return []  # Your logic

pipeline = SignalPipeline(detectors=[MyDetector(), ...])
```

### 2. Strategy Pattern: Classifiers

```python
class HeuristicClassifier:
    def classify(self, plan_filename, session_id, hits) -> Classification:
        ...

class LLMClassifier:
    def classify(self, plan_filename, session_id, hits) -> Classification:
        ...

# Swap strategy
pipeline = ClassifierPipeline(use_llm=True)
```

### 3. Protocol Types

```python
class SignalDetector(Protocol):
    def detect(...) -> list[SessionHit]: ...

class Classifier(Protocol):
    def classify(...) -> Classification: ...
```

Any class matching the protocol can be used (duck typing with type checking).

## Data Flow

```
claude-plans dump → [Plan]
                     ↓
        ┌───────────────────────┐
        │   SignalPipeline      │
        │  (4 detector types)   │
        └───────────────────────┘
                     ↓
              [SessionHit]
                     ↓
        ┌───────────────────────┐
        │  ClassifierPipeline   │
        │  (Heuristic or LLM)   │
        └───────────────────────┘
                     ↓
            [Classification]
                     ↓
        ┌───────────────────────┐
        │   emit_output()       │
        └───────────────────────┘
                     ↓
          {plan → PlanOutput}
                     ↓
        ┌───────────────────────┐
        │ generate_trace_logs() │
        └───────────────────────┘
                     ↓
             [TraceLog.md]
```

## Single Responsibility Breakdown

| Module | Responsibility |
|--------|----------------|
| `compat.py` | Import or stub upstream types |
| `models.py` | Define pipeline-specific data structures |
| `signals.py` | Find plan references in transcripts |
| `classifiers.py` | Determine session roles from hits |
| `pipeline.py` | Orchestrate phases, call CLIs, coordinate flow |
| `__main__.py` | Parse args, print output |

## Comparison: Bash vs Python

| Aspect | Bash (old) | Python (new) |
|--------|------------|--------------|
| Lines of code | ~800 (split across 7 scripts + embedded Python) | ~500 (single package) |
| Type safety | ❌ None | ✅ Full annotations |
| Extensibility | ⚠️ Modify scripts | ✅ Strategy pattern |
| Testing | ⚠️ Shell fixtures | ✅ Unit testable |
| Reusability | ❌ CLI only | ✅ Import as library |
| Type reuse | ❌ JSON parsing | ✅ Direct upstream types |
| Error handling | ⚠️ Exit codes | ✅ Typed exceptions |
| IDE support | ❌ No autocomplete | ✅ Full IntelliSense |

## Usage Examples

### As Library

```python
from trace_plan_sessions_py import TracePlansPipeline
from pathlib import Path

pipeline = TracePlansPipeline(
    plans_dir=Path.home() / ".claude/plans",
    sessions_dir=Path("~/.claude/projects/my-project"),
    use_llm=False,
)

output = pipeline.run(
    output_json=Path("/tmp/output.json"),
    trace_dir=Path("/tmp/traces"),
)

# Access programmatically
for plan_filename, plan_output in output.items():
    if plan_output.status == "implemented":
        print(f"{plan_filename}: {len(plan_output.implemented_by)} sessions")
```

### As CLI

```bash
python -m trace_plan_sessions_py \
  --plans-dir ~/.claude/plans \
  --sessions-dir ~/.claude/projects/my-project \
  --output /tmp/output.json \
  --trace-dir /tmp/traces
```

## Adding New Features

### New Signal Type

1. Add enum value to `SignalType` in `models.py`
2. Create detector class in `signals.py`
3. Add to `SignalPipeline.detectors`

### New Classification Role

1. Add enum value to `ClassificationRole` in `models.py`
2. Update classifier logic in `classifiers.py`
3. Update `emit_output()` to handle new role

### New Output Format

1. Add method to `TraceLog` (e.g., `to_html()`)
2. Call from `pipeline.run()`
