# BorrowHub: System Structure and Critical Algorithms

BorrowHub is a web application that manages equipment lending for one department or student organization. Borrowers browse a catalog and request items, lending staff approve requests and record checkouts and returns, and administrators maintain items and user roles.

## 1. Technology

| Concern           | Choice                                                                              |
| ----------------- | ----------------------------------------------------------------------------------- |
| Language          | TypeScript (strict mode)                                                            |
| Web framework     | Next.js 16 (App Router), React 19                                                   |
| Database          | PostgreSQL 17 (Docker Compose: a development database and a separate test database) |
| Data access       | Prisma 7 ORM with the `pg` driver adapter                                           |
| Validation        | Zod schemas on every server input                                                   |
| Authentication    | bcrypt-hashed passwords; sessions in an encrypted, HTTP-only cookie (iron-session)  |
| Styling           | Tailwind CSS 4                                                                      |
| Testing           | Vitest against the real test database (no database mocks)                           |
| API documentation | TypeDoc (`npm run docs:api`)                                                        |

## 2. Architecture: Model–View–Controller

The code is split into three layers. Each layer depends only on the layer below it.

![MVC architecture class diagram](diagrams/class-architecture.png)

### View: what the user sees

| Location              | Role                                                                                                                                                                                                                                                                                                                 |
| --------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `src/app/**/page.tsx` | Server-rendered pages: catalog, item detail, dashboard, requests, loans, history, staff queues, admin users and items. Each page checks the signed-in user's role on the server before rendering (`requirePageUser`, `requirePageRole`).                                                                             |
| `src/components/**`   | Reusable UI. Forms that change data (`RequestForm`, `RequestActions`, `CheckoutForm`, `ReturnForm`, `ClearItemForm`, `ItemForm`, `RoleSelect`, login and registration) are client components. They send JSON to the API through `src/lib/api/client.ts` and show the result as a field error, an alert, or a notice. |

Pages read data by calling the Model services directly on the server. Every change to data goes through the HTTP API, so it passes the same validation and authorization checks whatever its source.

### Controller: request handling and access control

| Location                  | Role                                                                                                                                                                                                                                                                                                                                                                               |
| ------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `src/proxy.ts`            | Runs before every route. It sends a visitor without a valid session cookie to the login page, or answers 401 for an API call.                                                                                                                                                                                                                                                      |
| `src/app/api/**/route.ts` | REST endpoints: `auth` (register, login, logout, me), `items` (search, create, update, clear), `requests` (create, list, approve, reject, cancel hold, checkout), `loans` (list, detail, return), and `admin/users/[id]/role`.                                                                                                                                                     |
| `src/lib/api/handler.ts`  | `apiHandler` wraps every endpoint. It turns thrown `AppError`s into JSON responses with the correct HTTP status (400 validation, 401 signed out, 403 forbidden, 404 not found, 409 conflict). Unexpected errors are logged on the server and returned as a generic 500, so internal details never reach the browser. `parseJsonBody` validates the request body with a Zod schema. |
| `src/lib/auth/*`          | `guards.ts` (`requireUser`, `requireRole`) enforces roles on the server. `permissions.ts` enforces ownership (`assertCanAccessOwnedRecord`). `session.ts` manages the session cookie.                                                                                                                                                                                              |

A controller only validates input, checks who the user is, and calls one service function. It contains no business rules.

### Model: business rules and data

| Location                                    | Role                                                                                                                                                                     |
| ------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `prisma/schema.prisma`                      | Entities `User`, `Item`, `Request`, `Loan` and `AuditLog`, plus their status enumerations.                                                                               |
| `prisma/migrations/*_integrity_constraints` | Database-level rules that hold even if application code has a bug: partial unique indexes and CHECK constraints (section 4.1).                                           |
| `src/lib/services/*`                        | `itemService`, `requestService`, `loanService`, `authService` and `userService` hold all the business rules. They do not depend on Next.js, so tests call them directly. |
| `src/lib/validation/*`                      | Zod schemas shared by the API and the tests.                                                                                                                             |
| `src/lib/errors.ts`                         | `AppError` and its subclasses `ValidationError`, `UnauthenticatedError`, `ForbiddenError`, `NotFoundError` and `ConflictError`.                                          |
| `src/lib/dates.ts`                          | Date-only values and "today" in the organization's time zone (`ORG_TIME_ZONE`, default `America/Chicago`).                                                               |

![Domain model class diagram](diagrams/class-domain.png)

### Design principles applied

- **Separation of concerns and single responsibility.** Views render, controllers check access, and services apply rules. For example, `approveRequest` is the only code that can place a hold.
- **Defense in depth.** Proxy, then route guard, then service ownership check, then database constraint. Hiding a button in the UI is never the only protection (FR-02).
- **Information hiding.** Services return view objects shaped for the caller's role: a borrower never receives `checkedOutBy`, `decidedBy` or staff-only condition notes. Another borrower's record looks exactly like one that does not exist (AC-06).
- **Fail fast with actionable errors.** Every input is validated at the boundary, and every error type maps to one HTTP status and a message the user can act on.
- **Open/closed for statuses.** Status labels and the rule for whether an item can be requested live in one place (`itemStatus.ts`, `requestStatus.ts`) and are reused by every view.
- **Traceability.** Code and tests cite the SRS requirement they implement (see [TRACEABILITY.md](TRACEABILITY.md)).

