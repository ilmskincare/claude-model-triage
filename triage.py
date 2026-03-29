#!/usr/bin/env python3
"""
claude-model-triage — CLI tool to triage Claude tasks to the right model.

Usage:
    python3 triage.py "Create a package.json file"
    python3 triage.py "Design the complete AGI architecture"
    echo "Write a TikTok script for my campaign" | python3 triage.py
"""

import sys
import re

# Scoring rules: (pattern, model_weight, reason)
RULES = [
    # Strong Haiku signals
    (r'\b(create|write|generate)\b.*(file|json|config|yaml|toml|env)', 'haiku', 'File creation is deterministic'),
    (r'\b(search|grep|find|list|ls|glob)\b', 'haiku', 'Search operations are mechanical'),
    (r'\b(rename|move|copy|delete|format|lint|indent)\b', 'haiku', 'File operations need no reasoning'),
    (r'\b(run|execute|check)\b.*(test|jest|pytest|ci|build)', 'haiku', 'Test execution is mechanical'),
    (r'\b(install|npm|pip|brew)\b', 'haiku', 'Package management is deterministic'),
    (r'\b(git)\b.*(add|commit|push|status|log)', 'haiku', 'Git operations are mechanical'),
    (r'\b(review|read|check)\b.*(output|result|log|error)', 'haiku', 'Reading and reporting is mechanical'),
    (r'\b(scaffold|boilerplate|template)\b', 'haiku', 'Boilerplate generation is pattern-based'),

    # Strong Sonnet signals
    (r'\b(write|create|generate)\b.*(script|post|email|content|copy|caption|article)', 'sonnet', 'Content generation requires creativity'),
    (r'\b(debug|fix|diagnose|investigate)\b', 'sonnet', 'Debugging requires reasoning'),
    (r'\b(refactor|restructure|reorganise|reorganize)\b', 'sonnet', 'Refactoring requires judgment'),
    (r'\b(strategy|plan|roadmap|campaign)\b', 'sonnet', 'Planning requires contextual reasoning'),
    (r'\b(integrate|coordinate)\b.*(multiple|several|files|modules)', 'sonnet', 'Multi-file coordination needs reasoning'),
    (r'\b(explain|understand|analyse|analyze)\b', 'sonnet', 'Analysis requires reasoning'),
    (r'\b(test|tests)\b.*(write|create|design)', 'sonnet', 'Test design requires understanding intent'),

    # Strong Opus signals
    (r'\b(architecture|system design|design the)\b', 'opus', 'Architecture requires maximum reasoning'),
    (r'\b(legal|court|contract|dispute|liability)\b', 'opus', 'Legal analysis is high-stakes'),
    (r'\b(agi|autonomous|world.changing|breakthrough)\b', 'opus', 'Novel design problems need Opus'),
    (r'\b(nobody has|never been|first time|invent)\b', 'opus', 'Novel problems need maximum capability'),
    (r'\b(security|vulnerability|exploit|penetration)\b', 'opus', 'Security analysis is high-stakes'),
    (r'\b(complete|entire|full|whole)\b.*(system|platform|organisation)', 'opus', 'Full system design needs Opus'),
]

COST = {
    'haiku':  {'input': 0.80,  'output': 4.00,  'emoji': '🟢'},
    'sonnet': {'input': 3.00,  'output': 15.00, 'emoji': '🟡'},
    'opus':   {'input': 15.00, 'output': 75.00, 'emoji': '🔴'},
}

COMPLEXITY = {
    'haiku':  'mechanical',
    'sonnet': 'standard',
    'opus':   'heavy',
}


def triage(task: str) -> dict:
    task_lower = task.lower()
    scores = {'haiku': 0, 'sonnet': 0, 'opus': 0}
    reasons = []

    for pattern, model, reason in RULES:
        if re.search(pattern, task_lower):
            scores[model] += 1
            reasons.append(f'{model}: {reason}')

    # Determine winner
    if scores['opus'] > 0:
        recommended = 'opus'
    elif scores['sonnet'] > scores['haiku']:
        recommended = 'sonnet'
    elif scores['haiku'] > 0:
        recommended = 'haiku'
    else:
        # Default: estimate by length
        words = len(task.split())
        recommended = 'opus' if words > 30 else 'sonnet' if words > 10 else 'haiku'
        reasons.append(f'{recommended}: no strong signals, defaulting by task length')

    # Cost comparison vs Opus
    cost_ratio = COST['opus']['input'] / COST[recommended]['input']

    return {
        'task': task[:80] + ('...' if len(task) > 80 else ''),
        'recommended': recommended,
        'complexity': COMPLEXITY[recommended],
        'reasons': reasons[:3],
        'cost_ratio': round(cost_ratio, 1),
        'emoji': COST[recommended]['emoji'],
        'scores': scores,
    }


def format_result(result: dict) -> str:
    model = result['recommended'].upper()
    lines = [
        '',
        '🎯 Model Triage Result',
        '─' * 45,
        f'Task:       {result["task"]}',
        f'Complexity: {result["complexity"]}',
        f'Recommended: {result["emoji"]} {result["recommended"]}',
    ]

    if result['reasons']:
        lines.append(f'Reason:     {result["reasons"][0].split(": ", 1)[1]}')

    if result['cost_ratio'] > 1:
        lines.append(f'')
        lines.append(f'💰 Cost vs Opus: ~{result["cost_ratio"]}× cheaper')

    lines += [
        '',
        f'Run: /model {result["recommended"]}',
        '─' * 45,
        '',
    ]
    return '\n'.join(lines)


if __name__ == '__main__':
    if len(sys.argv) > 1:
        task = ' '.join(sys.argv[1:])
    elif not sys.stdin.isatty():
        task = sys.stdin.read().strip()
    else:
        print('Usage: python3 triage.py "your task description"')
        sys.exit(1)

    result = triage(task)
    print(format_result(result))
