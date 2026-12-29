# Sprint Plan

Cadence: 2-week planning cycles (targets, not deadlines). Each sprint has planning, scoped issues, demo, retrospective, and a recorded carryover decision. Update this document as work evolves.

| Sprint | Goal | Exit criteria | Status |
|---|---|---|---|
| 0 | Repository and engineering foundation | Docs, Compose, status API, CI tests, release policy | In progress |
| 1 | Existing-site functional inventory | Authorized URL/fixture capture; navigation, forms, content inventory; structured JSON and tests | In progress (offline inventory, report import/export, QA review working; live journey QA pending) |
| 2 | Free builder evaluation | Benchmark Open Lovable, OpenPage, Onlook, local coding agent; license/cost matrix; decision record | In progress (license/service prerequisite screening; benchmarks not run) |
| 3 | Design generation | Three differentiated design directions; brand tokens; responsive concept previews | Planned |
| 4 | Working site generation | Generate Astro/React pages and functional form workflows; reproducible builds | Planned |
| 5 | QA and visual refinement | Playwright screenshots, accessibility/performance checks, repair loop, approval gate | Planned |
| 6 | Prospect discovery and audits | Permitted data sources, dedupe, scoring, evidence-based reports | Planned |
| 7 | Sales previews and CRM | Private previews, human-approved outreach, suppression list, audit trail | Planned |
| 8 | Paid handoff and operations | Customer approval, deployment checklist, backups, maintenance workflows | Planned |

## Sprint ceremony
Planning: prioritize by impact/risk and capacity. Daily: update blockers and work in progress. Review: demonstrate tested functionality. Retrospective: record improvements. Carry incomplete issues forward explicitly.

## Definition of ready
Clear user outcome, dependencies, testable acceptance criteria, security/license considerations, and estimate.

## Definition of done
Code reviewed, CI green, tests pass, docs and release notes updated, no unreviewed paid dependencies or outbound communications.

## Sprint 0 deployment recovery
SS-014: restore the Vercel homepage, add a serverless health route, and retain Docker dashboard parity. Exit requires green unit tests, container smoke tests, and a verified Vercel deployment URL. No AI generation capability is implied by this milestone.

## Sprint 1 increment
SS-015 provides a usable browser workflow for the existing offline parsers, sharing a size-limited POST API across Vercel and Docker. Next: human-readable findings, test fixtures in the UI, and authorized capture via a separately secured worker.

SS-016 increment: explainable findings, example inputs and safe browser rendering. Acceptance: warning rules are tested and clearly avoid asserting live behavior or automated outreach.

## Sprint 2 increment
SS-017 introduces opt-in Docker-only public HTTPS capture with strict network safety controls and explicit authorization confirmation. SS-018 will add authentication, rate limiting and job isolation before the feature can be exposed beyond a trusted host.

SS-019 repository-maintenance increment: verified technology, deployment and dynamic GitHub badges immediately below the README title; document the ongoing contributor/agent policy and enforce with CI. This accompanies normal Sprint 2 delivery.

SS-020: harden the trusted Docker capture prototype with a bearer token, per-process throttling and negative security tests. This does not close SS-018's public-exposure requirements: SS-021 retains durable jobs, identity and audit logging.

SS-022: reject malformed capture input before external requests; negative tests guard this prerequisite for SS-021.

### SS-021 increment A — persistent capture metadata store
SQLite-backed job lifecycle and audit metadata, owner-scoped lookup, transaction-safe shared admission, bounded pending queue, and completed-job pruning. Unit tests cover concurrent admission and restart persistence. **Not yet wired into the capture HTTP route:** still required are authenticated user sessions, a bounded background worker, secure result storage, timeout recovery, TLS and operational testing. This increment does not make public capture safe.

