---
name: un-slop
description: Use when asked to rewrite, edit or humanize an existing draft, email, document, README or post so it reads clearly and sounds like a person rather than AI output, or when the user says "un-slop this", "make this sound human" or "tighten this draft".
---

# Un-slop

Strip AI-writing tells from **user-supplied drafts** while keeping every fact and the author's real voice intact.

- **Ethics gate:** edit for clarity and honesty — never rewrite solely to evade plagiarism/AI detectors or pass off unverified claims as first-hand work.
- **Boundaries:** `clear-response` shapes the *agent's own replies* (and covers plain controlled-language explanations). This skill edits *supplied drafts*.

## 1. Keep meaning, facts & voice anchor

- **Voice anchor:** when available, ask for or read 1–2 paragraphs of the author's own writing and match their sentence length, bluntness, and vocabulary. Never invent quirks, anecdotes, or fake "unpolished" details the author did not supply.
- **Refuse empty polish:** if the draft has no real substance, ask for the missing facts/numbers/opinion instead of sanding empty prose.

## 2. Cut structural AI tells

Scan against `references/ai-tells-catalog.md` (20 structural tells: negative parallelisms, em-dash addiction, `-ing` participle tack-ons, copula avoidance, rule-of-three padding, false profundity, puffery, bold-colon lists, redundant summary tails).

- Replace abstract buzzwords with concrete actors, verbs, and numbers already present in the draft.
- Vary sentence length naturally instead of sanding every line to the same cadence.
- For controlled plain-language rewrites aimed at non-native or technical readers, defer to the Explain rules in `clear-response`.

## 3. Hand back with a Fact-Diff check

- For high-stakes drafts (client emails, RFCs, announcements, policies), include a short **Fact-Diff Table** comparing every number, date, name, and commitment: `Original -> Edited` (confirming nothing dropped or drifted).
- Briefly note the biggest cuts made (e.g., removed 3 negative parallelisms, cut hollow closer) and flag any sentence where a real fact is still missing.

## Failure modes

- **Voice transplant:** turning a blunt engineer into a LinkedIn copywriter.
- **Hallucinated specificity:** inventing casual quirks or numbers to sound "human".
- **Quiet fact drift:** altering a deadline, metric, or commitment while tightening prose.
- **Over-correction:** flattening genuinely expressive phrasing that works.
