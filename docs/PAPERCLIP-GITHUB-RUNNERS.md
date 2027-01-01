# Paperclip — independent GitHub-first development

## Purpose

Paperclip agents must be able to run while the owner's MacBook Pro is off. The
Mac is optional for local QA, not a required GitHub credential broker. Agents
work from GitHub and are accountable for code, tests, branch, PR and CI, not
status-only ticket completion.

## Hosting decisions

| Workload | Preferred host | Notes |
| --- | --- | --- |
| Source, issues, branches, PRs, CI, build artifacts, static docs | GitHub | GitHub Actions minutes/storage and Pages use are subject to plan limits. |
| Short-lived Paperclip developer/test jobs | GitHub-hosted Actions when supported | Ephemeral runner; NOT an always-on service or a general-purpose continuously running agent host. |
| Public static documentation/demo where no backend is required | GitHub Pages | Never ship API credentials, production DB or secret-bearing frontend settings. |
| SiteScout authenticated web app, server-side API and preview deployment | Vercel | Needs request handlers and persistent database connection; GitHub Pages alone cannot serve the backend. |
| Production PostgreSQL | Existing connected Supabase project | Preserve data and RLS/grants; no new database required. |
| Always-on Paperclip coordinator and queued agent scheduler | Separately hosted, authorized runner | GitHub Actions alone is not an always-on coordinator. Verify free-tier uptime/quotas before choosing; do not presume or create paid services. |

## Two distinct halves of independence

1. **Code and PRs:** An authorized agent runner (independent of the Mac) clones
   current `main`, reads `AGENTS.md`, creates `paperclip/<agent>/<task>`,
   runs appropriate tests, commits, pushes, and invokes the trusted
   `paperclip-pr-publish.yml` workflow. The GitHub-hosted publisher
   validates the exact commit, base, issue and changed files and opens a PR.
   It cannot merge. A real PR URL and green required checks are mandatory.
2. **Agent runtime:** A GitHub workflow does not independently schedule a
   conversational coding agent. The coordinator and model/runtime need their
   own approved execution environment. A GitHub Actions `workflow_dispatch`
   job may be useful for bounded, authorized jobs; long-running agent loops
   must not abuse hosted-runner timeouts/quotas. Existing local Paperclip
   deployment remains until a replacement is demonstrated.

## Identity and permissions

- Use an installation-scoped GitHub App (preferred), or a short-lived,
  narrowly scoped token for the independent **agent runner**. It needs only
  the repository capabilities necessary to clone, push its namespaced
  branch and dispatch the workflow. Do not give an agent the production
  Supabase or Vercel credentials.
- The trusted GitHub publisher uses only the workflow-provided
  `GITHUB_TOKEN` with `contents:read`, `pull-requests:write`, and
  `issues:read`. Repository settings must explicitly allow Actions to
  create pull requests; if disabled, the workflow fails and reports the
  missing permission rather than bypassing policy.
- Privileged publisher code comes from `main`. It does not check out or
  execute code from the incoming branch. Never add `pull_request_target`
  to execute untrusted agent changes with write credentials.
- CI on the resulting PR uses read-only permissions and no production
  secrets. Human/peer approval and branch protections still apply.

## Agent execution contract

1. Start from the latest GitHub `main` commit and GitHub issue.
2. Implement multiple meaningful related deliverables in one isolated branch,
   including tests and current documentation.
3. Commit and push. Save the exact full 40-character head SHA.
4. Dispatch workflow **Paperclip agent PR publisher** on default branch
   with `branch`, `expected_sha`, and `issue`.
5. Record PR URL and CI status on the ticket. Any failed check returns the
   task to development; fix/re-push/revalidate the exact head. A local commit
   or a Paperclip comment is not complete.

The publisher intentionally declines to auto-publish a branch with
workflow/environment/credential files or more than 100 changed files;
those need independent manual review. No publication path grants merge
permissions.

## Activation and rollback

Before claiming independence, demonstrate a *genuine agent-authored* PR while
the Mac is disconnected, including actual agent work and passing CI.
Check Action permissions and a suitable cloud runner's availability, then
verify unattended restart, job limits, model license/usage and failure
recovery. No new subscription without approval. Once this is successful,
disable the obsolete Mac-side `sitescout_pr_dispatch.py` path. Preserve the
current production application and database during migration.

Tracking: GitHub issue #87. Older Paperclip MAD-892 was blocked with a
local-only regression script and did not constitute a PR.

## Organization-wide policy

This repository is an adopter, not the source of the policy. The canonical workflow, script, deployment placement and agent operating requirements live in [Mad Mallard repository standards](https://github.com/drakeg/madmallard-repository-standards/blob/main/PAPERCLIP_GITHUB_FIRST.md), tracked by [standards issue #18](https://github.com/drakeg/madmallard-repository-standards/issues/18). SiteScout's `paperclip-pr-publish.yml` is a thin caller of the central reusable GitHub Actions workflow. Other repositories should use the same caller pattern, adapting only local CI/QA tests. GitHub Pages is preferred for static sites; SiteScout's authenticated dynamic API continues on Vercel with its existing database. The external Paperclip runner must be independently deployed and verified before retiring local services.