### SS-021 increment B — bounded worker and explicit recovery
Single-job execution path, injected capture/analyze functions for offline tests, sanitized failure audit, and explicit stale-running requeue. This remains a library-only prototype. Do not wire recovery to a recurring timer until worker leases and ownership are implemented; jobs can otherwise be processed twice.

### SS-021 increment C — operator-only CLI and persistent Compose volume
Add a default-off manual `capture-worker` Compose profile and dedicated named SQLite volume, with fail-closed operator commands for authorized job submission, work-once, owner-label-scoped metadata/audit inspection and retention pruning. No HTTP job API, server-side sessions, automatic scheduling, or public capture enablement; those remain acceptance blockers for full SS-021 completion. Test profile configuration and storage ownership in an actual Docker engine before release.

### SS-021 increment D — exclusive worker and recovery
Use advisory single-host locks for the private operator CLI to prevent concurrent `work-once` invocations and guard explicit stale-job recovery. Add contention tests and retain the public-deployment block pending authenticated sessions, distributed leases, durable result access, and TLS.

### SS-021 increment E — owner-scoped bounded job listing
Expose a private CLI listing limited to a specific operator label with no target URLs or raw results. Test isolation across actors, deterministic ordering and bounded record counts. Still requires real user authentication before browser-facing job APIs.

### SS-021 increment F — opt-in private results
Add explicit opt-in local JSON analysis-result export in a restricted persistent-volume directory; secure file creation, no overwrite, byte caps and fail-closed job lifecycle tests. Future requirements: controlled retrieval, result deletion/retention, authentication, worker leases, encryption/backup policy and public exposure safety.

### SS-021 increment G — result-export retention
Provide manual exclusive-worker cleanup of expired private JSON exports, with strict filename/type validation and tests that preserve recent files, symlinks and unrelated content. Production automation, identity and customer retention policies remain future acceptance gates.

### SS-021 increment H — hashed operator identity foundation
Standalone fail-closed mapping of identity labels to SHA-256 digests of high-entropy bearer tokens, with exact actor derivation and negative security tests. No HTTP wiring or public authorization is claimed. Subsequent acceptance requires authenticated job submission/retrieval, TLS termination and abuse controls.

### SS-021 increment I — private authenticated job API (experimental)
Connect default-off Docker-only POST/GET job metadata endpoints to the persistent queue with server-derived hashed-token actor identities, request validation, rate limiting, ownership-scoped status/list/audit, and negative tests. No Vercel endpoint, client-supplied actor or raw captured content is permitted. Public use remains blocked by TLS termination, real user sessions, distributed worker fencing, durable protected result delivery, operational hardening and threat review.

### SS-021 increment J — live Docker smoke gate
CI starts the actual Compose API container and checks homepage/health plus default-off job/capture HTTP behavior; this is a test-environment contract, not evidence of production authentication or public deployment safety.

### SS-021 increment K — authenticated Compose integration smoke
CI boots the real API container with synthetic local tokens, seeds an offline fixture job from a separate worker container into the shared SQLite volume, and verifies owner-bound listing/status/audit and rejected credentials over loopback. No third-party fetching or production API exposure.

### SS-021 increment L — manual private job UI
Add explicit-authorization job submission and manual status lookup controls to the existing dashboard. Prompt for operator token on each request without persisting it, render untrusted responses as text, and preserve default-off backend behavior. No automatic polling or publicly exposed queues.

### SS-021 increment M — server-side permission assertion
Require private job submissions to include literal boolean `authorized: true` and verify missing/non-boolean assertions are denied before DNS or queue admission.

### SS-021 increment N — owner-scoped private result retrieval
Enable an experimental Docker-only, default-off owner-authenticated result read for completed jobs, enforcing private file permissions, regular-file and size limits, and no cross-operator leakage. Tests cover incomplete, missing and other-owner result access. Public access remains blocked until TLS, user-session controls, storage threat review and lifecycle hardening are complete.

