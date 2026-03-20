# claude-plan-tracer

**Trace plan implementation across Claude Code sessions**

## Architecture

```
claude-plan-tracer          (this package - custom analysis)
       ↓ depends on
   claude-plans             (schema, types, loaders)
       ↓ calls
   claude-plans CLI         (JSON output)
```

**Key dependency:** This tool uses `claude-plans` as its foundation. It does NOT reimplement plan loading or schema definitions - it imports them directly from `claude_plans`.

## What it does

Scans session transcripts to detect:
- When plans were created (Write tool + filename match)
- When plans were implemented (Write tool targeting plan files)
- Which sessions reference which plans (filename/title matches)

Then classifies relationships and updates plan status via `claude-plans status`.

## Installation

```bash
pip install claude-plan-tracer
```

This automatically installs `claude-plans` as a dependency.

## Usage

```bash
# Basic usage
claude-plan-tracer run --sessions-dir ~/.claude/projects/my-project

# With output
claude-plan-tracer run \
  --sessions-dir ~/.claude/projects/my-project \
  --output trace-results.json

# See all options
claude-plan-tracer --help
```

## Design Philosophy

**Separation of concerns:**
- `claude-plans` = Standard plan management (follows CC conventions)
- `claude-plan-tracer` = Custom analysis/inference (opinionated heuristics)

This keeps `claude-plans` pure while allowing experimentation with different analysis approaches.

## How it works

1. **Index plans** - Uses `claude_plans.loader.load_plans()`
2. **Scan sessions** - Optimized pattern matching (no regex)
3. **Classify** - Heuristic rules for role detection
4. **Emit** - Status updates via `claude-plans status` CLI
5. **Trace** - Colocated `.trace.json` files with evidence

See [ARCHITECTURE.md](ARCHITECTURE.md) for detailed flow.
