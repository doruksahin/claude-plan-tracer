# Schema-Driven Architecture

## ✅ Single Source of Truth

**claude-plans and claude-sessions are the SSOT.**
Types are **auto-generated** from their JSON schemas - zero manual duplication.

## How It Works

```
claude-plans schema  ──┐
                       ├──> codegen.py ──> generated/plans_types.py
claude-sessions schema ─┘                   generated/sessions_types.py
```

### 1. Fetch Schemas

```bash
python3 codegen.py
```

This runs:
- `claude-plans schema` → `generated/schemas/claude-plans.json`
- `claude-sessions schema` → `generated/schemas/claude-sessions.json`

### 2. Generate Types

Uses **datamodel-code-generator** to create Python dataclasses from JSON Schema:

```python
# Auto-generated from schema:
@dataclass
class PlanDict:
    filename: str
    title: str
    status: Status  # Enum from schema
    created_at: str
    modified_at: str
    path: str
    word_count: int
    ...
```

### 3. Import & Use

```python
from trace_plan_sessions_py import PlanDict, SessionDict

# These types match the upstream CLIs exactly
# No drift, no duplication
```

## Package Structure

```
trace_plan_sessions_py/
├── generated/                  # Auto-generated (DO NOT EDIT)
│   ├── plans_types.py          # ← claude-plans schema
│   ├── sessions_types.py       # ← claude-sessions schema
│   ├── schemas/                # JSON schemas (preserved)
│   └── README.md               # Regeneration instructions
├── models.py                   # Pipeline-specific types only
├── signals.py                  # Uses PlanDict from generated/
├── pipeline.py                 # Uses PlanDict from generated/
├── codegen.py                  # Schema → Python type generator
└── ...

~1000 lines total (including generated code)
```

## What's Generated vs Manual

### Generated (from schemas)
- `PlanDict` - Plan data structure
- `Status` - Plan status enum
- `SessionDict` - Live session data
- `OldSessionDict` - Archived session data
- `DumpMeta` - Dump metadata

### Manual (pipeline-specific)
- `SignalType` - Hit type enum
- `SessionHit` - A single signal occurrence
- `ClassificationRole` - Session role enum
- `Classification` - Classification result
- `TraceLog` - Markdown trace log
- `PlanOutput` - Final per-plan output

## Regenerating Types

When upstream schemas change:

```bash
cd scripts/trace_plan_sessions_py
python3 codegen.py
```

**That's it.** Types stay in sync automatically.

## Benefits

| Aspect | Manual Types | Schema-Driven |
|--------|-------------|---------------|
| **Duplication** | ❌ Copy types manually | ✅ Auto-generated from SSOT |
| **Drift** | ⚠️ Can diverge over time | ✅ Always in sync |
| **Maintenance** | ⚠️ Update in multiple places | ✅ Single command regenerates |
| **Correctness** | ⚠️ Human error | ✅ Programmatic guarantee |
| **Coupling** | ⚠️ Implicit | ✅ Explicit + managed |

## Comparison to TUI Approach

The Rust TUI does the same thing:

```
cli_contracts/schemas/*.json  →  Typify  →  crates/tui-models/src/generated.rs
```

This Python package follows the same pattern:

```
claude-plans schema  →  datamodel-codegen  →  generated/plans_types.py
```

**Same philosophy:** Schema as SSOT, programmatic type generation.

## Adding New Upstream Types

If `claude-plans` adds a new field to `PlanDict`:

1. ✅ Run `python3 codegen.py`
2. ✅ The new field appears in `generated/plans_types.py`
3. ✅ TypeScript/IDE autocomplete works immediately
4. ✅ No manual updates needed

## No Fallback Stubs

Previous version (`compat.py`) had fallback stubs if packages not installed.
**Removed** - this package is **explicitly coupled** to the upstream CLIs.

**That's fine.** The coupling is the point - they're the SSOT.

## Files

- **codegen.py** - Schema fetcher + type generator
- **generated/** - Auto-generated types (git-tracked for inspection)
- **models.py** - Only pipeline-specific types (no upstream duplication)

## Usage

```python
from trace_plan_sessions_py import PlanDict, TracePlansPipeline

# PlanDict comes from generated/ (SSOT)
# No manual type definitions anywhere
```

## Summary

✅ **SSOT**: claude-plans and claude-sessions schemas
✅ **Programmatic**: codegen.py auto-generates types
✅ **Zero duplication**: No manual type definitions
✅ **Explicit coupling**: Package depends on upstream CLIs (by design)
✅ **Same as TUI**: Matches Rust codebase's Typify approach
