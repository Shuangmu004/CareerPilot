## 1. Test Coverage

- [x] 1.1 Add frontend static tests for immersive full-product tokens, dark shell class names, high-motion class names, reduced-motion support, and Resume paper white-surface exceptions.
- [x] 1.2 Run `backend/.venv/bin/pytest tests/test_frontend_static.py -q` and confirm the new tests fail before implementation.

## 2. Immersive Visual System

- [x] 2.1 Replace current editorial light/warm CSS tokens in `frontend/src/styles.css` with deep immersive desktop tokens for background, surfaces, text, borders, focus, accent, success, warning, danger, and shadows.
- [x] 2.2 Restyle shared shell components including sidebar, workspace, page headers, panels, buttons, inputs, selects, textareas, badges, notices, lists, rows, empty states, AI status strips, and settings cards.
- [x] 2.3 Add product-wide ambient effects such as controlled scanlines, sweep highlights, panel glow, and state pulses without covering readable content.
- [x] 2.4 Preserve visible keyboard focus states against all dark surfaces.

## 3. Page-Level Immersive Treatment

- [x] 3.1 Update Dashboard to keep the existing dynamic command center while matching the new full dark Career War Room visual system.
- [x] 3.2 Update Jobs page cards, match reports, rewrite plans, evidence lists, score cards, and JD analysis blocks to use immersive surfaces and high-motion state feedback.
- [x] 3.3 Update Strategy page reports, priority rows, prep packs, and AI run states to use immersive strategy-room styling and progress feedback.
- [x] 3.4 Update Evidence page workspace, candidate lists, usage records, and material forms to use immersive panels and selected/focused states.
- [x] 3.5 Update Applications page filters, rows, status summaries, and event history to use immersive pipeline styling.
- [x] 3.6 Update Settings page infrastructure and launch-readiness panels to use immersive monitoring-console styling.

## 4. Resume Studio Exception

- [x] 4.1 Apply immersive styling to Resume Studio editor panels, assist tabs, suggestions, versions, export records, and controls.
- [x] 4.2 Preserve `.paper`, `.paper aside`, `.paper main`, `.full-preview-paper .paper`, and PDF preview surfaces as white or print-like A4 content.
- [x] 4.3 Verify Resume Studio still contains A4 constraints: `width: 210mm`, `min-height: 297mm`, and `grid-template-columns: 66mm 1fr`.

## 5. Motion and Accessibility

- [x] 5.1 Ensure all new decorative or state animations use CSS transition/keyframes and no required new runtime dependency.
- [x] 5.2 Ensure no implementation uses `transform: scale`, matching existing static layout constraints.
- [x] 5.3 Ensure `@media (prefers-reduced-motion: reduce)` reduces animations and transitions while preserving visible states.
- [x] 5.4 Ensure animation effects do not obscure form fields, job descriptions, resume content, or AI output text.

## 6. Verification

- [x] 6.1 Run `backend/.venv/bin/pytest tests/test_frontend_static.py -q` and confirm all tests pass.
- [x] 6.2 Run `cd frontend && npm run build` and confirm Vite build passes.
- [x] 6.3 Start or reuse the local frontend and backend services.
- [x] 6.4 Capture a 1440px desktop screenshot of Dashboard and inspect for text overlap, unusable controls, or page-level horizontal overflow.
- [x] 6.5 Capture at least one additional 1440px desktop screenshot for a non-Dashboard workflow page, preferably Resume Studio or Jobs, and inspect that immersive styling is applied without breaking core content.
