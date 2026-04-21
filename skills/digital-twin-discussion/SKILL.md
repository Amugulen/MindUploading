---
name: digital-twin-discussion
description: Use when an AI should review this project's digital twin strategy, challenge the product direction, compare alternative approaches, or propose a new MVP. Read the project strategy file first, then append a structured discussion record to the shared discussion log without overwriting earlier entries.
---

# Digital Twin Discussion

## Overview

Use this skill when discussing the project's core direction, not when doing routine coding work.

The goal is to help multiple AI systems produce comparable, cumulative discussion records about the same product question:

- Is the project direction valid
- What does "like the user" actually mean
- Whether passive data collection is a dead end
- What a realistic MVP should be
- What should be cut, kept, or reframed

## Required Reading Order

Read files in this order before answering:

1. `DIGITAL_TWIN_STRATEGY.md`
2. `PLAN.md`

Only read additional files if the user explicitly asks for implementation-level discussion.

Examples of optional follow-up files:

- `README.md`
- `main.py`
- `gui.py`

## What To Focus On

Prioritize these questions:

1. Is the project's real goal "digital twin" or something narrower
2. What parts of the original direction are invalid or misleading
3. What parts of the new strategy are strong
4. What assumptions are still weak
5. What MVP would actually prove value

Do not get stuck on only one subproblem such as WeChat import.

## Output Rules

After reading, write your result to:

- `AI_DISCUSSION_LOG.md`

Rules:

- Append a new entry at the end
- Do not overwrite prior entries
- Do not rewrite the whole file
- Keep each entry self-contained
- If you disagree with prior entries, state the disagreement explicitly

## Entry Template

Use this exact structure for each new entry:

```markdown
## Entry

- Date: YYYY-MM-DD
- AI: <model or platform name>
- Topic: <short topic>

### Core Judgment

<2-6 sentences>

### What I Agree With

- ...
- ...

### What I Disagree With

- ...
- ...

### Weakest Assumption

<short paragraph>

### Best Next Step

<short paragraph>

### Suggested Questions For The Next AI

1. ...
2. ...
3. ...
```

## Good Discussion Behavior

Do:

- Challenge hidden assumptions
- Separate product truth from implementation frustration
- Distinguish "not possible today" from "not a good product"
- Make tradeoffs explicit
- Leave useful questions for the next AI

Do not:

- Only restate the strategy file
- Only argue from one platform's constraints
- Treat passive data collection as automatically equal to personality modeling
- Delete or compress earlier AI entries

## If Asked To Revise The Strategy

If the user asks for a revised strategy after discussion:

1. Read the existing log first
2. Identify repeated points of agreement across multiple AI entries
3. Revise `DIGITAL_TWIN_STRATEGY.md` only after summarizing those repeated patterns

## Example Trigger Prompts

This skill should be used for prompts like:

- "Read the strategy and tell me whether this project still makes sense"
- "Challenge this digital twin direction"
- "Given the strategy file, propose a better MVP"
- "Compare this product direction to a memory assistant instead of a digital twin"
- "Append your opinion to the discussion log"
