---
name: openspec-builder
description: "Use when planning or implementing a feature in this repository. Guides feature brainstorming, writing and registering a specification, showing frontend mockups, getting approval, implementation with tests, and checking the result against the specification."
---

# OpenSpec Builder

Use this workflow for each feature. Keep the language simple and direct. Track the stages as one checklist in the task when possible. Do not skip a stage because the feature seems small. For a small feature, keep each stage short.

## 1. Brainstorm

- Ask focused questions about the goal, users, expected behavior, and limits.
- Check the relevant code and existing tests before suggesting a design.
- Summarize the problem and proposed behavior. Point out open questions and assumptions.
- Do not write implementation code yet.

## 2. Register the specification

- Create a feature folder under `specs/` named `<ID>_<feature-name>`, using a five-digit ID and a short lowercase kebab-case feature name.
- Assign the next sequential ID after the highest existing specification ID, zero-padded to five digits. Do not reuse IDs.
- Copy `specs/TEMPLATE.md` to `specs/<ID>_<feature-name>/spec.md` and fill it in.
- Include the goal, scope, user-visible behavior, acceptance criteria, edge cases, and a test plan.
- Link to relevant source files and tests. Do not copy implementation details into the spec when they can change in code.
- Treat code as the source of truth for exact technical details, including enum members, constants, routes, and data shapes. Refer to the relevant code location instead of repeating its values in the spec.
- Mark the specification as awaiting approval. Do not start implementation.

## 3. Show a frontend mockup when needed

- If the feature changes a screen or user interaction, create a viewable mockup in the feature folder before asking for specification approval.
- Use the existing frontend stack and design conventions when available. If there is no frontend yet, use a simple self-contained HTML mockup or another format the user can view.
- Cover the important screen states and interactions, including empty, loading, and error states when they apply.
- Link the mockup from the specification. Do not treat a written description alone as a mockup.

## 4. Get approval

- Present the specification and mockup, if needed, in a short review summary.
- Ask the user to approve the specification or request changes.
- Wait for clear approval before implementation. Update the specification after requested changes and ask again.
- Set the specification status to `Approved` after the user approves it.

## 5. Implement and test

- Implement only the approved scope. If new information changes the behavior or scope, update the specification and get approval for the change first.
- Add or update focused tests for the changed behavior.
- Add or update an integration test that checks the feature through its relevant application boundary. Do not replace it with only unit tests.
- Run the focused tests and the available integration test. Report any test that could not be run and why.

## 6. Review against the specification

- Compare the implementation and test results with every acceptance criterion.
- Check that the mockup matches the delivered frontend behavior when there is a UI change.
- Fix gaps that are inside the approved scope. If a gap needs a scope change, ask for approval first.
- Update the specification checklist to show what was implemented and verified. Do not mark an item complete without evidence from code or a test.
- Set the specification status to `Completed` only after the review passes. Keep it open if any approved requirement is not met.
- Summarize the result, tests run, and any remaining gaps.

## Checklist

Use this checklist in the task and keep it current:

- [ ] Brainstorm and confirm the goal
- [ ] Register the specification under `specs/`
- [ ] Create and show a mockup, if the feature changes the frontend
- [ ] Get explicit specification approval
- [ ] Implement the approved behavior
- [ ] Add and run focused tests and an integration test
- [ ] Review the implementation against the specification