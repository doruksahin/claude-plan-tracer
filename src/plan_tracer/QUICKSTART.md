# Quick Start

## ✅ What Was Built

A **type-safe, DRY, extensible** Python package replacing the bash/Python hybrid pipeline.

## Package Structure

```
trace_plan_sessions_py/
├── compat.py          # Upstream type compatibility (claude-plans, claude-sessions)
├── models.py          # Pipeline-specific models + re-exports
├── signals.py         # Signal detection strategies (extensible)
├── classifiers.py     # Classification strategies (extensible)
├── pipeline.py        # Main orchestration
├── __main__.py        # CLI entry point
└── pyproject.toml     # Package metadata

~980 lines total - clean, focused, type-safe
```

## Key Features

### ✅ Type Compliance
- **Reuses** `claude-plans.models.Plan` and `claude-sessions.models.SessionInfo`
- **Fallback stubs** if packages not installed (compat layer)
- **No schema drift** - stays in sync with upstream CLIs

### ✅ DRY
- Zero type duplication
- Shared signal pipeline
- Reusable as library

### ✅ SRP
Each module has one clear responsibility (see ARCHITECTURE.md)

### ✅ Extensible
- Strategy pattern for signal detectors
- Strategy pattern for classifiers
- Protocol types for duck typing with type safety

## Usage

### As Library

```python
from trace_plan_sessions_py import TracePlansPipeline
from pathlib import Path

pipeline = TracePlansPipeline(
    plans_dir=Path.home() / ".claude/plans",
    sessions_dir=Path("~/.claude/projects/my-project"),
)

output = pipeline.run(
    output_json=Path("/tmp/output.json"),
    trace_dir=Path("/tmp/traces"),
)
```

### As CLI

```bash
cd ~/projects/skills-tui-rs/scripts

# Full pipeline
python3 -m trace_plan_sessions_py \
  --plans-dir ~/.claude/plans \
  --sessions-dir ~/.claude/projects/-Users-doruk-projects-skills-tui-rs \
  --output /tmp/output.json \
  --trace-dir /tmp/traces

# With LLM classification
python3 -m trace_plan_sessions_py ... --use-llm
```

## Current Status

✅ **Code complete** - all phases implemented
✅ **Type-safe** - full annotations
✅ **Tested** - imports work, syntax valid
⚠️ **Performance** - needs optimization for large session sets (currently times out on 188 sessions)

## Next Steps

### 1. Performance Optimization

```python
# Add progress bars
from rich.progress import track

for session_file in track(session_files, description="Scanning..."):
    ...

# Add parallel processing
from concurrent.futures import ThreadPoolExecutor

with ThreadPoolExecutor() as executor:
    futures = [executor.submit(scan_session, sf) for sf in session_files]
    ...
```

### 2. Add Tests

```bash
cd trace_plan_sessions_py
mkdir tests

# tests/test_signals.py
def test_write_tool_detector():
    detector = WriteToolDetector()
    lines = ["Write to /plans/test.md"]
    hits = detector.detect(plan, "session-123", lines)
    assert len(hits) == 1
```

### 3. Install as Package

```bash
cd ~/projects/skills-tui-rs/scripts/trace_plan_sessions_py
pip install -e .

# Then use anywhere
trace-plans --help
```

## Comparison: Bash vs Python

| **Bash Scripts** | **Python Package** |
|------------------|-------------------|
| ~800 lines across 7 scripts | ~980 lines in 1 package |
| No type safety | Full type annotations |
| Edit scripts to extend | Strategy pattern for extension |
| CLI only | Import as library |
| JSON parsing | Direct upstream types |
| No IDE support | Full IntelliSense |

## Documentation

- **ARCHITECTURE.md** - Design patterns, extensibility examples
- **SUMMARY.md** - Complete feature breakdown
- **README.md** - Usage examples
- **This file** - Quick start guide

## Example: Adding a Signal Detector

```python
# signals.py
class GitLogDetector:
    def detect(self, plan, session_id, session_lines):
        hits = []
        for line_no, line in enumerate(session_lines):
            if f"git commit" in line and plan.filename in line:
                hits.append(SessionHit(
                    plan_filename=plan.filename,
                    session_id=session_id,
                    signal_type=SignalType.GIT_LOG,
                    line_no=line_no,
                    snippet=line[:150]
                ))
        return hits

# Use it
pipeline = SignalPipeline(detectors=[
    WriteToolDetector(),
    TitleMatchDetector(),
    GitLogDetector(),  # ← Your new detector
])
```

## Migration Path

1. ✅ Keep bash scripts (still work, good reference)
2. ✅ Run Python side-by-side
3. ⚠️ Compare outputs (when Python performance fixed)
4. ⏸️ Switch when confident
5. ⏸️ Extend with new features

The bash scripts remain as working reference.
