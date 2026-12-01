# BorrowHub

Equipment lending and return management for one department or student organization.

## Getting started

Requires Node.js 22 and Docker Desktop.

```powershell
npm install
Copy-Item .env.example .env
node -e "console.log(require('crypto').randomBytes(32).toString('base64url'))"
```

Paste the printed value into `SESSION_SECRET` in `.env`, then run:

```powershell
docker compose up -d --wait
npm run db:migrate
npm run db:seed
npm run dev
```

Then open http://localhost:3000.

## Demo accounts

Created by `npm run db:seed`. The password for all of them is `BorrowHub#2026`.

| Role          | Email                      |
| ------------- | -------------------------- |
| Administrator | `admin@borrowhub.test`     |
| Staff         | `staff@borrowhub.test`     |
| Borrower      | `borrower1@borrowhub.test` |
| Borrower      | `borrower2@borrowhub.test` |

The seed also creates one overdue demo loan: the Epson projector (`PRJ-001`), checked out to Riley Borrower. It is created once, and only if the projector is free, so running the seed again never disturbs real activity.

## Running the checks

```powershell
npm test                  # all unit, integration and acceptance tests (needs the test database from docker compose)
npm run test:acceptance   # acceptance scenarios AC-01 to AC-07 only
npm run perf:check        # NFR-05 performance check
npm run lint
npm run docs:api          # generates API documentation in docs/api (open docs/api/index.html)
```

## Documentation

| Document                                             | Contents                                                                                                           |
| ---------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------ |
| [CONTEXT.md](CONTEXT.md)                             | Start here: project context, architecture rules, decisions and commands in one place                               |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)         | System structure (MVC), design principles, and the critical algorithms                                             |
| [docs/diagrams](docs/diagrams)                       | UML class diagrams and statecharts (PNG, SVG and Graphviz source; rebuild with `python docs/diagrams/generate.py`) |
| [docs/ACCEPTANCE_TESTS.md](docs/ACCEPTANCE_TESTS.md) | Acceptance testcases AC-01 to AC-07, run through the UI with screenshots of every window                           |
| [docs/VERIFICATION.md](docs/VERIFICATION.md)         | Verification and validation: test levels, techniques, results, performance                                         |
| [docs/TRACEABILITY.md](docs/TRACEABILITY.md)         | Every SRS requirement mapped to its code and tests                                                                 |
| [docs/PROMPTS.md](docs/PROMPTS.md)                   | Agent context, prompts, and the phase-gated development process                                                    |
