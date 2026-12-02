# Repository instructions

## Authority and current phase

This is a user-authorized clean rebuild of an enterprise ecommerce automation platform. The user requires specification-driven development (SDD), then test-driven development (TDD). Treat the Chinese specifications under `docs/` as the implementation input. Their current status is a draft baseline, not a statement of implemented capabilities.

The active milestone is M0. Complete and reconcile relevant requirements, contracts, acceptance criteria and architecture decisions before introducing corresponding business behavior. Do not silently mark drafts as user-approved. Unspecified platform credentials, business scale and production targets must remain explicit decisions rather than invented facts.

## Legacy material

`.legacy/pre-rebuild/` is an ignored, local recovery archive. Do not import, execute, modify, delete, commit, or republish its content without an explicit task requiring that action. Its tests are not acceptance evidence for the new implementation. Do not read or print secrets from the archive.

## Workflow

1. Link changes to a `REQ-*` entry and its acceptance conditions. Update the specification first when behavior changes.
2. Write behavior tests before business implementation. Observe a failure caused by the missing behavior, then implement, refactor and run relevant regression checks. Never claim TDD merely because final tests pass.
3. Keep requirements, API contracts, Agent protocol, workflow schema, examples and traceability consistent. Record consequential changes in an ADR.
4. No arbitrary Python, shell or JavaScript supplied through workflow definitions. No direct client/Agent database or broker access.
5. Enforce authenticated tenant boundaries, resource ownership, secret redaction, attempt-scoped leases and bounded retries. Never promise exactly-once effects on an external platform without a specific supported guarantee.
6. Do not add a UI before M3. Do not install dependencies or create infrastructure merely to make the repository look complete.
7. Report proposed targets, planned tests, executed checks and production acceptance separately.

## Team responsibilities

The user requested three collaborators: development, testing and review. Assign disjoint write scopes; have test/review roles independently check acceptance and risk. The primary agent owns integration and truthful status reporting. Business UAT still requires the authorized business owner.

## Scope preservation

Never remove `.git`, change Git identity, publish, send messages, or overwrite user configuration as part of a routine rebuild. Keep local secrets and recovery archives ignored. Do not create commits or infrastructure resources unless authorized.
