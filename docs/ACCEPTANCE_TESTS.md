# Acceptance Testcases: Execution Record

- **System:** BorrowHub (production build of `main` at the `ui-redesign` merge, commit `06bb10c` tree)
- **Date executed:** 2026-11-22
- **Method:** Each acceptance testcase was run twice:

1. **Automated.** The Vitest acceptance suite (`npm run test:acceptance`, files `tests/acceptance/AC-01` to `AC-07` plus `duplicate-checkout`) calls the real route handlers and pages against a real PostgreSQL test database. Result: **all passed** as part of the full suite (28 files, 419 tests, 0 failures).
2. **Through the user interface.** The production build (`next build` then `next start`) was driven in Chrome at 1280×800, signed in as each role in a separate browser session. The database was seeded with `npm run db:seed`. Every window, form, confirmation prompt and notice was captured along the way, and the steps and screenshots are below.

**Demo accounts** (password `BorrowHub#2026`): Avery Admin (`admin@borrowhub.test`), Sam Staff (`staff@borrowhub.test`), Blake Borrower (`borrower1@borrowhub.test`), Riley Borrower (`borrower2@borrowhub.test`).

## Summary

| ID     | Scenario                                                  | Automated test                             | UI walkthrough |
| ------ | --------------------------------------------------------- | ------------------------------------------ | -------------- |
| AC-01  | A borrower requests an available camera                   | Pass (2 tests)                             | Pass           |
| AC-02  | Two staff try to approve for the same item                | Pass (4 tests, including real concurrency) | Pass           |
| AC-03  | Staff check out a held item to its named borrower         | Pass (3 tests)                             | Pass           |
| AC-04  | An active loan passes its agreed return date              | Pass (2 tests)                             | Pass           |
| AC-05  | Staff close a loan and mark the item as needing attention | Pass (2 tests)                             | Pass           |
| AC-06  | A borrower tries to reach what is not theirs              | Pass (4 tests)                             | Pass           |
| AC-07  | Staff cancel an uncollected hold                          | Pass (3 tests)                             | Pass           |
| NFR-03 | Duplicate checkout submissions                            | Pass (3 tests)                             | n/a            |

---

## Signed-out windows

These windows are what a visitor sees before signing in.

**Screenshot 1: Home page (signed out)**

![Home page (signed out)](acceptance/01-home.png)

**Screenshot 2: Create account window**

![Create account window](acceptance/02-register.png)

**Screenshot 3: Create account: required-field validation messages (NFR-02)**

![Create account: required-field validation messages (NFR-02)](acceptance/03-register-errors.png)

**Screenshot 4: Log in window: wrong password is refused without saying which field was wrong**

![Log in window: wrong password is refused without saying which field was wrong](acceptance/04-login-error.png)

---

## AC-01: A borrower requests an available camera

- **Precondition:** Canon EOS R50 Camera (CAM-001) is Available. Blake Borrower is signed in.
- **Steps:** 1) Open the catalog and search "camera". 2) Open CAM-001. 3) Submit without a purpose. 4) Enter an intended use and a return date 7 days ahead, then submit. 5) Staff open the request queue.
- **Expected:** Submitting without a purpose is refused and nothing is stored (FR-09). A valid submission creates exactly one Pending request, which the borrower sees under My requests and staff see in their queue.
- **Actual:** As expected. **Result: PASS**

**Screenshot 5: AC-01: Borrower dashboard after signing in**

![AC-01: Borrower dashboard after signing in](acceptance/05-ac01-borrower-dashboard.png)

**Screenshot 6: AC-01: Equipment catalog with availability**

![AC-01: Equipment catalog with availability](acceptance/06-ac01-catalog.png)

**Screenshot 7: AC-01: Catalog search for "camera"**

![AC-01: Catalog search for "camera"](acceptance/07-ac01-catalog-search.png)

**Screenshot 8: AC-01: Item detail and request form for the Canon camera (CAM-001)**

