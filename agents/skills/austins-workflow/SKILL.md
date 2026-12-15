---

name: austins-workflow
description: Route non-trivial software features, debugging, refactoring and frontend verification through the installed Context7 and Playwright capabilities. Do not trigger for tiny obvious edits or non-coding questions.

---

# Codex Workflow Router

1. Classify the task before editing:
    - ambiguous feature or architecture: clarify requirements before implementation;
    - approved substantial feature: implement the approved plan;
    - unexplained defect: reproduce the defect and verify its cause;
    - tiny obvious edit: proceed directly.

2. Inspect the relevant local code before proposing new abstractions.

3. When implementation depends on a current external API or framework:
    - query Context7 for the exact library and relevant version;
    - retrieve only documentation necessary for the current decision.

4. Keep implementation focused:
    - reuse before creating;
    - avoid speculative abstractions;
    - preserve validation, security, error handling and accessibility.

5. Use focused commands rather than repository-wide output where possible.

6. For user-visible web changes:
    - run the application;
    - use the Playwright CLI skill to verify affected flows;
    - inspect console errors and relevant failed requests;
    - capture evidence only when useful.

7. Before completion:
    - run focused tests and checks;
    - report what was verified and anything not verified.
