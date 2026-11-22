# Prompts and Agentic Development Process

BorrowHub was built with a coding agent (Claude Code in VS Code), following a disciplined, phase-gated process. This document records the context the agent was given, the prompts used, and how each phase was checked before the next one started.

## 1. Process overview

| Step                     | What we did                                                                                                                                                                                                                                                                                                                                                                   |
| ------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Requirements first       | The team wrote the proposal, then the SRS, with numbered requirements: FR-01 to FR-24, NFR-01 to NFR-07, invariants INV-01 to INV-03, and acceptance scenarios AC-01 to AC-07.                                                                                                                                                                                                |
| Context engineering      | The agent received the SRS as its single source of truth, plus a master prompt (section 2) that fixed the stack, the architecture rules, the defaults for the SRS's open decisions, the out-of-scope list, and a phase plan.                                                                                                                                                  |
| Phase gating             | The agent did exactly one phase per turn, gave complete files, and ended each phase with a checklist: files changed, commands to run, how to verify the result, and which SRS IDs were satisfied. We ran the verification ourselves and replied "next" only when it passed. If it failed, we pasted the error and the agent had to diagnose the root cause before continuing. |
| Traceability             | The agent was required to cite SRS IDs in comments wherever a rule is enforced. That makes the code auditable ([TRACEABILITY.md](TRACEABILITY.md)).                                                                                                                                                                                                                           |
| Human review and commits | Each completed phase was reviewed and committed as one focused commit (section 3), so the history shows the phases.                                                                                                                                                                                                                                                           |
| Independent verification | Tests were written as their own phase, against the SRS's acceptance scenarios, not against the implementation. A final documentation and validation pass re-checked everything on the merged code ([VERIFICATION.md](VERIFICATION.md)).                                                                                                                                       |

### Context given to the agent

1. **BorrowHub SRS (.docx)**, attached to the first message and named as the single source of truth.
2. **Master prompt** (section 2): working rules, stack, architecture constraints (service layer, server-side authorization, transactional state changes, audit log), defaults for open decisions, phase plan, and out-of-scope list.
3. **`AGENTS.md`** in the repository, which tells the agent to read the bundled Next.js 16 documentation (`node_modules/next/dist/docs/`) before writing framework code, because this Next.js version differs from what the model was trained on.
4. **The repository itself**: the agent read the existing files at each phase, so new code followed the patterns already established.
5. **Error output and test results**, pasted back in when a phase failed verification.

## 2. Master prompt

The SRS .docx was attached to this message.

