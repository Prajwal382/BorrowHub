# BorrowHub: Project Context

Read this first when you start work on BorrowHub, whether you are a person or a coding agent. It gathers the facts, rules and decisions that are spread across the repo, and links to the full documents. The development process and the original master prompt are recorded in [docs/PROMPTS.md](docs/PROMPTS.md).

## What BorrowHub is

A web application that manages equipment lending for one department or student organization.

| Role          | Can do                                                                                     |
| ------------- | ------------------------------------------------------------------------------------------ |
| Borrower      | Browse and search the catalog, request an item, see their own requests, loans and history  |
| Staff         | Approve or reject requests, cancel holds, check items out, record returns, clear items     |
| Administrator | Everything staff can do, plus create and edit items, change user roles, view the audit log |

## Source of truth

The **BorrowHub SRS** (Software Requirements Specification) defines every requirement. Its IDs are used throughout the code, tests and documents:

- **FR-01 to FR-24**: functional requirements
- **NFR-01 to NFR-07**: non-functional requirements (security, validation, concurrency, usability, performance, audit, recovery)
- **INV-01 to INV-03**: invariants that must always hold
- **AC-01 to AC-07**: acceptance scenarios

The SRS document itself is not in this repository. [docs/TRACEABILITY.md](docs/TRACEABILITY.md) maps every ID to the code and tests that implement it.

## Stack

| Concern        | Choice                                                                                     |
| -------------- | ------------------------------------------------------------------------------------------ |
| Framework      | Next.js 16 (App Router), React 19, TypeScript in strict mode                               |
| Database       | PostgreSQL 17 in Docker Compose: dev on port 5432, test on port 5433                       |
| Data access    | Prisma 7 with the `pg` driver adapter; the client is generated into `src/generated/prisma` |
| Validation     | Zod on every server input                                                                  |
| Authentication | bcrypt password hashes; iron-session encrypted HTTP-only cookie                            |
| Styling        | Tailwind CSS 4 ("Campus Maroon" theme)                                                     |
| Testing        | Vitest against the real test database, with no database mocks                              |

**This is not the Next.js in most training data.** Version 16 has breaking changes. For example, route protection lives in `src/proxy.ts`, not `middleware.ts`. Read the bundled guide in `node_modules/next/dist/docs/` before writing framework code ([AGENTS.md](AGENTS.md)).

## Architecture rules

These rules are what keep the system correct. Changes must follow them.

1. **Business logic lives only in services** (`src/lib/services/*`). Services do not import Next.js, so tests call them directly.
2. **API routes are thin** (`src/app/api/**/route.ts`). Each one is wrapped in `apiHandler`, validates input with Zod, checks the user and role on the server, then calls one service function.
3. **Every data change goes through the HTTP API.** Pages may read data by calling services on the server, but forms write through `src/lib/api/client.ts`.
4. **Authorization is enforced on the server, never only in the UI** (FR-02). The layers are: proxy, then route guard (`requireUser`, `requireRole`), then service ownership check, then database constraint.
5. **Another user's record looks exactly like a missing one.** Return `NotFoundError`, not `ForbiddenError`, so a borrower cannot discover other borrowers' records (AC-06).
6. **State changes are atomic and race-free.** Approval, checkout, return, hold cancellation and clearance each run in one Prisma transaction and use conditional updates (`UPDATE … WHERE status = <expected>`). Partial unique indexes in the database back them up (INV-01, NFR-03). See [docs/ARCHITECTURE.md §4.1](docs/ARCHITECTURE.md).
7. **Every staff or admin state change writes an `AuditLog` row** with the acting user and a timestamp (NFR-06).
8. **Errors are typed.** Throw an `AppError` subclass from `src/lib/errors.ts`: 400 validation, 401 signed out, 403 forbidden, 404 not found, 409 conflict. Unexpected errors become a generic 500 with no internal details.

## Domain model

Entities: `User`, `Item`, `Request`, `Loan`, `AuditLog` ([prisma/schema.prisma](prisma/schema.prisma)).

| Status        | Values                                            |
| ------------- | ------------------------------------------------- |
| Role          | Borrower, Staff, Administrator                    |
| ItemStatus    | Available, Held, CheckedOut, Unavailable          |
| RequestStatus | Pending, Approved, Rejected, Cancelled, Fulfilled |
| LoanStatus    | Active, Closed                                    |

