# Releases and Versioning

Use [Semantic Versioning](https://semver.org/) for published releases and maintain CHANGELOG.md.

- **Patch** `x.y.Z`: backward-compatible bug, documentation, dependency security or accessibility fixes.
- **Minor** `x.Y.0`: backward-compatible capabilities, such as a new builder adapter, audit or dashboard feature.
- **Major** `X.0.0`: incompatible API/schema/configuration or user-facing workflow changes requiring migration.
- Before 1.0, breaking changes may occur in minor releases, but must be called out explicitly.
- Prerelease tags: `v0.1.0-alpha.1`, `v0.1.0-beta.1`, `v0.1.0-rc.1`.

## Release triggers
Release when a meaningful tested increment is ready, not automatically after every PR. Target a minor release at the end of a completed sprint when user-facing functionality warrants it; patch promptly for fixes. Major only for documented incompatible changes.

## Release checklist
1. Scope and acceptance criteria complete; CI and security scans green.
2. Review dependencies, licensing and generated artifacts; confirm no secrets.
3. Update CHANGELOG and migration instructions; confirm rollback path.
4. Build immutable artifact, tag reviewed main commit, publish GitHub release with notes.
5. Verify Compose deployment and smoke tests; document known limitations.

No release is implied by a merge. Sprint 0 scaffold is unreleased until checks are complete.

## Commercial readiness
Demo: **Pass**; core workflows: **Partial**; deployment/onboarding, pricing, support: **Unknown**. This is an offline dashboard/report tool; no sales activation implied.

### Unreleased — SS-074 security hardening
- Restored required out-of-band first-owner authorization, preventing an unauthenticated visitor from claiming a newly created or pending hosted Owner account.
- Superseded by SS-076: first Owner initialization uses private administrator credential prompts, with no extra setup authorization code. Public bootstrap remains closed.
- Added regression coverage and updated Docker configuration. Live deployment verification remains required.

### Unreleased — SS-075 homepage / account experience
- Restore the small Sign in navigation action and collapsed Account access panel; remove full-size login form from primary analysis section.
- Show invalid-login and service-configuration errors in an accessible live status region; reveal login panel when a scan needs authentication.
- Preserve SS-074 protected initial-owner bootstrap and database role checks; no backend credential changes.

### Unreleased — SS-076 initial administrator onboarding
- Provisioned the first Owner through the authorized server-side database path; public first-account claiming is denied.
- Removed the secondary setup authorization control and variable. Added a private first-owner CLI that requests only username and password, and an authenticated password-change workflow that invalidates old sessions.
- Retained database-backed role delegation, atomic initialization and existing records. Frontend/backend and hosted verification required before claiming full rollout.

### Unreleased — SS-077 first-visit administrator onboarding
- New installations present a first-visit web form for the user's selected administrator username and password, including confirmation. First successful account receives Owner privileges and signs in automatically. No temporary code, generated account, default credentials or manual CLI step.
- Restore server-backed guarded setup API, retain one-time transactional close and ensure repeated attempts fail. Browser and backend regression tests cover first-visit behavior.
- Existing production database records are not automatically modified by deployment; any explicitly unwanted auto-created account must be individually reviewed before reset.
