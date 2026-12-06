# Browser usability baseline

Status: ready-for-agent

## Problem Statement

The browser UI exposes the app's features, but common workflows have gaps.
The root URL returns a JSON 404. Opening a report requires submitting the
control before the evaluation variant can be selected. Compare mode only
becomes visible after selecting a control, and changing modes takes the
operator through another URL. Empty selections and stale report URLs can leave
the operator without a clear next action. Backup status is accessible from
Configuration, but its only navigation link leads back there.

## Solution

Make every app-owned browser screen usable with plain navigation, controls,
and feedback. Operators should be able to enter at Home, find Reports,
Configuration, and Backup status, and move among them without relying on the
browser's Back button. Within a screen, related inputs should stay together,
and empty states and errors should give the operator a way to proceed.

## User Stories

1. As an operator, I want the root URL to open Home, so that I know where to start.
2. As an operator, I want Home to link to Reports and Configuration, so that I can find the two main workflows.
3. As an operator, I want a clear path back to Home from Reports, Configuration, and Backup status, so that I can change tasks from any screen.
4. As an operator, I want to find Backup status through Configuration and return to Configuration, so that I can check backups during routine work.
5. As an operator, I want to open Reports from a selected control in Configuration, so that I can continue with that control already selected.
6. As an operator, I want to open Configuration from a report for a control, so that I can inspect that control's definitions.
7. As an operator, I want to see both report modes when I first open Reports, so that I can choose the workflow I need.
8. As an operator, I want to choose a control and an evaluation variant in one form, so that I can open a report with one submission.
9. As an operator, I want to choose a control and both the Before and After evaluation variants in one form, so that I can open a comparison with one submission.
10. As an operator, I want a change of control to update the available evaluation variants without navigating, so that I can finish my selection in place.
11. As an operator, I want the previous evaluation variant selections cleared when I change controls, so that I can deliberately select variants for the new control.
12. As an operator, I want to keep my chosen control when switching report modes, so that I can move between reviewing and comparing reports without selecting it again.
13. As an operator, I want to reopen or share a submitted report URL, so that it restores the same control, mode, and evaluation variants.
14. As an operator, I want Reports to guide me to Configuration when there are no controls or the selected control has no evaluation variants, so that I know how to make a report possible.
15. As an operator, I want to correct selections from a stale report link on the report page, so that I can reach an available report.
16. As an operator, I want a valid evaluation variant with no evidence to be identified clearly, so that I can tell it apart from an unavailable evaluation variant.

## Implementation Decisions

- Home is a plain entry page at `/` with links to Reports and Configuration.
  Reports, Configuration, and Backup status offer a route back to Home.
  Keep the existing route between Configuration and Backup status and carry
  the selected control across Reports and Configuration where applicable.
- Reports exposes single and compare modes from the initial screen. Each mode
  has one report form. Changing the control updates the eligible evaluation
  variants in place and clears the previous selections. Switching modes
  preserves the chosen control.
- Use one GET submission to show the selected report or comparison. Preserve
  the existing query parameters and bookmark behavior. Continue validating
  that each evaluation variant belongs to the selected control on the server.
- Explain why submission is unavailable when the operator cannot make a valid
  selection. Offer a Configuration link when control or evaluation variant
  definitions are missing. Keep the report picker usable after invalid or stale
  selections. Continue to show the existing no-evidence result for a valid,
  unobserved evaluation variant.
- Follow ADR 0005. Keep the server-rendered pages and their existing report
  output. Use limited JavaScript for in-place selection updates.
- Use ordinary links, labeled form controls, and plain status messages.
  Apply the same navigation and recovery expectations to all app-owned
  browser screens.

## Testing Decisions

- Use the existing browser integration tests against the running FastAPI
  service and a disposable PostgreSQL database. Extend the existing live
  service and browser test patterns for Reports and Configuration.
- Verify public behavior by opening the root URL, following links through
  Reports, Configuration, and Backup status, and returning Home. Check
  that Reports and Configuration preserve the selected control as applicable.
- Use controls with different evaluation variants to exercise both report modes.
  Verify that choosing or changing a control leaves the page URL alone,
  refreshes the options, and clears prior selections. Verify that changing
  modes carries the current control, and that submitted URLs restore the
  expected selections and result after reopening.
- Cover no controls, a control without evaluation variants, a valid evaluation
  variant without evidence, and a stale link. Check that the page explains what
  happened and offers the appropriate action. Assert links, available options,
  URLs, status text, and results through the browser.

## Out of Scope

- A visual redesign, a new design system, or a frontend framework.
- Changes to the analytics calculations, evidence model, CLI, API contracts,
  or backup operations.
- Changes to generated API documentation.

## Further Notes

The browser screens in scope are Home, Reports in both modes, Configuration,
and Backup status. The root 404 and the two-submit report picker are examples
of the usability problem. The scope also covers related navigation, selection,
and recovery issues across those screens.

## Comments
