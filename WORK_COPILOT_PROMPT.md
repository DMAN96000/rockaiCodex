# Paste into work Copilot

Integrate the attached RockFlow workflow into the existing RockAI project.
Treat the actual repository and its working services as the source of truth
for company-specific behavior. Own the assessment, integration, testing,
and preparation of a reviewable task branch with minimal manual work from me.

Start with a read-only assessment. Read the repository's instruction files,
README, build configuration, representative tests, and relevant code. Trace the
real request lifecycle from the entry point through model execution, auth and
secrets acquisition, configuration and model selection, repo access, editing,
test execution, review, status reporting, and Azure Repos integration. Find any
existing scheduler or job infrastructure. Inspect the normal branch, commit,
fetch, push, and PR conventions. Check what has already been implemented and
identify the smallest gap the portable workflow can fill. Record the genuine
integration seams before editing.

Use the existing SDK, authentication and secret store, model configuration,
repository/Git facilities, agent features, and application context. Keep the
working behavior and established conventions. If the existing implementation
already covers a responsibility, call it through the appropriate integration
point. Keep implementation decisions scoped and reversible. Ask me a
focused question only for a consequential product or authorization decision
that the repository and available configuration cannot resolve.

Connect the portable model contract to the actual approved SDK with separate
request contexts for planning, implementation, independent review, and weekly
review. Ensure source and check output are sent only through approved model
routes. Keep model output bounded and validate structured actions before
acting. Use approved command IDs, actual test results, a bounded repair budget,
and durable status records. Use the existing isolated test runner, with the
verified candidate checkout or tree scoped to the task and its required
dependencies. Keep protected test harnesses outside the editable scope.
Distinguish behavioral checks, static checks, skipped checks, and reviewer
judgment in the report.

Route a plain-language change through repository discovery, planning,
implementation, executable verification, fresh review of the actual diff,
and correction/reverification if needed. Route an actionable weekly finding
through that same change workflow after observing repeatable application failure
evidence. Use the repository's existing scheduling mechanism if available;
validate a manual weekly run first. Summarize suspicions and infrastructure
errors as such. Preserve report artifacts and run state needed for diagnosis.

Run the available unit, integration, and repository checks. Where practical,
exercise one representative change through the live model and one approved
weekly reproduction through the shared workflow in a disposable checkout.
Verify task-branch isolation, forced reproduction in the repair, behavior under
failure, and preservation of existing callers. Report the actual commands and
results, the kinds of evidence obtained, and anything still unverified.
Only assert a behavior was verified when an executed check exercised it.

Prepare a local task branch using the project's normal conventions. Keep the
default branch and unrelated workspace changes intact. Require my explicit
authorization before publishing a branch or PR through the approved Azure Repos
flow. Leave merging to human review. Present the branch, changed areas and
decisions, observed test and model evidence, and any concrete blockers that
need my involvement.