### SS-021 increment O — manual private result display
Add dashboard retrieval for protected completed-job JSON, prompting for operator identity each time, safely rendering source data as text, and preserving Vercel's lack of capture-job APIs.

### SS-021 increment P — private recent-job dashboard
Expose existing owner-authenticated job-history listing through a manual dashboard action with short-lived in-memory token use and redacted text rendering. Do not auto-poll or expose on Vercel.

### SS-021 increment Q — opt-in continuous trusted-host worker
Add a manual-start Compose runner profile that polls the durable queue using the existing exclusive single-host lock and opt-in private result persistence. Tests cover bounded cycles, cancellation and contention; CI validates Compose configuration. It is not a production distributed worker.

### SS-003 increment — offline multi-page website relationships
Deliver a zero-network multi-page manifest analyzer that joins saved page inventories, links, form actions, and candidate paths to contact or booking pages without claiming successful interactions. Use deterministic synthetic fixtures and negative security tests. Follow with a browser upload workflow and deeper form/integration requirements inventory.

### SS-003 increment B — browser and serverless offline site reports
Provide a shared, size-limited Vercel/Docker endpoint for saved multi-page manifests, a pasted-JSON dashboard form with a synthetic demo, and tests for invalid inputs. Explicitly avoid fetch/crawl/outreach and preserve human review for form functionality.

### SS-004 increment — functional requirements from static site evidence
Derive a deterministic form-testing checklist, potential third-party action-host list, transport/method cautions, and explicit unknowns from offline multi-page reports. Follow with customer-approved live verification and reporting; never imply that static HTML proves integration delivery.

### SS-003/SS-004 CI follow-up — live Docker report smoke
Run the actual Docker API with a synthetic two-page saved-HTML request; assert page count, contact-page candidates, unverified form functionality, and invalid JSON-shape rejection. No external sites are contacted.

### SS-040 — Import/export usability for offline site reports
Add a local JSON file picker for saved-page manifests, preserve an editable manifest field, and offer downloadable complete report JSON only after successful analysis. Reject oversized and malformed imports, revoke temporary blob URLs, and test actual browser event workflows in CI using a dependency-free Node harness. No web crawling or external page requests.

### SS-041 — Commercially useful form verification checklist
Add a second, optional browser download for an editable CSV testing checklist derived only from static captured-form metadata. Include synthetic valid/invalid/mobile verification cases, owner and evidence columns, untested default statuses, proper spreadsheet CSV quoting, formula-injection protection, and integration tests of the complete browser workflow. No real form submissions or unverified customer outcomes.

### SS-042 — trusted LAN dashboard reachability
Bind the offline Docker dashboard to all host interfaces by default for trusted LAN testing while keeping network capture and job processing disabled, worker containers without published ports, and an explicit localhost override. Add a CI test on the rendered Compose config and update security notes.

### SS-043 — Evidence review for completed CSV checklists
Accept the exported CSV after a human performs synthetic verification. Use Python's strict CSV parser to require the generated columns, bounded size and row counts, valid review states and reviewer/observation evidence for status changes. Return a self-reported summary and failed/blocked follow-up list without claiming delivery verification. Add both Vercel/Docker endpoints, browser import controls, unit and browser-flow tests; do not persist or send outreach.

### SS-044 — actionable offline report overview
Expose a simple, accessible summary of static site-report counts in the dashboard, keeping form delivery and navigation explicitly unverified. Clear prior summaries on manifest edits and reimports, and cover both success and reset behavior in the browser workflow test.

### Status reconciliation — 2026-11-24

Merged CI-verified product increments through SiteScout PR #41, with a subsequent documentation reconciliation. The offline report workflow now supports multi-page manifests, human-readable metrics, full JSON exports, form verification checklist CSV and reimport of human-reviewed evidence. The trusted-host capture-job infrastructure includes a default-off Docker API, restricted result files, an opt-in worker, authenticated operator token mapping and Docker integration smoke tests. These achievements do **not** establish live third-party form delivery, Vercel production availability, full user-session authentication, distributed worker fencing or safe public capture. Keep those operational acceptance requirements open and prioritize real authorized SMB pilot workflow testing and the website builder evaluation next.

