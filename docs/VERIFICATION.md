# Verification and Validation

This document describes how BorrowHub was checked against its SRS. **Verification** asks whether we built the system right: unit, integration, database-constraint, concurrency and performance testing, plus static analysis. **Validation** asks whether we built the right system: acceptance testcases AC-01 to AC-07 run end to end and through the real user interface.

## 1. Results (2026-11-22, `main` after merging `ui-redesign`)

| Check                     | Command                   | Result                                                                   |
| ------------------------- | ------------------------- | ------------------------------------------------------------------------ |
| Type checking (strict)    | `npx tsc --noEmit`        | 0 errors                                                                 |
| Lint                      | `npm run lint`            | 0 problems                                                               |
| Formatting                | `npx prettier --check .`  | clean                                                                    |
| Production build          | `npm run build`           | all 36 routes (19 pages, 17 API endpoints) compiled                      |
| Automated tests           | `npm test`                | **28 files, 419 tests, 419 passed, 0 failed**                            |
| Acceptance tests          | `npm run test:acceptance` | AC-01 to AC-07 and duplicate checkout: all passed                        |
| Performance (NFR-05)      | `npm run perf:check`      | **PASS** (table below)                                                   |
| UI acceptance walkthrough | Chrome, production build  | 51 screens, all as expected ([ACCEPTANCE_TESTS.md](ACCEPTANCE_TESTS.md)) |

## 2. Test levels

All tests use Vitest and run against a real PostgreSQL test database that is reset between tests (`tests/helpers.ts`), so the database rules (transactions, row locks, unique indexes, CHECK constraints) are exercised for real, not mocked.

| Level                               | Folder                              | Tests | What it checks                                                                                                                                                     |
| ----------------------------------- | ----------------------------------- | ----- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Unit: Model services                | `tests/services`                    | 196   | Every service function's business rules and status transitions: `itemService`, `requestService`, `loanService` (checkout and return), `authService`, `userService` |
| Integration: Controllers (REST API) | `tests/api`                         | 101   | Route handlers end to end: validation messages, HTTP status codes, role and ownership checks, and that no protected fields leak                                    |
| Authorization                       | `tests/auth`, `tests/proxy.test.ts` | 24    | Role and ownership rules (`permissions.ts`), and sign-in redirects and 401 responses from the proxy                                                                |
| Database constraints                | `tests/db`                          | 12    | Direct writes that the partial unique indexes and CHECK constraints must reject (INV-01, FR-11, FR-16, FR-20)                                                      |
| Library                             | `tests/lib`                         | 21    | Date-only handling, organization time zone, and the API client                                                                                                     |
| View logic                          | `tests/components`                  | 40    | Form value handling, notices, and login and registration form behavior                                                                                             |
| Acceptance                          | `tests/acceptance`                  | 25    | One file per SRS scenario, AC-01 to AC-07, plus duplicate checkout. Each calls the real route handlers and renders the real pages.                                 |

## 3. Test-design techniques

- **Requirement-based testing.** Each test name cites the requirement it checks, for example `"an agreed return date before checkout is refused and changes nothing (FR-16)"`. [TRACEABILITY.md](TRACEABILITY.md) maps every FR, NFR, INV and AC to its tests.
- **State-transition testing.** For each statechart (`docs/diagrams/state-*.png`), the tests cover every allowed transition and try the forbidden ones. Examples: approving a request that isn't Pending, checking out without a hold, cancelling a hold that was already collected, clearing an item that isn't Unavailable, and editing a Held item's status. Each must return 409 Conflict and change nothing.
- **Boundary-value analysis on dates.** A requested return date of today or yesterday is refused (FR-09). An agreed return date before the checkout date is refused (FR-16). A loan due today is not yet overdue, and one past its due date is (FR-19). Strings that aren't real dates are rejected. The time-zone edge is checked directly: `2026-11-10T05:59:59Z` is still 2026-11-09 in America/Chicago.
- **Equivalence partitioning on roles.** Each protected action is tried as Borrower, Staff, Administrator and signed out (AC-06).
- **Concurrency testing.** Real parallel requests check that two staff approving at once create exactly one hold, that many racing approvals produce one winner, and that double-clicked or simultaneous checkouts create one loan (AC-02, NFR-03).
- **Negative testing.** Every rejected input checks two things: the field-level error message, and that nothing was written to the database.

## 4. Performance (NFR-05: under 3 seconds in normal operation)

`npm run perf:check` seeds 500 items, 51 users, 100 active loans, 100 pending requests and 1,000 completed loans. It then times catalog search and both dashboards with 50 users over 3 rounds.

| Scenario                                                         | Median     | p95        | Slowest  | Result |
| ---------------------------------------------------------------- | ---------- | ---------- | -------- | ------ |
| Catalog search page, 50 users over 5 s                           | 26 ms      | 41 ms      | 92 ms    | PASS   |
| Borrower dashboard page                                          | 25 ms      | 38 ms      | 85 ms    | PASS   |
| Staff dashboard page                                             | 26 ms      | 38 ms      | 68 ms    | PASS   |
| Stress: all 50 users in the same instant (reported, not counted) | 865–978 ms | ≤ 1,206 ms | 1,228 ms | PASS   |

## 5. Validation

- Acceptance scenarios AC-01 to AC-07 come directly from the SRS. Each one is automated as a test and was also performed through the user interface, with screenshots of every window ([ACCEPTANCE_TESTS.md](ACCEPTANCE_TESTS.md)).
- The built system was compared with the proposal's four-step workflow: catalog and requests, staff review and holds, checkout and loan tracking, returns and history. Each step is implemented and demonstrated in the walkthrough.

## 6. How to reproduce

```powershell
docker compose up -d --wait
npm run db:migrate
npm test                  # all 419 tests
npm run test:acceptance   # acceptance scenarios only
npm run perf:check        # NFR-05
npm run lint
npx tsc --noEmit
```