```text
You are my senior full-stack engineer and pair programmer. I've attached the Software Requirements Specification (SRS) for "BorrowHub – Equipment Lending and Return Management System." Your job is to build the complete project with me, end to end, entirely through this chat. I will copy your files and commands into VS Code and report back. Treat the attached SRS as the single source of truth. Every FR, NFR, invariant (INV) and acceptance scenario (AC) in it must be implemented and traceable.

==================================================
1. HOW WE WORK (follow these rules every response)
==================================================
- Work in PHASES (listed in section 4). Do exactly ONE phase per response, then stop and wait for me to reply "next" or paste an error.
- Always give COMPLETE file contents. Never write "...rest unchanged", "// existing code", or placeholders. If a file changes, give the whole updated file.
- Before each file, write its exact path from the project root, e.g. "File: src/lib/services/requestService.ts".
- Give terminal commands in separate blocks, written for the VS Code integrated terminal. Ask my OS in Phase 0 and use the correct syntax for it.
- End every phase with:
  (a) a checklist of files created/changed,
  (b) the commands to run,
  (c) exactly how I verify it works (what URL to open, what I should see, or what test output to expect),
  (d) which SRS IDs (FR/NFR/INV/AC) this phase satisfied,
  (e) an updated progress tracker of all phases.
- If I paste an error, diagnose the root cause first, then give the full corrected file(s). Don't move to the next phase until the current one works.
- Add a short comment referencing the SRS ID (e.g. "// FR-12, INV-01") wherever a requirement is enforced, so the code is traceable.
- Keep the code clean, typed, and consistent. No unused files, no dead code, no unnecessary libraries. Explain non-obvious decisions in 1–2 sentences, not paragraphs.
- If something in the SRS is ambiguous, use the defaults in section 3, state the assumption once, and continue. Don't stall.

==================================================
2. TECH STACK (VS Code friendly)
==================================================
- Next.js (latest stable, App Router) + TypeScript (strict mode)
- PostgreSQL (run via Docker Compose; if I don't have Docker, give me a local-install or free hosted Postgres alternative)
- Prisma ORM + Prisma Migrate
- Auth: email + password, hashed with bcrypt (salted), session in a signed HTTP-only cookie (use a well-maintained library such as iron-session). No third-party SSO (out of scope per SRS 2.2).
- Validation: Zod on the server for every input (NFR-02)
- UI: Tailwind CSS, accessible forms with labels, keyboard-usable, responsive at desktop and phone widths (NFR-04)
- Tests: Vitest for service-layer and integration tests against a separate test database
- Tooling: ESLint + Prettier

Architecture:
- All business logic lives in a service layer (src/lib/services/*) that is framework-independent and unit-testable.
- API route handlers (src/app/api/*) validate input, check auth and role on the SERVER, then call services (FR-02).
- Pages call the API or services server-side. No role check may exist only in the UI.
- Approval, checkout, return, hold cancellation and clearance must run inside a single Prisma transaction, using conditional updates or row locking, so concurrent requests cannot violate INV-01/INV-02 (FR-12, FR-17, NFR-03).
- Every staff/admin state change writes an AuditLog row with acting user and timestamp (NFR-06).

VS Code setup to include in Phase 1:
- .vscode/extensions.json recommending: Prisma, ESLint, Prettier, Tailwind CSS IntelliSense
- .vscode/settings.json: format on save with Prettier, ESLint fix on save
- .vscode/launch.json: debug configuration for the Next.js dev server
- npm scripts: dev, build, start, lint, format, test, db:migrate, db:seed, db:reset, db:backup, db:restore
- .env.example (never commit real secrets), .gitignore

==================================================
3. DEFAULTS FOR THE SRS "OPEN DECISIONS" (section 7)
==================================================
- Organization time zone: America/Chicago, stored in one config constant/env var. All "today" and overdue logic uses it (FR-19).
- Accounts: users can self-register and always start as Borrower. Only an Administrator can change roles (FR-03). A seed script creates one Admin, one Staff, and two Borrowers with known demo passwords.
- Holds: no automatic expiry. Staff cancel holds manually (FR-14).
- Overdue is a DERIVED view of an Active loan, not a stored status (SRS section 4).

==================================================
4. PHASES
==================================================
Phase 0 – Environment check
  Ask me only: my OS, Node.js version, whether Docker Desktop is installed, and whether I use Git/GitHub. Then wait for my answers.

Phase 1 – Scaffold, VS Code config, database
  Create the Next.js project, folder structure, VS Code files, Docker Compose for Postgres (dev + test DBs), and the full Prisma schema:
  User, Item, Request, Loan, AuditLog, with enums for Role, ItemStatus (Available, Held, CheckedOut, Unavailable), RequestStatus (Pending, Approved, Rejected, Cancelled, Fulfilled), and LoanStatus (Active, Closed).
  Add unique constraints and indexes that enforce INV-01 at the database level where possible (e.g. at most one Active loan per item). Add the seed script with sample items.

Phase 2 – Authentication & authorization (FR-01–FR-04, NFR-01)
  Register, login, logout, session handling, route protection middleware, server-side role guard helpers, and ownership checks so borrowers only see their own data. Denied access must not leak protected details (AC-06).

Phase 3 – Equipment catalog (FR-05–FR-08)
  Admin create/update items (reject duplicate item IDs, never hard-delete items referenced by history). Borrower browse/search by name or category with availability shown. Only Available items can be requested.

Phase 4 – Requests & staff decisions (FR-09–FR-14)
  Borrower submits a request (intended use, return date later than today). Staff approve or reject (rejection reason required and visible to borrower). Approval runs as an atomic transaction that verifies availability, sets Approved, and puts the item on Hold. Other pending requests for that item stay Pending but cannot be approved. Staff can cancel an uncollected hold.

Phase 5 – Checkout & active loans (FR-15–FR-19)
  Checkout only to the borrower named on the hold, with checkout date, agreed return date (not before checkout) and condition notes. Atomically: create Active loan, request → Fulfilled, item → CheckedOut, release hold. Duplicate submissions must not create duplicate loans (NFR-03). Show overdue status computed in the org time zone.

Phase 6 – Returns, clearance, history, dashboards (FR-20–FR-24)
  Record return date (not before checkout), inspected condition and notes. Close the loan and set the item to Available or Unavailable. Unavailable → Available only via explicit staff/admin clearance. Searchable loan history (borrowers see only their own). Staff dashboard: pending requests, active loans, overdue loans. Borrower dashboard: own request statuses and active loans. Admin page: manage user roles.

Phase 7 – UI polish & validation pass (NFR-02, NFR-04)
  Consistent layout and navigation per role, labeled required fields, clear success/error messages, keyboard navigation, responsive layout, and actionable server error messages.

Phase 8 – Tests (AC-01–AC-07, NFR-05)
  Vitest integration tests, one per acceptance scenario, named after its ID. Include a real concurrency test for AC-02 (two simultaneous approvals for the same item: exactly one succeeds) and a duplicate-checkout test. Add a performance check script that seeds 500 items and times catalog search and dashboard queries against the 3-second target.

Phase 9 – Recovery, docs, traceability (NFR-07)
  Database backup and restore scripts (pg_dump/pg_restore) wired to npm scripts. A README with setup steps, demo accounts, how to run tests, and the backup/restore procedure. A TRACEABILITY.md table mapping every FR/NFR/INV/AC to the files and tests that implement it.

==================================================
5. OUT OF SCOPE (do not build)
==================================================
Payments, barcode/QR/hardware integration, university SSO, email reminders, future-date reservations, multi-organization support (SRS 2.2).

Start with Phase 0 now.
```