### SS-046 — Evidence-based remediation plan for SMB website reports
Build a deterministic, bounded set of explainable static-source findings with severity, observed evidence, suggested improvement and independent manual verification steps. Include it in the report JSON and display a safe top-priorities list. Test false-positive boundaries (decorative images, multiple H1s) and avoid all compliance, customer-conversion or live-delivery claims. This supports the first scoped customer audit pilot without adding paid AI dependencies.

### SS-047 — Exportable evidence-based remediation action plan
Build on SS-046 with a downloadable action-plan CSV using the existing spreadsheet-safe CSV serializer, editable assignee/verification fields and explicit review statuses. Verify download behavior with malicious formula-like URLs, quoted content and stale-report reset in browser-flow tests. No live crawling, external outreach or automated compliance claims.

### SS-048 — Customer-ready printable static review
Provide a self-contained printable HTML artifact for authorized customer reviews: scoped evidence disclaimers, inventory counts, suggested remediation and form verification requirements. Escape all untrusted strings, include a no-network/no-script CSP and ensure integration tests reject executable markup from saved pages. Keep original HTML and sensitive credentials out of exports; preserve manual evidence review before customer delivery.

### SS-049 — Manual remediation plan progress review
Accept the exported remediation action-plan CSV after a human reviewer assigns owners, documents completed changes or records deferrals. Validate exact columns, strict statuses, reviewer assignment and evidence expectations, reject malformed and oversized inputs, and return unresolved follow-ups with explicit self-reported caveats. Implement shared Vercel/Docker APIs, dashboard file input, Python/unit/browser and real Docker smoke tests. No automatic outreach, customer account access or claims of independent verification.

### SS-005 increment A — source license and hosted-service screening

