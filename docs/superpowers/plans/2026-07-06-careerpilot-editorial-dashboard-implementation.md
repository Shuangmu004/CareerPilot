# CareerPilot Editorial Dashboard Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Apply the confirmed Chinese design spec by turning Dashboard into an editorial career brief and updating the shared visual system.

**Architecture:** Keep the current single-file React structure. Add small deterministic Dashboard helper functions in `frontend/src/main.jsx`, update Dashboard markup, and restyle existing shared CSS classes in `frontend/src/styles.css`.

**Tech Stack:** React 19, Vite, plain CSS, Python pytest static frontend tests.

---

### Task 1: Lock Editorial Dashboard Behavior With Static Test

**Files:**
- Modify: `tests/test_frontend_static.py`

- [ ] **Step 1: Add the failing test**

Add a test that checks for the new Dashboard vocabulary, deterministic helper names, and editorial CSS tokens:

```python
def test_dashboard_uses_editorial_career_brief_design():
    source = (ROOT / "frontend" / "src" / "main.jsx").read_text(encoding="utf-8")
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")

    assert "今天该推进哪一个机会？" in source
    assert "职业简报" in source
    assert "优先信号" in source
    assert "顾问提示" in source
    assert "getDashboardBrief" in source
    assert "getAdvisorNote" in source
    assert "dashboard-brief" in css
    assert "priority-signal" in css
    assert "advisor-note" in css
    assert "--paper:" in css
    assert "--copper:" in css
    assert "--ink-deep:" in css
```

- [ ] **Step 2: Run the test and verify it fails**

Run: `backend/.venv/bin/pytest tests/test_frontend_static.py::test_dashboard_uses_editorial_career_brief_design -q`

Expected: FAIL because the new strings and CSS classes do not exist yet.

### Task 2: Implement Dashboard Career Brief

**Files:**
- Modify: `frontend/src/main.jsx`

- [ ] **Step 1: Add deterministic Dashboard helpers**

Add `getDashboardBrief` and `getAdvisorNote` near the `Dashboard` component. They must derive copy from existing `jobs`, `resumes`, `applications`, and `actionRequired` data only.

- [ ] **Step 2: Replace Dashboard markup**

Update `Dashboard` so it renders:

- `dashboard-brief` header with “职业简报” and “今天该推进哪一个机会？”
- `priority-signal` panel.
- Existing metric values using the updated `Metric` component.
- `advisor-note` panel.
- Existing next actions, recent jobs, pipeline totals, and follow-ups in the new layout.

- [ ] **Step 3: Run the focused test**

Run: `backend/.venv/bin/pytest tests/test_frontend_static.py::test_dashboard_uses_editorial_career_brief_design -q`

Expected: still FAIL until CSS is implemented, but source assertions should be satisfied.

### Task 3: Apply Editorial Visual System

**Files:**
- Modify: `frontend/src/styles.css`

- [ ] **Step 1: Update CSS tokens**

Add editorial tokens including `--paper`, `--copper`, and `--ink-deep`, then map existing shared tokens to the new visual system.

- [ ] **Step 2: Style shared UI**

Update sidebar, buttons, page headers, panels, metrics, badges, lists, forms, notices, and focus states to match the editorial design.

- [ ] **Step 3: Style Dashboard-specific layout**

Add styles for `dashboard-brief`, `brief-title`, `dashboard-command`, `dashboard-focus-grid`, `priority-signal`, `advisor-note`, and responsive-safe grid behavior without introducing `@media (max-width`.

- [ ] **Step 4: Run the focused test**

Run: `backend/.venv/bin/pytest tests/test_frontend_static.py::test_dashboard_uses_editorial_career_brief_design -q`

Expected: PASS.

### Task 4: Full Desktop Verification

**Files:**
- Read/verify: `frontend/src/main.jsx`
- Read/verify: `frontend/src/styles.css`

- [ ] **Step 1: Run frontend static tests**

Run: `backend/.venv/bin/pytest tests/test_frontend_static.py -q`

Expected: PASS.

- [ ] **Step 2: Run frontend build**

Run: `cd frontend && npm run build`

Expected: PASS with Vite build output.

- [ ] **Step 3: Review for desktop horizontal-scroll regressions**

Confirm CSS still does not contain `@media (max-width`, page-level min-width tokens, or app-shell min-width rules. Do a desktop browser screenshot check around 1440px wide.