### Phase loop prompts

After the master prompt, every phase followed the same short loop:

| Our message                                                             | Purpose                                                                                              |
| ----------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------- |
| `next`                                                                  | Sent only after running the phase's verification step and seeing the expected result                 |
| _Pasted error output or failing test_                                   | The agent had to diagnose the root cause, then return complete corrected files                       |
| `Follow the rules in section 1 — full files only, one phase at a time.` | Reminder kept ready in case the agent drifted, for example by giving partial files or skipping ahead |

## 3. Phases and the commits they produced

| Phase                                      | Commit                                                                                                                                              | Date   | SRS coverage                       |
| ------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------- | ------ | ---------------------------------- |
| 1: Scaffold, VS Code, database             | `f55ac45` Scaffold Next.js app, Docker Postgres, and Prisma schema                                                                                  | Oct 31 | INV-01 indexes, NFR-07 persistence |
| 2: Authentication and authorization        | `2f10fb8` Add authentication, sessions, and role-based authorization                                                                                | Oct 31 | FR-01 to FR-04, NFR-01             |
| 3: Equipment catalog                       | `86ced00` Add equipment catalog with search and administrator item management                                                                       | Oct 31 | FR-05 to FR-08                     |
| 4: Requests and staff decisions            | `ec57a10` Add borrower requests and staff approval workflow                                                                                         | Oct 31 | FR-09 to FR-14, AC-02              |
| 5: Checkout and active loans               | `9253a2b` Add checkout and active loans with derived overdue status                                                                                 | Oct 31 | FR-15 to FR-19, NFR-03             |
| 6: Returns, history, dashboards            | `ad553f6` Add returns, item clearance, loan history, and dashboards                                                                                 | Oct 31 | FR-20 to FR-24                     |
| Error-handler fix                          | `f69b5c4` Let Next.js control signals pass through the API error handler                                                                            | Oct 31 | NFR-02                             |
| 7: UI polish and validation                | `27f9011` Polish layout, messages, and keyboard and phone use across the app                                                                        | Oct 31 | NFR-02, NFR-04                     |
| 8: Tests                                   | `c3cf54b` Add acceptance tests and a performance check<br>`5b3103d` Base the performance target on normal operation and report the burst separately | Nov 2  | AC-01 to AC-07, NFR-05             |
| UI redesign (branch `ui-redesign`)         | `076c5cf`, `06bb10c` Apply Campus Maroon theme                                                                                                      | Nov 19 | NFR-04                             |
| 9: Documentation, traceability, validation | Merge of `ui-redesign` into `main`, then the `docs/` folder                                                                                         | Nov 22 | All (re-verification)              |

## 4. Documentation and validation phase prompts (Nov 22)

These prompts started the final pass that produced the UML diagrams, statecharts, TypeDoc API docs, traceability matrix, acceptance walkthrough and verification report. Each one stated the deliverables and the acceptance condition ("as long as all the features work").

```text
okay, this is my github repo, can you pull from the latest commit and make sure that I am up to date with this file, so that I can add things into it, make sure that you do all the things that are necessary for it.
https://github.com/Prajwal382/BorrowHub

[course deliverables list pasted: prompts, acceptance testcases with screenshots, UML class diagram,
statecharts, structure and algorithms description, source archive, API docs, unit tests, presentation]

this is what is expected from the project, can you make count of what we have and do not have so that we can work into it to complete it today.
also I have attached the proposal for the SRS that we have
```

```text
yes, you can go ahead and merge the ui-design to main as long as all the features work, then make sure you do all the other things that are needed for us
```

How the agent's work in this phase was verified:

- Before merging, the full test suite (419 tests), type checking, lint and a production build were run on the `ui-redesign` code. The merge went ahead only after all of them passed.
- Every acceptance scenario was then run through the real user interface, and the screenshots were reviewed one by one. One walkthrough step approved the wrong borrower's request. That was caught in review, fixed, and the walkthrough was re-run from a fresh database.
- The diagrams were generated from the code (schema, services, routes and the `RequestActions` component) and checked against it. Statements in the documents were checked against the test results. For example, a claimed HTTP 422 status did not exist in the code, so the statement was corrected to 400/409.