![AC-01: Item detail and request form for the Canon camera (CAM-001)](acceptance/08-ac01-item-detail.png)

**Screenshot 9: AC-01: Submitting without a purpose is refused with field messages (FR-09)**

![AC-01: Submitting without a purpose is refused with field messages (FR-09)](acceptance/09-ac01-request-errors.png)

**Screenshot 10: AC-01: Confirmation notice after submitting the request**

![AC-01: Confirmation notice after submitting the request](acceptance/10-ac01-request-toast.png)

**Screenshot 11: AC-01: My requests shows one Pending request**

![AC-01: My requests shows one Pending request](acceptance/11-ac01-my-requests.png)

**Screenshot 12: AC-01: Staff dashboard showing pending requests, active and overdue loans**

![AC-01: Staff dashboard showing pending requests, active and overdue loans](acceptance/12-ac01-staff-dashboard.png)

**Screenshot 13: AC-01: The Pending request appears in the staff request queue**

![AC-01: The Pending request appears in the staff request queue](acceptance/13-ac01-staff-requests.png)

---

## AC-02: Two staff attempt approval for the same item

- **Precondition:** Blake and Riley each have a Pending request for CAM-001.
- **Steps:** Staff approve Blake's request, then look at Riley's.
- **Expected:** Exactly one hold is created and the item becomes Held. The other request stays Pending, and Approve is disabled for it with an explanation (FR-13).
- **Actual:** As expected. Truly simultaneous approvals by two staff members can't be clicked by hand at the same instant. That case is covered by the automated test `AC-02.test.ts`, which fires 2 and then many approvals at the same time and confirms that exactly one succeeds (see ARCHITECTURE.md, section 4.1). **Result: PASS**

**Screenshot 14: AC-02: Two Pending requests for the same camera**

![AC-02: Two Pending requests for the same camera](acceptance/14-ac02-two-pending.png)

**Screenshot 15: AC-02: Approval notice: the camera is now on hold for the first borrower**

![AC-02: Approval notice: the camera is now on hold for the first borrower](acceptance/15-ac02-approve-toast.png)

**Screenshot 16: AC-02: The other request stays Pending and cannot be approved while the item is held (FR-13)**

![AC-02: The other request stays Pending and cannot be approved while the item is held (FR-13)](acceptance/16-ac02-other-stays-pending.png)

---

## AC-03: Staff check out a held item to its named borrower

- **Precondition:** CAM-001 is on hold for Blake.
- **Steps:** 1) Staff open the Approved filter and choose Check out. 2) Enter the condition at checkout and confirm. 3) Blake opens the dashboard and My loans.
- **Expected:** One Active loan exists, the item is Checked out, and the due date appears on the borrower's dashboard (FR-15 to FR-18).
- **Actual:** As expected. **Result: PASS**

**Screenshot 17: AC-03: Approved request (the hold) with Check out and Cancel hold actions**

![AC-03: Approved request (the hold) with Check out and Cancel hold actions](acceptance/17-ac03-approved.png)

**Screenshot 18: AC-03: Checkout form: checkout date, agreed return date, condition**

![AC-03: Checkout form: checkout date, agreed return date, condition](acceptance/18-ac03-checkout-form.png)

**Screenshot 19: AC-03: Checkout notice; an Active loan is created**

![AC-03: Checkout notice; an Active loan is created](acceptance/19-ac03-checkout-toast.png)

**Screenshot 20: AC-03: The due date appears on the borrower's dashboard**

