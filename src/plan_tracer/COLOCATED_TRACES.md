# Colocated Trace Files

## Overview

The pipeline writes **colocated trace metadata** as `.trace.json` files next to each plan file, and adds a **reference** in the plan's YAML frontmatter. This provides evidence of where and how we determined a plan's implementation status.

**Design:**
- Trace data lives in separate `.trace.json` file (keeps plan clean)
- Plan frontmatter has reference fields pointing to the trace file
- Single source of truth - no duplication

## File Format

For each plan file `~/.claude/plans/2024-01-15-feature.md`, the pipeline:

1. **Creates trace JSON:**
   ```
   ~/.claude/plans/2024-01-15-feature.md.trace.json
   ```

2. **Updates plan frontmatter:**
   ```yaml
   ---
   project: /Users/doruk/projects/myapp
   created_by_session: abc-123
   trace_file: 2024-01-15-feature.md.trace.json
   trace_status: implemented
   trace_updated: 2026-03-21T01:30:00.123456
   ---
   ```

## JSON Schema

```json
{
  "plan_filename": "2024-01-15-feature.md",
  "title": "Add user authentication",
  "status": "implemented",
  "created_by": "session-abc-123",
  "implemented_by": ["session-def-456", "session-ghi-789"],
  "reviewed_by": [],
  "sessions": [
    {
      "session_id": "session-def-456",
      "role": "implementing",
      "signals": [
        {
          "signal_type": "write_tool",
          "line_no": 42,
          "snippet": "Write to ~/.claude/plans/2024-01-15-feature.md"
        },
        {
          "signal_type": "filename_match",
          "line_no": 15,
          "snippet": "Let me update 2024-01-15-feature.md with the implementation details"
        }
      ]
    }
  ]
}
```

## Fields

### Top Level

- **plan_filename**: The plan's filename
- **title**: Plan title from metadata
- **status**: `implemented`, `drafted`, or `orphaned`
- **created_by**: Session ID that created the plan
- **implemented_by**: List of session IDs that implemented the plan
- **reviewed_by**: List of session IDs that reviewed the plan

### Session Evidence

Each session includes:

- **session_id**: Unique session identifier
- **role**: Classification role (`creating`, `implementing`, `reviewing`, `incidental`)
- **signals**: List of evidence signals found in this session

### Signal Evidence

Each signal includes:

- **signal_type**: Type of signal (`write_tool`, `filename_match`, `title_match`, `first_prompt_inject`)
- **line_no**: Line number in session transcript where signal was found
- **snippet**: Text excerpt showing the evidence (up to 150 chars)

## Use Cases

### 1. Debugging Classification

If a plan is marked as implemented but you disagree:

```bash
cat ~/.claude/plans/plan-name.md.trace.json | jq '.sessions[] | select(.role == "implementing")'
```

Shows which sessions were classified as implementing and what evidence was found.

### 2. Finding Related Sessions

To find all sessions that touched a plan:

```bash
cat ~/.claude/plans/plan-name.md.trace.json | jq -r '.sessions[].session_id'
```

### 3. Audit Trail

The trace file provides a complete audit trail of:
- When the plan was created
- Which sessions implemented it
- What specific evidence was found (line numbers, snippets)

### 4. Plan Panel Integration

The TUI's Plans panel can read these trace files to show:
- Implementation status with evidence
- Links to implementing sessions
- Quick navigation to session transcripts at specific line numbers

## Example Queries

**Find all implemented plans:**
```bash
for f in ~/.claude/plans/*.trace.json; do
  jq -r 'select(.status == "implemented") | .plan_filename' "$f"
done
```

**Find plans implemented in specific session:**
```bash
for f in ~/.claude/plans/*.trace.json; do
  jq -r --arg sid "session-abc-123" \
    'select(.implemented_by | contains([$sid])) | .plan_filename' "$f"
done
```

**Show evidence for a plan:**
```bash
cat ~/.claude/plans/plan-name.md.trace.json | \
  jq '.sessions[] | {session: .session_id, role: .role, evidence: (.signals | length)}'
```

## Pipeline Integration

The trace files are written automatically during Phase 5 of the pipeline:

```python
from trace_plan_sessions_py import TracePlansPipeline
from pathlib import Path

pipeline = TracePlansPipeline(
    plans_dir=Path.home() / ".claude/plans",
    sessions_dir=Path("./sessions"),
)

# Trace files written to ~/.claude/plans/*.trace.json
output = pipeline.run(output_json=Path("output.json"))
```

## File Lifecycle

- **Created**: When pipeline runs successfully
- **Updated**: Each time pipeline runs (overwrites previous trace)
- **Deleted**: Manually by user (not managed by pipeline)

## Git Considerations

Add to `.gitignore` if you don't want to track trace metadata:

```gitignore
*.trace.json
```

Or commit them to track implementation history across the team.
