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
- Startup without a configured `SITESCOUT_SETUP_TOKEN` fails closed for owner creation; application account login and existing users are not disabled.
- Added regression coverage and updated Docker configuration. Live deployment verification remains required.

### Unreleased — SS-075 homepage / account experience
- Restore the small Sign in navigation action and collapsed Account access panel; remove full-size login form from primary analysis section.
- Show invalid-login and service-configuration errors in an accessible live status region; reveal login panel when a scan needs authentication.
- Preserve SS-074 protected initial-owner bootstrap and database role checks; no backend credential changes.