![AC-03: The due date appears on the borrower's dashboard](acceptance/20-ac03-borrower-due-date.png)

**Screenshot 21: AC-03: My loans lists the active loan**

![AC-03: My loans lists the active loan](acceptance/21-ac03-my-loans.png)

**Screenshot 22: AC-03: The camera now shows as Checked out in the catalog**

![AC-03: The camera now shows as Checked out in the catalog](acceptance/22-ac03-catalog-checked-out.png)

---

## AC-04: The local date passes the agreed return date of an Active loan

- **Precondition:** The seed creates the Epson Portable Projector (PRJ-001) loan to Riley, due Nov 19, 2026. That date is before today, Nov 22, in the America/Chicago time zone.
- **Steps:** Staff open the dashboard, the Overdue filter, and all active loans.
- **Expected:** The loan is counted on the staff dashboard and appears in the overdue list, flagged Overdue (FR-19). Overdue is calculated each time it is shown, not stored. That it leaves the list once returned is covered by the automated test.
- **Actual:** As expected. **Result: PASS**

**Screenshot 23: AC-04: Staff dashboard counts the overdue loan**

![AC-04: Staff dashboard counts the overdue loan](acceptance/23-ac04-staff-dashboard-overdue.png)

**Screenshot 24: AC-04: The projector loan appears in the staff overdue list**

![AC-04: The projector loan appears in the staff overdue list](acceptance/24-ac04-overdue-list.png)

**Screenshot 25: AC-04: All active loans, with the overdue one flagged**

![AC-04: All active loans, with the overdue one flagged](acceptance/25-ac04-all-active.png)

---

## AC-05: Staff close a loan and mark the item as needing attention

- **Precondition:** Blake has an Active loan for CAM-001.
- **Steps:** 1) Staff open the loan and record a return with "Lens has a scratch", choosing "It needs attention". 2) Open loan history. 3) A borrower opens the item. 4) Staff clear the item.
- **Expected:** The loan is Closed and kept in history with its dates and condition notes (FR-20, FR-22). The item is Unavailable and can't be requested (FR-21) until staff clear it, after which it is Available again.
- **Actual:** As expected. **Result: PASS**

**Screenshot 26: AC-05: Loan detail with the return form**

![AC-05: Loan detail with the return form](acceptance/26-ac05-loan-detail.png)

**Screenshot 27: AC-05: Return recorded as needing attention**

![AC-05: Return recorded as needing attention](acceptance/27-ac05-return-filled.png)

**Screenshot 28: AC-05: Return notice; the loan is Closed and the item is Unavailable**

![AC-05: Return notice; the loan is Closed and the item is Unavailable](acceptance/28-ac05-return-toast.png)

**Screenshot 29: AC-05: Loan history keeps the closed loan with dates and condition notes**

![AC-05: Loan history keeps the closed loan with dates and condition notes](acceptance/29-ac05-history.png)

**Screenshot 30: AC-05: A borrower sees the camera as Unavailable and cannot request it**

![AC-05: A borrower sees the camera as Unavailable and cannot request it](acceptance/30-ac05-borrower-cannot-request.png)

**Screenshot 31: AC-05: Staff view of the item with the Clear item form (FR-21)**

![AC-05: Staff view of the item with the Clear item form (FR-21)](acceptance/31-ac05-clear-form.png)

**Screenshot 32: AC-05: Clearance notice; the camera is Available again**

![AC-05: Clearance notice; the camera is Available again](acceptance/32-ac05-clear-toast.png)

---

## AC-06: A borrower attempts to reach what is not theirs

- **Steps:** Riley opens Blake's loan by URL, then a staff page and an administrator page. A signed-out visitor opens the dashboard.
- **Expected:** Every attempt is denied without revealing protected details. Another person's record looks exactly like one that does not exist (FR-02, FR-04). Signed-out visitors are sent to Log in (FR-01). The automated test also checks that every staff and administrator API call is refused and changes nothing.
- **Actual:** As expected. **Result: PASS**

**Screenshot 33: AC-06: Opening another borrower's loan shows Not found and reveals nothing**

