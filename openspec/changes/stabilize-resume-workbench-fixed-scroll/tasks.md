## 1. Inspect Current Workbench

- [x] 1.1 Review current `ResumeStudio` selected-template markup in `frontend/src/main.jsx`.
- [x] 1.2 Identify global actions currently inside `resume-editor-console`.
- [x] 1.3 Review current workbench height, preview stage, right console, and textarea styles in `frontend/src/styles.css`.

## 2. Reorganize Workbench Controls

- [x] 2.1 Add a compact `resume-workbench-toolbar` above the two-column workbench.
- [x] 2.2 Move template identity and "更换模板" into the toolbar or a toolbar chip.
- [x] 2.3 Move target job selection into the toolbar.
- [x] 2.4 Move save, save version, update current version, AI suggestion, and export actions into toolbar action groups.
- [x] 2.5 Move cleanup/delete actions into a compact secondary/utility group outside the right editor body.
- [x] 2.6 Remove page title, page description, template summary block, and global action groups from the right editor column.
- [x] 2.7 Preserve existing event handlers and operation busy states.

## 3. Fix Height And Scroll Behavior

- [x] 3.1 Define a fixed selected-template workbench height variable for desktop layout.
- [x] 3.2 Apply the same fixed height to the left preview canvas and right editor column.
- [x] 3.3 Ensure A4 paper content does not define the preview canvas outer height.
- [x] 3.4 Make the preview stage scroll internally.
- [x] 3.5 Make the right active editor body scroll internally.
- [x] 3.6 Ensure switching sections does not change the left preview frame height.
- [x] 3.7 Ensure long editor content does not stretch the left preview frame.

## 4. Improve Editing Ergonomics

- [x] 4.1 Add textarea size classes or selectors for long-form resume fields.
- [x] 4.2 Increase description textarea height for projects, internships, work, and additional experience.
- [x] 4.3 Increase bullet/key-point textarea height for projects, internships, work, and additional experience.
- [x] 4.4 Increase skills textarea height for comfortable multi-line editing.
- [x] 4.5 Keep labels and fields horizontal; do not reintroduce squeezed vertical text.

## 5. Static Tests

- [x] 5.1 Add tests for the `resume-workbench-toolbar` structure.
- [x] 5.2 Add tests that global actions are no longer inside `resume-editor-console`.
- [x] 5.3 Add tests for fixed workbench height and independent scroll classes/styles.
- [x] 5.4 Add tests for larger long-form textarea classes/styles.
- [x] 5.5 Keep existing Resume Studio and template gallery tests passing.

## 6. Verification

- [x] 6.1 Run `backend/.venv/bin/pytest tests/test_frontend_static.py -q`.
- [x] 6.2 Run `cd frontend && npm run build`.
- [ ] 6.3 Capture/check a 1440px Resume Studio workbench view with a selected template.
- [ ] 6.4 Verify left preview frame height remains fixed, right editor matches it, both sides scroll internally, and no editor controls are hidden by global action clutter.