Checked upstream root LICENSE files, README/setup instructions and environment configuration for OpenPage, Open Lovable, Onlook, OpenCode, Astro and Ollama on 2026-11-24. Recorded documented mandatory services and commercially restricted assets (especially Onlook's Central Icons, branding and bundled art) with source references and LICENSE blob SHA in a machine-readable registry. CI now validates evidence paths, registry completeness and risks. This does not finish SS-005: dependency/asset scan, specific model weight terms, exact paid/free limits and actual reproducible local setup remain open. Proceed with **three identical fictional SMB briefs** for SS-006 before integration approval.

### SS-006 increment A — zero-provider reproducible benchmark harness

Created three fixed fictional SMB briefs, an offline output preflight that never executes generated code, and a nine-row **Not run** ledger covering OpenPage, Onlook and a local coding agent workflow. The benchmark checks required HTML files, title/H1, viewport and named POST form markup. It does not assert functional navigation, form receipt, responsive design, licensing or measured costs; these are mandatory manual gates. Complete SS-005 source/dependency/model checks and actually run candidate exporters in a safe test environment next. No external model or hosting service was authorized.

### SS-052 — URL-first single-page inspection and advanced offline HTML

Primary workflow: one authorized public HTTPS URL and explicit permission confirmation; default-off, private bearer-token-protected Docker backend calls existing DNS-pinned, TLS-verified, no-redirect, size/time-bounded capture and returns a first-page static report. Shared report exports and findings remain functional. Advanced pasted HTML remains available; neither Vercel nor Docker auto-crawls, executes JavaScript or submits customer forms. Add mocked endpoint security/authorization/limit tests, browser interaction flow and live Docker default-off smoke; keep plaintext LAN credential safety documentation explicit. Additional authorized page discovery, login/secret handling, multi-site rate limits and public-facing authentication are backlog work, not claims of this increment.

### SS-053 — bounded linked-page discovery after authorization

Enhance URL-first analysis to retrieve at most three authorized same-host public HTTPS pages (home plus selected contact/quote/booking candidates) using existing pinned-TLS capture per page. Apply a hard cap of five attempts, skip authentication/account/admin/checkout actions, query URLs, non-HTML assets and third-party domains; record failed secondary capture attempts without claiming broken links. Unit tests cover deterministic link priority, bypass rejection, hard attempt cap and incomplete results. Browser UI states exact page count. Real customer form receipt and browser functionality remain unverified.

### SS-054 — trusted LAN tokenless URL analysis option

Implement an explicitly opt-in allowlist of exact browser Origin/Host combinations for JSON `/api/url_report` requests. The browser automatically tries the bounded URL analyzer without credentials and only offers token fallback after 401. Existing capture/job endpoints remain authenticated; cross-origin browser requests are denied; capture admission, per-request permission, safe HTTPS fetch, page/attempt limits and default-off control remain in force. Add positive/negative origin and rate-limit tests and browser mock coverage. Document that this is a private LAN convenience and not authentication.

### SS-055 — understandable website inspection and useful on-screen findings

User testing feedback: reports were sparse and the app did not say what it actually checks. Replace generic project cards with an honest four-step explanation, enumerate observed source-based checks versus **not tested** capabilities, render per-page metadata, headings, image/link/form counts and detected form fields, show capture coverage and manual-test caveats, use human-readable finding titles, and expand printable reports with the source inventory. Add missing description, language, mobile viewport and duplicated-title static review rules. Verify markup is rendered as DOM text (never unsafe HTML), preserve complete CSV/JSON evidence and reset stale results on new inputs. Avoid inventing validated UX, conversions, customer feedback or real form delivery.

### SS-056 — evidence-based next actions, not only issue lists

After the page and form inventory, derive at most eight specific next-step actions from observed findings and coverage gaps. Human-friendly priorities must distinguish observed source markup from unknown real-browser behavior; forms must recommend authorized synthetic receipt confirmation rather than claim that the test happened. Include the actions in both dashboard and offline-printable report. Render untrusted evidence with text nodes or HTML escaping, reset stale reports, and test form/no-form and incomplete-capture paths.

### SS-057 — Chromium regression gate for actual SiteScout dashboard

Add a real local Chromium UI test to cover URL submission, explicit authorization, evidence sections, recommended next steps, printable report download and advanced mode, with all target-site HTTP intercepted using fictional data. Run separately from the production Docker image, pin development-only Playwright dependencies, and add a dedicated CI workflow. Confirm no external target websites are visited, no forms submitted and no fabricated real-world verification claims. This incremental browser QA is a prerequisite to SS-009 and does not yet provide browser-executed customer-site verification.

### SS-058 — completed story status and browser QA CI badge

After merging #53 and #54 with successful hosted CI, reconcile only completed scoped backlog rows SS-046 through SS-057 with actual merged functionality and verified tests. Add a dynamic GitHub Actions status badge for the newly introduced independent Chromium smoke alongside existing CI; do not hardcode passing outcomes or claim that real third-party sites were tested in a browser. Continue to track full browser-based authorized customer-site QA as pending SS-009.

### SS-058 — browser QA status badge enforcement

The README links the dynamic real-Chromium workflow badge alongside CI. The offline badge validator now fails when the browser workflow or its linked live-status badge is removed. The badge reports GitHub Actions status, **not** evidence of third-party site performance, real form delivery, or production readiness. Continue SS-005/SS-006 license and benchmark evaluation, and keep SS-021 public-capture security gates open.

### SS-059 — static generated-site navigation evidence

Add offline homepage anchor coverage for every required page in all three fictional builder briefs. Relative and root-local links count; external lookalike URLs do not. This is source evidence only, not proof of functional clicks, correct deployment routing or mobile behavior. Run unit tests and CI before marking complete.

### SS-060 — offline link-target coverage for generated sites

Extend the deterministic builder export preflight to flag links from any required page to absent local HTML files. Ignore fragments, third-party links and non-HTML assets without claiming they work. Run unit and browser checks before closing; the gate still does not run JavaScript, follow deployed routes or prove real inquiry delivery.

### SS-061 — form action origin safety in generated-site benchmarks

Add an offline POST form action origin check to the three fictional SMB briefs. Require an explicit same-origin action and reject absent, third-party, HTTP downgrade and malformed action URLs. Preserve the separate unverified form-delivery gate; the static check never submits a form or proves a handler exists.

### White-label delivery (Sprint 2)
SS-062 introduces session-scoped branding and printable report identity. SS-063 adds authenticated deployment-wide settings; SS-064 requires a license and integration review for each engine. Customer-facing workflows must use one cohesive identity while retaining legally required notices.

SS-063 increment: Docker persistent brand profile with explicit administrator allowlist, atomic storage, public read and authenticated write. Logos and full theme coverage remain outstanding.

SS-064: enforce preliminary white-label review metadata for all six builder candidates in existing CI. SS-062 and the persistent-name/accent portion of SS-063 merged in #65/#66 with passing checks. Remaining branding work includes logos, favicon and full theme coverage.

SS-065: shared dashboard accent tokens and contrast-aware button text and report headings. SS-066 retains logo/favicon and remaining export identity.

SS-065 merged (#69). SS-066 adds bounded PNG logo profiles and header/favicon/printable report rendering; other exports and full branding remain pending.

SS-067: Creative Studio/Taste workspace redesign; retain existing HTML and APIs, move developer credit to footer, add responsive browser assertions.

SS-069: focused workspace cleanup; browser QA pending.

### SS-068 — hosted capture recovery
Accept HTTP input by upgrading to HTTPS and permit bounded same-host HTTPS redirects with per-hop public DNS validation. Regression coverage added; hosted account sessions, shared quotas, audit logs and deployed real-site verification remain open. Redirected path attribution requires further work.

SS-068 follow-up: hosted operator sign-in via expiring Secure/HttpOnly cookie, www alias redirect attribution and safe capture errors committed. CI, hosted deployment and end-to-end scans remain unverified; persistent accounts and distributed abuse controls remain open.

### SS-070 — application foundation remediation
Replace shared operator password with database-backed owner/admin/operator accounts, revocable sessions, protected one-time setup, GUI scan enablement and quotas, user management, and audit events. SQLite regression tests and PostgreSQL deployment path; production verification, persistent branding and recovery remain gates.

SS-071 increment: database-backed branding with existing profile migration, role checks, shared hosted/Docker route, and regression coverage on both database engines. Owner recovery and live deployment validation remain pending.

## Commercial workstream
- Owner: Jane (discovery); Morgan/Bob (readiness gates).
- Gates: demo **Pass**; core workflows **Partial**; deployment/onboarding **Unknown**; pricing **Unknown**; support **Unknown**.
- Acceptance: hosted onboarding, customer-site verification, pricing hypothesis, and support runbook.

### SS-074 — P0 production owner bootstrap authorization (December 29, 2026)

**Incident:** The `main` revision `30b489a` removed the one-time authorization check from initial Owner creation. Live production account status returned `setup_required: true`, making first-owner account takeover a critical risk on an unconfigured deployment.

**Remediation:** Require a server-held `SITESCOUT_SETUP_TOKEN` of at least 32 characters before any Owner creation. Reject absent or incorrect authorization before changing any database records; retain atomic, single-use bootstrap once setup completes. Restore setup authorization input in the existing interface; pass secret through backend only and clear field after use. Docker Compose now forwards the optional server-side value; missing configuration intentionally fails closed. Never print the secret, publish it, or place it in a repository. This applies to both Docker and hosted Vercel.

**Acceptance:** wrong/missing token cannot create an Owner or complete setup; valid configured token creates the one permitted Owner; existing account and role tests pass; CI, browser, Postgres integration and hosted smoke checked. Frontend-only deployment is not enough without secure server-side gate. Do not mark deployment complete until the live production API refuses an unauthorized setup while `setup_required` remains true.

### SS-075 — restore inspection-first homepage and visible sign-in feedback (December 29, 2026)

Current main regressed to a large sign-in form preceding the URL analysis interface, although the owner previously requested a clean public homepage. Move sign-in/setup/admin controls into a collapsed Account access panel, expose Sign in in the navigation, and make inspection the first substantive task. Preserve SS-074 out-of-band initial Owner authorization. Show visible invalid-credentials and unavailable-database feedback; after successful authentication hide login inputs and display signed-in identity/logout. When a scan requires authorization, reveal the account panel rather than focusing a hidden field.

**Acceptance:** 176 Python tests, old static browser report harness, branding checks, real Chromium login/status/invalid credentials/success/logout and report-workflow smoke; no customer credentials or live site scans. CI includes the new browser test. Remaining external blocker is secure one-time setup secret configuration and authorized initial Owner registration on the existing persistent production database.

### SS-076 — remove extraneous setup authorization, deploy usable first Owner (December 29, 2026)

**Owner requirement:** First account is the Owner/Admin; there must never be a separate one-time setup code. Previous SS-074 token requirement is superseded. To avoid public first-visitor takeover, the installer uses private `python -m scripts.create_first_owner`, which prompts for the first Owner's username and password and verifies atomically that no account exists. Public `action=setup` is denied rather than exposing the unclaimed database through the Internet. Password change is available after authenticated sign-in and invalidates older sessions.

**Production prerequisite completed:** sitescout-production (Supabase project `bgmlmxbqypggypyxmpsw`) was verified to contain zero accounts and `setup=pending`; the initial Owner was then initialized via an authorized, atomic server-side database transaction using a strong generated credential stored only in an owner-restricted local file on the MacBook Pro. Query verified `setup=complete`, one account, one active Owner. No other account/data records were deleted. Operator can replace the initial password using the new self-service flow after deployment.

**Acceptance:** All Python and real-browser tests pass, no obsolete token prompt/variable remains in the deployed UI, public first-owner claiming is denied, current Owner may sign in and change password, previous sessions revoked, multi-role administration retained. Record CI/PR/deployment evidence separately; do not claim hosted sign-in or password change tested until observed.

### SS-077 — user-owned first-visit administrator GUI (December 29, 2026)

**User requirement:** Every installation must ask through the web GUI for a chosen administrator username and chosen password (with confirmation) when no account exists. The system must never generate the credentials, require a second authorization code, or demand a CLI provisioning step. The first account becomes the Owner; initialization closes atomically. Existing accounts and data must be preserved during software upgrades.

**Implementation:** Restore the guarded first-owner POST action on the same-origin account API while using existing database transaction locking and single-owner gating, log in the new Owner automatically, and display a first-visit administrator form (username, password, confirmation) only while setup is pending. Prevent mismatched passwords from being submitted. Hide login while setup is pending, and hide setup when an account exists. Retain secure HttpOnly session cookies, ordinary role delegation, and the established homepage/inspection layout.

**Acceptance:** Python unit tests, real API setup/second-attempt refusal test, GUI Chromium simulated first visit/mismatched password/successful Owner flow and existing browser regression suite, CI, production deployment, then owner setup on the production database. Fresh publicly reachable installations are first-visitor claimable; operators should restrict initial network reachability until setup is complete, without adding in-app codes. Owner: ChatGPT parallel developer; Morgan coordinates release QA.

**Supersession:** SS-077 replaces the terminal-only registration described in SS-076 and the setup-token requirement described in SS-074. Those older entries are historical, not current requirements. All new deployments use the web GUI for initial account creation.