![AC-06: Opening another borrower's loan shows Not found and reveals nothing](acceptance/33-ac06-other-loan-denied.png)

**Screenshot 34: AC-06: A borrower opening a staff page sees Not found**

![AC-06: A borrower opening a staff page sees Not found](acceptance/34-ac06-staff-page-denied.png)

**Screenshot 35: AC-06: A borrower opening the administrator page sees Not found**

![AC-06: A borrower opening the administrator page sees Not found](acceptance/35-ac06-admin-page-denied.png)

**Screenshot 36: AC-06: Signed out, the dashboard redirects to Log in**

![AC-06: Signed out, the dashboard redirects to Log in](acceptance/36-ac06-signed-out-redirect.png)

---

## Rejection with a reason (FR-11)

- **Steps:** Blake requests the Rode VideoMic Go II (AUD-001). Staff choose Reject, enter a reason and confirm.
- **Expected:** A reason is required, and the borrower sees it next to the Rejected request.
- **Actual:** As expected. **Result: PASS**

**Screenshot 37: FR-11: Rejecting asks for a reason the borrower will see**

![FR-11: Rejecting asks for a reason the borrower will see](acceptance/37-fr11-reject-form.png)

**Screenshot 38: FR-11: Rejection notice**

![FR-11: Rejection notice](acceptance/38-fr11-reject-toast.png)

**Screenshot 39: FR-11: The borrower sees the rejection and its reason**

![FR-11: The borrower sees the rejection and its reason](acceptance/39-fr11-borrower-sees-reason.png)

---

## AC-07: Staff cancel an uncollected hold

- **Precondition:** Riley requested the Dell Latitude 5440 Laptop (LAP-001), and staff approved the request, so the laptop is Held.
- **Steps:** Staff choose Cancel hold, see the confirmation prompt, and choose "Yes, cancel hold".
- **Expected:** The request becomes Cancelled and the laptop becomes Available (FR-14). The automated test also checks that a cancelled hold can't be checked out or cancelled again, and that a collected hold can't be cancelled.
- **Actual:** As expected. **Result: PASS**

**Screenshot 40: AC-07: The laptop request is approved, so the laptop is on hold**

![AC-07: The laptop request is approved, so the laptop is on hold](acceptance/40-ac07-approve-toast.png)

**Screenshot 41: AC-07: Confirmation prompt before cancelling the hold (focus starts on Keep hold)**

![AC-07: Confirmation prompt before cancelling the hold (focus starts on Keep hold)](acceptance/41-ac07-cancel-confirm.png)

**Screenshot 42: AC-07: Hold cancelled; the request is Cancelled and the laptop is Available**

![AC-07: Hold cancelled; the request is Cancelled and the laptop is Available](acceptance/42-ac07-cancel-toast.png)

**Screenshot 43: AC-07: The borrower sees the request as Cancelled**

![AC-07: The borrower sees the request as Cancelled](acceptance/43-ac07-borrower-cancelled.png)

**Screenshot 44: AC-07: The laptop is Available in the catalog again**

![AC-07: The laptop is Available in the catalog again](acceptance/44-ac07-laptop-available.png)

---

## Administrator windows

- **Expected:** The administrator manages roles (FR-03) and items. A duplicate item ID is refused (FR-05).
- **Actual:** As expected. **Result: PASS**

**Screenshot 45: Administrator dashboard**

![Administrator dashboard](acceptance/45-admin-dashboard.png)

**Screenshot 46: Administrator: manage user roles (FR-03)**

![Administrator: manage user roles (FR-03)](acceptance/46-admin-users.png)

**Screenshot 47: Administrator: add equipment item form**

![Administrator: add equipment item form](acceptance/47-admin-new-item.png)

**Screenshot 48: Administrator: a duplicate item ID is refused (FR-05)**

![Administrator: a duplicate item ID is refused (FR-05)](acceptance/48-admin-duplicate-id.png)

**Screenshot 49: Administrator: item detail with the Edit item action**

![Administrator: item detail with the Edit item action](acceptance/49-admin-item-detail.png)

**Screenshot 50: Not found page**

![Not found page](acceptance/50-not-found.png)

**Screenshot 51: Logging out returns to the home page**

![Logging out returns to the home page](acceptance/51-logout.png)
