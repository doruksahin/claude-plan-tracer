# DEPENDENCY ARCHITECTURE

## ⚠️  CRITICAL: This Package Depends on `claude-plans`

```
┌───────────────────────────────────────────────────────────┐
│                                                           │
│   claude-plan-tracer (THIS PACKAGE)                      │
│   Custom analysis & session tracing                      │
│                                                           │
│   ┌─────────────────────────────────────────────┐       │
│   │  WE DO NOT DUPLICATE:                        │       │
│   │  ✗ Plan schema                               │       │
│   │  ✗ Plan types                                │       │
│   │  ✗ Plan loading logic                        │       │
│   │  ✗ Status enum                               │       │
│   │                                               │       │
│   │  WE IMPORT FROM claude_plans:                │       │
│   │  ✓ from claude_plans.models import PlanStatus│       │
│   │  ✓ from claude_plans.loader import load_plans│       │
│   │  ✓ subprocess.run(["claude-plans", "status"])│       │
│   └─────────────────────────────────────────────┘       │
│                                                           │
└────────────────────┬──────────────────────────────────────┘
                     │
                     │ depends on (via pip)
                     ↓
┌───────────────────────────────────────────────────────────┐
│                                                           │
│   claude-plans                                            │
│   Standard CC-compliant plan management                  │
│                                                           │
│   Provides:                                               │
│   • PlanStatus enum (draft, in_progress, approved,      │
│     completed, blocked)                                  │
│   • load_plans() function                               │
│   • claude-plans CLI (dump, status, schema)             │
│   • JSON Schema (source of truth)                       │
│                                                           │
└───────────────────────────────────────────────────────────┘
```

## Code Example

### ❌ WRONG - Don't do this:
```python
# DON'T duplicate the schema
class PlanStatus(Enum):
    DRAFT = "draft"
    COMPLETED = "completed"
    # ...

# DON'T shell out yourself
result = subprocess.run(["claude-plans", "dump", "--json"])
plans = json.loads(result.stdout)["plans"]
```

### ✅ RIGHT - Do this:
```python
# ← Import from claude-plans (dependency)
from claude_plans.models import PlanStatus
from claude_plans.loader import load_plans

# Use the library directly
plans = load_plans(plans_dir)

# Get valid statuses from the enum
valid_statuses = [s.value for s in PlanStatus]
```

## Installation Flow

When users install `claude-plan-tracer`:

```bash
$ pip install claude-plan-tracer
```

pip automatically installs `claude-plans` first (dependency):

```
Installing dependencies:
  - claude-plans>=0.1.0 ✓
Installing claude-plan-tracer ✓
```

## Why This Matters

**Single Source of Truth**: If `claude-plans` schema changes (e.g., new status added), `claude-plan-tracer` automatically gets it via the import. No sync needed.

**Clear Separation**:
- `claude-plans` = What CC defines (standard)
- `claude-plan-tracer` = How we analyze it (custom)

**No Duplication**: One schema, one enum, one loader. Changes propagate automatically.
