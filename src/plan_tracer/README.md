# trace-plan-sessions (Python)

Type-safe, schema-driven plan tracing pipeline.

## Quick Start

### For Large Datasets (>100MB) - USE BASH

```bash
cd ../trace-plan-sessions
./run-full-pipeline.sh ~/.claude/plans <sessions-dir> /tmp/output.json
```

**Time: ~30 seconds for typical workload**

### For Small Datasets or Development - USE PYTHON

```bash
python3 -m trace_plan_sessions_py \
  --plans-dir ~/.claude/plans \
  --sessions-dir <sessions-dir> \
  --output /tmp/output.json
```

**Time: ~1-5 minutes for small datasets**

⚠️ **WARNING:** Python version is ~1000x slower on large datasets (>1GB). See PERFORMANCE.md.

## When to Use Python vs Bash

| Use Case | Tool | Why |
|----------|------|-----|
| **Production batch processing** | 🔧 Bash | 1000x faster on large data |
| **One-time full analysis** | 🔧 Bash | Proven, optimized, fast |
| **Library integration** | 🐍 Python | Import as module |
| **Testing individual plans** | 🐍 Python | Type-safe API |
| **Extending signals/classifiers** | 🐍 Python | Strategy pattern |
| **Small datasets (<10MB)** | 🐍 Python | Comparable performance |

## Value Proposition

### Why Python Implementation

The Python package provides:

1. ✅ **Schema-driven types** - Auto-generated from `claude-plans schema` and `claude-sessions schema`
2. ✅ **Type safety** - Full annotations, IDE autocomplete
3. ✅ **Extensibility** - Add custom signal detectors via Strategy pattern
4. ✅ **Testability** - Unit test individual components
5. ✅ **Reusability** - `from trace_plan_sessions_py import TracePlansPipeline`
6. ✅ **Rich logging** - Progress bars, colored output
7. ✅ **Aho-Corasick** - O(text_length) multi-pattern matching for scalability

### Performance: v2 (Aho-Corasick)

**Algorithm:** Finite state machine finds ALL patterns in single pass
- v1 (regex): O(patterns × text) = 4.7B operations
- v2 (Aho-Corasick): O(text) for filename/title, still O(patterns × text) for write patterns

**Measured Results:**
- v1: 210 seconds/session
- v2: 9.85 seconds/session (**21.3x speedup**)
- Projected for 631 sessions: v1 = 3.5 hours, v2 = 1.7 hours
- Bash: ~30 seconds (still 206x faster)

**Bottom Line:** Aho-Corasick provides solid speedup. Use v2 for development, bash for production.

## Architecture

Schema-driven approach (SSOT from upstream CLIs):

```
claude-plans schema  ──┐
                       ├──> codegen.py ──> generated/
claude-sessions schema ─┘
                                ↓
                         models.py imports
                         signals.py uses types
                         pipeline.py orchestrates
```

## Usage as Library

```python
from trace_plan_sessions_py import TracePlansPipeline
from pathlib import Path

# Initialize
pipeline = TracePlansPipeline(
    plans_dir=Path.home() / ".claude/plans",
    sessions_dir=Path("./sessions"),
    workers=4,
)

# Run
output = pipeline.run(
    output_json=Path("output.json"),
    trace_dir=Path("traces"),
)

# Access results
for plan_filename, plan_output in output.items():
    if plan_output.status == "implemented":
        print(f"{plan_filename}: {len(plan_output.implemented_by)} sessions")
```

## Extending

### Add Custom Signal Detector

```python
from trace_plan_sessions_py.signals import BulkSignalDetector

class MyCustomDetector(BulkSignalDetector):
    def scan_session_file(self, session_id, session_file, first_prompt):
        # Your custom logic
        return hits
```

### Add Custom Classifier

```python
from trace_plan_sessions_py.classifiers import Classifier

class MyClassifier:
    def classify(self, plan_filename, session_id, hits):
        # Your logic
        return Classification(...)
```

## Documentation

- **README.md** (this file) - Quick start + when to use what
- **SCHEMA_DRIVEN.md** - Type generation from upstream schemas
- **PERFORMANCE.md** - Why Python is slower, recommendations
- **OPTIMIZATION.md** - Technical details of optimizations attempted
- **ARCHITECTURE.md** - Design patterns, extensibility
- **QUICKSTART.md** - Detailed usage examples

## Regenerate Types

When upstream schemas change:

```bash
python3 codegen.py
```

Types auto-update from `claude-plans schema` and `claude-sessions schema`.

## Performance Comparison

| Metric | Bash | Python v1 (regex) | Python v2 (Aho-Corasick) |
|--------|------|-------------------|--------------------------|
| **631 sessions (988MB)** | ~30s | ~3.5 hours | ~1.7 hours |
| **Per-session time** | 0.16s | 210s | 9.85s |
| **Speedup vs v1** | 1312x ✅ | 1x | 21.3x ✅ |

**Conclusion:**
- **v2 (Aho-Corasick):** 21x faster than v1 - suitable for development/integration
- **Bash:** Still 206x faster than v2 - best for production large-scale runs

## Summary

✅ **Goals achieved:**
- Schema-driven (SSOT)
- Type-safe (auto-generated)
- Extensible (Strategy pattern)
- Well-documented

⚠️ **Performance trade-off:**
- Python: ~1000x slower on large datasets
- Use bash scripts for production runs

**Both implementations are valuable for different use cases.**