The normal lifecycle:

1. A borrower requests an Available item, and the request is Pending.
2. Staff approve it. The request becomes Approved and the item becomes Held.
3. Staff check it out. The request becomes Fulfilled, the item becomes CheckedOut, and an Active loan is created.
4. Staff record the return. The loan becomes Closed, and the item becomes Available or Unavailable.
5. An Unavailable item becomes Available again only through explicit clearance.

Statecharts are in [docs/diagrams](docs/diagrams).

## Decisions already made

These fill the SRS's open decisions. Do not change them without the team agreeing.

- **Time zone:** all "today" and overdue logic uses `ORG_TIME_ZONE` (default `America/Chicago`) through `src/lib/dates.ts` (FR-19).
- **Overdue is derived, never stored:** a loan is overdue when it is Active and the organization's date is after its due date. "Due soon" (due today or within 2 days) is derived the same way by `isDueSoon`.
- **Accounts:** anyone can register and always starts as a Borrower. Only an administrator can change roles (FR-03).
- **Holds never expire automatically.** Staff cancel uncollected holds by hand (FR-14).
- **Items are never hard-deleted** once history refers to them.
- **Other pending requests stay Pending** when an item is approved for someone else, but cannot be approved while it is held.

## Out of scope

Do not build these (SRS 2.2): payments, barcode, QR or hardware integration, university SSO, email reminders, future-date reservations, and support for more than one organization.

## Conventions

- Cite the SRS ID in a short comment wherever a requirement is enforced, for example `// FR-12, INV-01`.
- Name acceptance tests after their scenario: `tests/acceptance/AC-0N.test.ts`.
- Keep status labels and the "can this be requested?" rule in one place (`src/lib/itemStatus.ts`, `src/lib/requestStatus.ts`).
- Never commit `.env` or real secrets. `.env.example` holds the template.
- Format with Prettier and lint with ESLint. VS Code is set to do both on save.

## Where things are

| Path                  | Contents                                                                 |
| --------------------- | ------------------------------------------------------------------------ |
| `src/app/`            | Pages and API routes (`api/auth`, `items`, `requests`, `loans`, `admin`) |
| `src/components/`     | UI components; forms that change data are client components              |
| `src/lib/services/`   | Business rules: item, request, loan, auth, user and audit services       |
| `src/lib/auth/`       | Session, guards, ownership checks                                        |
| `src/lib/validation/` | Zod schemas shared by the API and tests                                  |
| `src/proxy.ts`        | Redirects signed-out visitors; answers 401 for the API                   |
| `prisma/`             | Schema, migrations (including integrity constraints), seed               |
| `tests/`              | Unit, integration, API and acceptance tests                              |
| `scripts/`            | Database backup and restore, performance check                           |
| `docs/`               | Architecture, traceability, verification, acceptance, prompts, diagrams  |

## Commands

Start Docker Desktop first. Without the database, logins fail with a 500 error and the tests cannot run.

```powershell
docker compose up -d --wait   # start the dev and test databases
npm run db:migrate            # apply migrations
npm run db:seed               # demo users and items (safe to re-run)
npm run dev                   # http://localhost:3000

npm test                      # all tests (needs the test database)
npm run test:acceptance       # AC-01 to AC-07 only
npm run perf:check            # NFR-05: under 3 seconds
npm run lint
npm run db:backup             # pg_dump into backups/
npm run db:restore            # restore from a backup
```

All demo accounts use the password `BorrowHub#2026`: `admin@borrowhub.test`, `staff@borrowhub.test`, `borrower1@borrowhub.test` and `borrower2@borrowhub.test`.

## Further reading

| Document                                             | Read it for                                               |
| ---------------------------------------------------- | --------------------------------------------------------- |
| [README.md](README.md)                               | Setup from a fresh clone                                  |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)         | MVC layers, design principles and the critical algorithms |
| [docs/TRACEABILITY.md](docs/TRACEABILITY.md)         | Where each SRS requirement is implemented and tested      |
| [docs/VERIFICATION.md](docs/VERIFICATION.md)         | Test levels, results and performance                      |
| [docs/ACCEPTANCE_TESTS.md](docs/ACCEPTANCE_TESTS.md) | The acceptance scenarios walked through in the UI         |
| [docs/PROMPTS.md](docs/PROMPTS.md)                   | The master prompt, phase plan and development process     |
