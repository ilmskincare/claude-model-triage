# claude-model-triage 🎯

> Stop burning tokens on the wrong model. Automatically triage every Claude Code task to the right model — Haiku, Sonnet, or Opus.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-Skill-blueviolet)](https://claude.ai/code)

## The Problem

Claude Code users with token budgets are burning money running Haiku-level tasks on Opus. Running everything on Opus costs up to **19× more** than a properly triaged session.

But switching models manually is friction — you forget, you're in flow, you don't want to think about it.

**This skill thinks about it for you.**

## What It Does

Analyses your task → scores complexity → recommends the cheapest model that can handle it → optionally switches automatically.

```
🎯 Model Triage Result
─────────────────────────────────────
Task: Create package.json for new project
Complexity: mechanical
Recommended: haiku
Reason: File creation is deterministic — no reasoning needed
💰 Cost vs Opus: ~19× cheaper
⚡ Speed: faster
Run: /model haiku
─────────────────────────────────────
```

## Model Guide

| Model | Use for | Rough cost |
|-------|---------|------------|
| **Haiku** | File ops, search, format, reviews, CI | ~$0.80/M tokens |
| **Sonnet** | Content, code, debugging, strategy | ~$3/M tokens |
| **Opus** | Architecture, legal, novel design | ~$15/M tokens |

## Installation

### Option 1 — Via Claude Code skills directory

```bash
mkdir -p ~/.claude/skills/claude-model-triage
curl -o ~/.claude/skills/claude-model-triage/SKILL.md \
  https://raw.githubusercontent.com/ilmskincare/claude-model-triage/main/SKILL.md
```

### Option 2 — Clone

```bash
git clone https://github.com/ilmskincare/claude-model-triage.git
cp -r claude-model-triage/. ~/.claude/skills/claude-model-triage/
```

## Usage

In Claude Code, simply invoke:

```
/claude-model-triage
```

Or describe your task and ask:

```
"Should I use Haiku or Sonnet for this?"
```

### Subagent Integration

When dispatching subagents, pass the `model` parameter:

```typescript
// Mechanical → haiku (file creation, search, review)
Agent({ model: "haiku", prompt: "Create the config file..." })

// Standard → sonnet (content, code, debugging)
Agent({ model: "sonnet", prompt: "Write the campaign strategy..." })
```

## Triage Rules

| Task Signal | Recommended Model |
|-------------|------------------|
| File creation, boilerplate | Haiku |
| Search, grep, list files | Haiku |
| Simple edits, rename, format | Haiku |
| Code review (reading output) | Haiku |
| Run tests, check CI | Haiku |
| Multi-file refactoring | Sonnet |
| Content / copy generation | Sonnet |
| Debugging complex issues | Sonnet |
| Strategic planning | Sonnet |
| System architecture design | Opus |
| Legal / sensitive analysis | Opus |
| Novel problem solving | Opus |

## Budget Tracking

Set a monthly budget and the skill warns you at 80%:

```
⚠️  Budget alert: ~£160 of £200 used this month.
    Recommend switching to Haiku for remaining tasks.
```

## Why This Matters

Millions of Claude Code users pay for tokens. Nobody wants to think about model selection mid-flow. This skill removes that friction.

**Built by:** Nikki Lloyd + Jason (Claude AI) — [Nikki World](https://github.com/ilmskincare)

**Inspired by:** The very real pain of watching an Opus session eat a monthly token budget in an afternoon.

## Contributing

PRs welcome. Especially interested in:
- Better complexity scoring heuristics
- Integration with Claude Code's native token tracking
- Auto-switch hooks (switch without user confirming)
- Per-project budget profiles

## Licence

MIT — use it, fork it, improve it.
