# Architecture

## Dependency Graph

```
┌─────────────────────────┐
│  claude-plan-tracer     │  ← This package
│  (custom analysis)      │
└───────────┬─────────────┘
            │
            │ imports
            ↓
┌─────────────────────────┐
│    claude_plans         │  ← Python package
│  (schema, models, CLI)  │
└───────────┬─────────────┘
            │
            │ calls
            ↓
┌─────────────────────────┐
│  claude-plans CLI       │  ← Command-line tool
│  (dump, status, etc.)   │
└─────────────────────────┘
```

## What We Import from `claude-plans`

```python
from claude_plans.loader import load_plans          # ← Plan loading
from claude_plans.models import PlanStatus          # ← Enum types
# We do NOT duplicate schema or models!
```

## What We Add

```python
from plan_tracer.pipeline import TracePlansPipeline  # ← Session scanning
from plan_tracer.signals import BulkSignalDetector  # ← Pattern detection
from plan_tracer.classifiers import ClassifierPipeline  # ← Heuristics
```

## Pipeline Flow

```
1. Index Plans
   └─→ claude_plans.loader.load_plans()
         ↓
   Plans with schema-validated types

2. Scan Sessions
   └─→ BulkSignalDetector (optimized matching)
         ↓
   Session hits with line numbers

3. Classify
   └─→ ClassifierPipeline (heuristic rules)
         ↓
   Relationships: creating/implementing/incidental

4. Update Status
   └─→ subprocess.run(["claude-plans", "status", ...])
         ↓
   Plan status updated in frontmatter

5. Write Traces
   └─→ Colocated .trace.json files
         ↓
   Evidence files next to plans
```

## Key Design Decisions

**1. Use `claude-plans` types directly**
- Import `PlanStatus` enum - don't redefine
- Use `load_plans()` - don't shell out ourselves
- Depend on schema programmatically

**2. Keep analysis separate**
- Session scanning = custom (not in `claude-plans`)
- Classification = custom (not in `claude-plans`)
- Trace format = custom (not in `claude-plans`)

**3. Output via CLI**
- Use `claude-plans status` command
- Validates against schema automatically
- Keeps mutation logic in one place
