## Context

The previous Resume Studio redesign moved toward a preview-first workbench, but the layout still reacts too much to content height. If the right side stretches, the left A4 preview can stretch with it; if the left A4 paper defines height, the right side can become visually short or attempt to match an oversized paper. The user wants the preview window itself to remain stable, with both sides using scroll when content exceeds the workbench height.

The right column also still contains page title, explanatory copy, save/export/AI/destructive actions, and template metadata. That makes the editing area noisy and leaves less space for actual form inputs.

## Goals / Non-Goals

**Goals:**

- Keep the selected-template Resume Studio workbench at a fixed desktop height.
- Keep the left live preview window height stable regardless of A4 paper length or right editor content.
- Keep the right editor column the same height as the left preview window.
- Allow both left preview and right editor to scroll internally.
- Move global actions into a compact toolbar outside the right editor body.
- Keep the right column focused on active-section visual editing.
- Make long-form resume textareas noticeably taller.
- Preserve all existing data and action behavior.

**Non-Goals:**

- No backend or API changes.
- No mobile redesign.
- No new resume renderer.
- No change to AI task behavior or generation logic.
- No full drag-and-drop resume builder.

## Decisions

### 1. Introduce a fixed workbench height contract

Define a workbench height variable such as `--resume-workbench-height: calc(100vh - <toolbar-and-page-padding>)`. The selected-template workbench core uses this height. The left preview canvas and right editor column both receive this same height.

The A4 paper must not define the preview canvas height. The preview canvas contains a scrollable stage, and the paper scrolls inside it.

Rationale: The user explicitly wants the preview length fixed, not stretched by the right side or paper content.

Alternative considered: Let CSS grid row height be determined by the taller child. That caused the recent regression where one side controlled the other side's height.

### 2. Use independent internal scrolling

The left preview region should have:

- fixed outer height
- preview toolbar/header
- scrollable paper stage
- centered paper inside the scroll stage

The right editor region should have:

- fixed outer height
- section tabs or compact context
- scrollable active editor body

Rationale: Resume editing and preview inspection are separate scroll contexts. Users should be able to scroll the resume preview without moving the editor, and scroll the editor without changing preview frame height.

Alternative considered: Page-level scrolling only. That makes users lose either preview or editing context.

### 3. Move global actions to a compact top toolbar

Create a slim Resume Studio toolbar above the two-column workbench. It should host:

- current template chip and "更换模板"
- target job selector
- primary actions: save, AI suggestion, export
- secondary actions: save version, update current version
- utility/destructive actions in a compact "更多" area or secondary group

The right editor body should not include page title, explanatory copy, template summary block, or the global action groups.

Rationale: The right side should be used for actual editing, not page-level command clutter.

Alternative considered: Keep actions at the top of the right console. That was visually heavy and made the editing panel shorter.

### 4. Keep the right editor focused on active-section editing

The right column should contain only:

- compact section tabs
- active section editor
- section-specific visibility/add/delete/reorder controls
- section status copy such as page count if still useful

Rationale: This makes the panel behave like an inspector/editor instead of a page header.

Alternative considered: Put all sections in the right column at once. That recreates the clutter and vertical-field problems.

### 5. Increase long-form input affordance

Textareas for description and bullet content should be larger by default:

- project and experience descriptions: at least about 120px
- bullet lists / key points: at least about 180px when space allows
- skills: larger than a one-line input, at least about 120px

Rationale: Writing resume content is long-form editing. Small textareas force scrolling inside tiny boxes and feel cramped.

Alternative considered: Keep generic textarea height. That does not match the user’s writing workflow.

## Risks / Trade-offs

- [Risk] A fixed workbench height can feel constrained on shorter screens. → Mitigation: use `calc(100vh - toolbar/padding)` and internal scrolling.
- [Risk] Moving actions to a toolbar can make the top feel crowded. → Mitigation: group primary, secondary, and utility actions, and keep destructive actions secondary.
- [Risk] Larger textareas reduce how much of the form is visible at once. → Mitigation: the right editor body scrolls independently.
- [Risk] Existing static tests may still assert the old right-console layout. → Mitigation: update tests to assert the fixed-height/internal-scroll contract.