## 3. Object lifecycles (statecharts)

| Statechart                                               | Shows                                                                                                        |
| -------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------ |
| [Item](diagrams/state-item.png)                          | Available → Held → CheckedOut → Available or Unavailable; clearance returns an Unavailable item to Available |
| [Request](diagrams/state-request.png)                    | Pending → Approved, Rejected, Fulfilled or Cancelled                                                         |
| [Loan](diagrams/state-loan.png)                          | Active (On time or Overdue) → Closed                                                                         |
| [Request card UI](diagrams/state-request-actions-ui.png) | The staff request card's modes: idle, rejecting, checking out, confirming cancel, submitting                 |

Every status change happens in exactly one service function, inside a database transaction, and writes an `AuditLog` row that records who made the change and when (NFR-06).

## 4. Critical algorithms

### 4.1 Race-free holds and checkouts (FR-12, FR-13, FR-17, INV-01, NFR-03, AC-02)

**Problem.** Two staff members can press Approve at the same moment on two different requests for the same camera. A naive "read the status, then write" sequence would let both read `Available`, so both would place a hold and the camera would be promised to two people.

**Solution.** Each check is combined with its write in one atomic step, and the database enforces the same rule as a backstop.

```
approveRequest(actor, requestId):
  BEGIN TRANSACTION
    n := UPDATE Request SET status = Approved, decidedBy = actor, decidedAt = now
           WHERE id = requestId AND status = Pending
    if n = 0: ROLLBACK; raise Conflict("can no longer be approved") or NotFound

    m := UPDATE Item SET status = Held
           WHERE id = request.itemId AND status = Available
    if m = 0: ROLLBACK; raise Conflict("item is no longer available")

    INSERT AuditLog(actor, RequestApproved, requestId)
  COMMIT
  on unique violation of Request_one_hold_per_item: raise Conflict("on hold for someone else")
  on serialization or deadlock failure:            raise Conflict("try again")
```

Why it is correct:

1. **Conditional update.** In PostgreSQL, `UPDATE … WHERE status = X` locks the row. A second transaction that targets the same row waits, then re-checks the `WHERE` condition against the committed value. Exactly one transaction sees `Available`. The other updates 0 rows and fails.
2. **All or nothing.** If the item update fails, the request's status change rolls back with it, so no half-approved request is left behind.
3. **Database backstop.** The partial unique index `Request_one_hold_per_item ON Request(itemId) WHERE status = 'Approved'` makes two holds on one item impossible even if a future code change skipped step 1. The same pattern protects loans (`Loan_one_active_per_item`) and duplicate pending requests (`Request_one_pending_per_borrower_item`).

`checkoutRequest` follows the same pattern: Request `Approved → Fulfilled`, then Item `Held → CheckedOut`, then the loan is created. A double-clicked or resubmitted checkout matches 0 rows on its first update. `Loan.requestId` is unique, so one request can never produce two loans (NFR-03). `returnLoan`, `cancelHold` and `clearItem` use the same approach.

**Verification.** `tests/acceptance/AC-02.test.ts` fires real concurrent approvals (two at once, and many at once) and asserts that exactly one succeeds and the item has one hold. `tests/acceptance/duplicate-checkout.test.ts` fires simultaneous and repeated checkouts and asserts there is exactly one loan. `tests/db/constraints.test.ts` writes directly to the database to show that the indexes and CHECK constraints reject invalid rows.

### 4.2 Derived overdue status (FR-19, AC-04)

Overdue is never stored, so it can never go stale or need a scheduled job to update it:

```
isLoanOverdue(loan, now) = loan.status = Active  AND  orgToday(now) > loan.agreedDueDate
```

`orgToday` turns the current instant into a calendar date in the organization's time zone. Due dates are stored as date-only values. A loan due today becomes overdue only once the organization's date moves to tomorrow, whatever the server's time zone. The staff overdue list and dashboard count use the same condition as a database query (`status = Active AND agreedDueDate < orgToday`), so the list and the badge always agree.

### 4.3 Item status guard for edits (INV-02, FR-21)

`updateItem` lets an administrator move an item between statuses in one direction only: Available → Unavailable. Holds, checkouts and returns own the other transitions, and Unavailable → Available happens only through the explicit `clearItem` action. The update includes the status that was read (`WHERE id = ? AND status = <read status>`), so an edit cannot silently overwrite a hold placed between the read and the write.

### 4.4 Access control without information leaks (FR-02, FR-04, AC-06)

A request for another borrower's loan or request raises `NotFoundError`, not `ForbiddenError`. The response is identical to the one for a record that does not exist, so a borrower cannot discover that another borrower's record exists. Staff and administrator pages show the same "Page not found" to borrowers.

## 5. Running the system

See [README.md](../README.md). In short: run `docker compose up -d --wait`, then `npm run db:migrate`, `npm run db:seed` and `npm run dev`. The demo accounts are `admin@`, `staff@`, `borrower1@` and `borrower2@borrowhub.test`, all with the password `BorrowHub#2026`.
