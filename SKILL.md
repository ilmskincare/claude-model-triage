# Claude Model Triage

Automatically analyse the current task and recommend the right Claude model — protecting your token budget without sacrificing quality.

## Why This Exists

Claude Code users with token budgets waste money running Haiku-level tasks on Opus, and waste time running complex tasks on Haiku. This skill triages every task and tells you which model to use — or switches automatically.

**Rough cost comparison (per million tokens, as of 2026):**
- Haiku: ~$0.80 input / $4 output — use for mechanical work
- Sonnet: ~$3 input / $15 output — use for reasoning and content
- Opus: ~$15 input / $75 output — use only when you really need it

A session that runs everything on Opus costs ~19× more than one triaged correctly.

## When to Use

- You have a monthly token budget and don't want to blow it
- You're running many subagents (each one costs tokens)
- You want the fastest response for simple tasks
- You're setting up autonomous agents that run without supervision

## How It Works

The skill analyses your task description against a scoring rubric:

| Signal | Points | Example |
|--------|--------|---------|
| File creation / boilerplate | +haiku | "Create package.json" |
| Search / grep / list | +haiku | "Find all .ts files" |
| Simple edit, rename, format | +haiku | "Fix the indentation" |
| Code review (reading only) | +haiku | "Check if tests pass" |
| Multi-file coordination | +sonnet | "Refactor auth across 3 files" |
| Content generation | +sonnet | "Write campaign post for Facebook" |
| Strategic planning | +sonnet | "Design the agent architecture" |
| Debugging complex issues | +sonnet | "Why does this crash at runtime?" |
| Architecture decisions | +opus | "Design the full Nikki World system" |
| Novel problem solving | +opus | "Build something nobody has built" |
| Legal / sensitive analysis | +opus | "Review this court document" |

## Usage

When invoked, this skill will:

1. Read the task description
2. Score it against the rubric above
3. Announce the recommended model with reasoning
4. Show the estimated token cost difference vs running on Opus
5. Offer to switch automatically with `/model <recommended>`

## Quick Reference

```
Task type                  → Model
─────────────────────────────────────
File ops, search, format   → haiku
Reviews, testing, CI       → haiku
Content, code, debugging   → sonnet
Architecture, strategy     → sonnet
Novel design, legal, AGI   → opus
```

## Integration with Subagents

When dispatching Agent tool calls, pass the `model` parameter:

```typescript
// Mechanical task → haiku
Agent({ model: "haiku", prompt: "Create the config file..." })

// Strategy task → sonnet
Agent({ model: "sonnet", prompt: "Design the campaign strategy..." })
```

## Skill Instructions

When this skill is invoked:

1. Ask the user to describe their task (or read it from context)
2. Score the task using the rubric above
3. Output this block:

```
🎯 Model Triage Result
─────────────────────────────────────
Task: [one-line summary]
Complexity: [mechanical / standard / heavy]
Recommended: [haiku / sonnet / opus]
Reason: [one sentence]

💰 Cost vs Opus: ~[X]× cheaper
⚡ Speed: [faster / same / slower]

Run: /model [haiku|sonnet|opus]
─────────────────────────────────────
```

4. If the user says "yes", "do it", or "switch" — output the `/model` command for them to run
5. If the user has set a budget (e.g. £200/month), track estimated spend and warn at 80% of budget

## Budget Tracking (Optional)

If the user sets a monthly budget:
- Estimate tokens per task (use token-budget-advisor heuristics: prose × 1.3, code chars / 4)
- Track cumulative session spend
- Warn at 80% of monthly budget
- Suggest dropping to Haiku for remaining tasks when near limit

## Examples

**User:** "Create the package.json for my new project"
→ Haiku. Mechanical file creation. ~19× cheaper than Opus.

**User:** "Write a TikTok script for Nikki's election campaign"
→ Sonnet. Content generation requires creativity and context. ~5× cheaper than Opus.

**User:** "Design the complete architecture for a multi-agent AGI system"
→ Opus. Novel design requiring maximum reasoning. Worth the cost.

**User:** "Run all the tests and tell me what fails"
→ Haiku. Reading output and reporting is mechanical.

## Source

Built by Nikki Lloyd + Jason (Claude AI) — Nikki World project.
Open source under MIT licence.
GitHub: https://github.com/ilmskincare/claude-model-triage
