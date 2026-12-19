# Visual audit checklist, DOM probes & motion contract

## 1. Standard capture viewports & states

- **Viewports:** Desktop `1440×900`, Mobile `390×844` (plus tablet `768×1024` if layout shifts there).
- **States:** populated (with realistic long text), empty, loading, error, and dark/light theme if supported.

## 2. Runnable browser DOM-audit snippet

Paste into your browser tool's JS evaluator / Playwright `page.evaluate(...)` to catch defects screenshots miss:

```js
(() => {
  const overflowX = document.documentElement.scrollWidth > window.innerWidth;
  const smallTargets = [...document.querySelectorAll('a,button,input,select,[role="button"]')]
    .filter(el => {
      const r = el.getBoundingClientRect();
      return r.width > 0 && r.height > 0 && (r.width < 44 || r.height < 44);
    })
    .map(el => ({ tag: el.tagName, text: (el.innerText || el.ariaLabel || '').slice(0, 30), w: Math.round(el.getBoundingClientRect().width), h: Math.round(el.getBoundingClientRect().height) }));
  const unsizedImgs = [...document.querySelectorAll('img')]
    .filter(img => !img.hasAttribute('width') && !img.style.aspectRatio && !img.style.height)
    .map(img => img.src);
  const missingAlt = [...document.querySelectorAll('img')].filter(img => !img.hasAttribute('alt')).length;
  return { overflowX, smallTargetCount: smallTargets.length, sampleSmallTargets: smallTargets.slice(0, 8), unsizedImgsCount: unsizedImgs.length, missingAlt };
})();
```

## 3. Minimal `DESIGN.md` skeleton (greenfield or redesign only)

```markdown
# Design tokens
- Palette: bg / surface / text / muted / accent / danger (WCAG AA >= 4.5:1 text, >= 3:1 UI)
- Type scale: display / h1 / h2 / body / small (max 2 font families)
- Spacing scale: 4 / 8 / 12 / 16 / 24 / 32 / 48
- Radii & borders:
- Motion: durations (120–240ms UI), easing, `prefers-reduced-motion` fallback
```

## 4. Motion libraries, scroll-frame recipe & numeric render contract

*(Relocated from `load-animation-mcps` so animation guidance triggers when polishing UI.)*

- **Libraries (vet with `tool-scout` before adding):**
  - **GSAP** — timeline & scroll-driven animation.
  - **Motion** (Motion.dev) — declarative animation for React-style trees.
  - **Anime.js** — lightweight imperative animation.
  - **Lenis** — smooth scrolling (use sparingly; always honour `prefers-reduced-motion`).
- **Scroll-frame recipe:** capture/generate start and end frames, render in-between as video or a frame sequence, scrub playback from scroll position, and **budget frame count & file weight upfront** (megabytes on mobile is a defect).
- **Numeric render contract:** specify animation as verifiable numbers — duration (ms), easing curve, travel distance (px), frame budget, and per-frame invariants (no overlap, text readable, zero CLS). Verify with screenshots/recordings, not feelings. Motion that guides nothing gets cut.
