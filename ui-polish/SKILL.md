---
name: ui-polish
description: Use when asked to polish, tighten, critique, improve the look and feel of, or add motion/animation to an existing UI, screen or component, or when the user says "make this look better", "fix the layout", "polish this page" or "tune the animations".
---

# UI polish

Improve visual quality, responsiveness, accessibility, and motion through a **closed screenshot-critique loop** — never polishing blind. For installing browser/animation MCP servers, use `load-animation-mcps`.

## 1. Capture & extract existing tokens first (never redesign blind)

- Capture **desktop (`1440×900`) and mobile (`390×844`)** across populated (real-length text), empty, loading, error, and dark/light theme states using a browser/screenshot tool. Run the DOM-audit snippet in `references/visual-audit-checklist.md` to catch horizontal overflow, `<44px` tap targets, unsized images, and missing alt text.
- If no screenshot tool is available, state it clearly and ask the user for screenshots — do not invent visual feedback.
- **Extract the existing design language** (colors, fonts, spacing, radii) before changing anything. Only create a full `DESIGN.md` brief (`references/visual-audit-checklist.md`) for greenfield UI or an explicitly requested redesign.

## 2. Critique by severity

Rank concrete visual defects before editing:
- **Layout / breakage:** overflow, clipping, overlapping labels, CLS from unsized media.
- **Accessibility / usability:** contrast below WCAG AA (`4.5:1` text / `3:1` UI), missing keyboard focus rings, `<44px` touch targets, broken light/dark parity.
- **Hierarchy & rhythm:** crowded spacing, competing focal points, inconsistent type/radius scales.
- **Motion:** missing `prefers-reduced-motion` handling, jarring transitions, or decorative motion guiding nothing (`references/visual-audit-checklist.md`).

## 3. Change -> re-capture -> compare (max 3 rounds)

- Apply **one coherent batch of visual fixes** at a time. Keep changes **scoped to UI/styling/interaction** — do not rewrite data-fetching, API caching, or optimistic-update architecture unless explicitly asked.
- Re-capture the same viewports/states, compare before vs after side-by-side, verify keyboard navigation and build/tests.
- **Hard exit cap:** stop after **at most 3 capture-fix rounds**. Report what improved and any remaining minor items for user approval instead of tweaking forever.

## 4. Registries & motion contract

When adding components or motion, inspect licence/bundle size first (`tool-scout`) and check whether the project already has a library doing the job. Specify animations as a **numeric render contract** (duration, easing, distance, frame budget, `prefers-reduced-motion`) using `references/visual-audit-checklist.md`.

## Failure modes

- **Polishing blind:** editing CSS without looking at desktop and mobile renders.
- **Redesign in disguise:** replacing existing tokens/brand when asked only to polish.
- **Architecture creep:** rewriting state/API caching during a visual polish pass.
- **Infinite tweaking loop:** running past 3 rounds without checking in.
