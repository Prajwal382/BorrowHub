"""Generate BorrowHub UML diagrams (Graphviz DOT sources) in the current directory."""
import html, subprocess

FONT = 'fontname="Helvetica"'
def esc(s): return html.escape(s, quote=False)

def cls(name, stereo=None, attrs=(), ops=(), fill="#FFFFFF", head="#F3E9E9"):
    rows = []
    title = (f'<FONT POINT-SIZE="9">&laquo;{esc(stereo)}&raquo;</FONT><BR/>' if stereo else "") + f"<B>{esc(name)}</B>"
    rows.append(f'<TR><TD BGCOLOR="{head}" CELLPADDING="5">{title}</TD></TR>')
    a = "<BR ALIGN=\"LEFT\"/>".join(esc(x) for x in attrs)
    rows.append(f'<TR><TD ALIGN="LEFT" BALIGN="LEFT" CELLPADDING="4">{a}{"<BR ALIGN=\"LEFT\"/>" if attrs else " "}</TD></TR>')
    o = "<BR ALIGN=\"LEFT\"/>".join(esc(x) for x in ops)
    rows.append(f'<TR><TD ALIGN="LEFT" BALIGN="LEFT" CELLPADDING="4">{o}{"<BR ALIGN=\"LEFT\"/>" if ops else " "}</TD></TR>')
    return f'<<TABLE BORDER="1" CELLBORDER="1" CELLSPACING="0" BGCOLOR="{fill}" COLOR="#5A1F28">{"".join(rows)}</TABLE>>'

def render(stem, dot):
    open(f"{stem}.dot", "w").write(dot)
    subprocess.run(["dot", "-Tsvg", f"{stem}.dot", "-o", f"{stem}.svg"], check=True)
    subprocess.run(["dot", "-Tpng", "-Gdpi=170", f"{stem}.dot", "-o", f"{stem}.png"], check=True)

# ---------------------------------------------------------------- Domain class diagram
d = [f'digraph Domain {{ graph [rankdir=LR, splines=true, nodesep=0.6, ranksep=1.1, {FONT}, label="BorrowHub domain model (Model layer: prisma/schema.prisma)", labelloc=t, fontsize=18, pad=0.3];',
     f'node [shape=plain, {FONT}, fontsize=11]; edge [{FONT}, fontsize=10, color="#444444", arrowhead=none];']
d.append(f'User [label={cls("User", attrs=["+id: String", "+email: String {unique}", "+name: String", "-passwordHash: String", "+role: Role", "+createdAt: DateTime", "+updatedAt: DateTime"])}];')
d.append(f'Item [label={cls("Item", attrs=["+id: String", "+itemCode: String {unique}", "+name: String", "+description: String", "+category: String", "+conditionNotes: String", "+status: ItemStatus"], ops=["+isRequestable(): Boolean"])}];')
d.append(f'Request [label={cls("Request", attrs=["+id: String", "+intendedUse: String", "+requestedReturnDate: Date", "+submittedAt: DateTime", "+status: RequestStatus", "+decidedAt: DateTime [0..1]", "+rejectionReason: String [0..1]", "+cancelledAt: DateTime [0..1]"])}];')
d.append(f'Loan [label={cls("Loan", attrs=["+id: String", "+status: LoanStatus", "+checkoutDate: Date", "+agreedDueDate: Date", "+checkoutCondition: String", "+returnDate: Date [0..1]", "+returnCondition: String [0..1]", "+returnConditionNotes: String [0..1]", "+returnedAt: DateTime [0..1]", "/overdue: Boolean {derived}"], ops=["+isLoanOverdue(now): Boolean"])}];')
d.append(f'AuditLog [label={cls("AuditLog", attrs=["+id: String", "+action: AuditAction", "+entityType: String", "+entityId: String", "+details: Json", "+createdAt: DateTime"])}];')
for n, vals in [("Role", ["Borrower", "Staff", "Administrator"]), ("ItemStatus", ["Available", "Held", "CheckedOut", "Unavailable"]),
                ("RequestStatus", ["Pending", "Approved", "Rejected", "Cancelled", "Fulfilled"]), ("LoanStatus", ["Active", "Closed"]),
                ("AuditAction", ["ItemCreated", "ItemUpdated", "ItemCleared", "RequestApproved", "RequestRejected", "HoldCancelled", "ItemCheckedOut", "ItemReturned", "UserRoleChanged"])]:
    d.append(f'{n} [label={cls(n, "enumeration", attrs=vals, fill="#FBF7EE", head="#EFE3C8")}];')
assoc = [("User", "Request", "borrower", "1", "0..*"), ("User", "Request", "decidedBy / cancelledBy", "0..1", "0..*"), ("Item", "Request", "requested item", "1", "0..*"),
         ("Request", "Loan", "fulfilled by", "1", "0..1"), ("User", "Loan", "borrower", "1", "0..*"), ("User", "Loan", "checkedOutBy / returnedBy", "1", "0..*"),
         ("Item", "Loan", "loaned item", "1", "0..*"), ("User", "AuditLog", "actor", "1", "0..*")]
for a, b, lab, t, h in assoc:
    d.append(f'{a} -> {b} [label=" {lab} ", taillabel="{t}", headlabel="{h}", labeldistance=1.6, labelangle=-30, arrowhead=vee];')
for a, b in [("User", "Role"), ("Item", "ItemStatus"), ("Request", "RequestStatus"), ("Loan", "LoanStatus"), ("AuditLog", "AuditAction")]:
    d.append(f'{a} -> {b} [style=dashed, arrowhead=vee, label="«use»"];')
d.append('note1 [shape=note, style=filled, fillcolor="#FFF8DC", fontsize=10, label="INV-01 (database-enforced):\\lat most one Approved request (hold)\\land at most one Active loan per Item\\l(partial unique indexes)\\l"];')
d.append('note1 -> Item [style=dotted, arrowhead=none];')
d.append('note2 [shape=note, style=filled, fillcolor="#FFF8DC", fontsize=10, label="FR-19: overdue = status is Active and\\lorganization today > agreedDueDate.\\lComputed on read, never stored.\\l"];')
d.append('note2 -> Loan [style=dotted, arrowhead=none];')
d.append("}")
render("class-domain", "\n".join(d))

# ---------------------------------------------------------------- Architecture (MVC) class diagram
A = [f'digraph Arch {{ graph [rankdir=TB, splines=ortho, nodesep=0.35, clusterrank=local, ranksep=0.9, newrank=true, {FONT}, label="BorrowHub MVC architecture: View → Controller → Model", labelloc=t, fontsize=18, pad=0.3];',
     f'node [shape=plain, {FONT}, fontsize=10]; edge [{FONT}, fontsize=9, color="#555555", style=dashed, arrowhead=vee];']
def cluster(cid, label, color, nodes):
    A.append(f'subgraph cluster_{cid} {{ label=<<B>{label}</B>>; fontsize=14; style="rounded,filled"; fillcolor="{color}"; color="#5A1F28";')
    for n, st, at, op in nodes:
        A.append(f'{n} [label={cls(n, st, at, op)}];')
    A.append("}")
cluster("view", "View  (src/app/**/page.tsx, src/components)", "#FAF3F3", [
    ("CatalogPage", "page", ["route: /catalog"], ["+render(query)"]),
    ("ItemDetailPage", "page", ["route: /catalog/[id]"], ["+render(id)"]),
    ("DashboardPage", "page", ["route: /dashboard"], ["+render()"]),
    ("StaffRequestsPage", "page", ["route: /staff/requests"], ["+render(status)"]),
    ("LoanDetailPage", "page", ["route: /loans/[id]"], ["+render(id)"]),
    ("AdminUsersPage", "page", ["route: /admin/users"], ["+render()"]),
    ("RequestForm", "client component", [], ["+submit()"]),
    ("RequestActions", "client component", ["-mode: idle | rejecting |", "   checkingOut | confirmingCancel"], ["+approve()", "+reject(reason)", "+cancelHold()"]),
    ("CheckoutForm", "client component", [], ["+submit()"]),
    ("ReturnForm", "client component", [], ["+submit()"]),
    ("ClearItemForm", "client component", [], ["+submit()"]),
    ("ApiClient", "module", [], ["+apiRequest(path, method, body)"]),
])
cluster("ctrl", "Controller  (src/app/api/**/route.ts, src/proxy.ts, src/lib/auth, src/lib/api)", "#F4F1FA", [
    ("Proxy", "middleware", [], ["+proxy(request)"]),
    ("RequestsController", "route handlers", ["/api/requests/**"], ["+POST create", "+POST approve", "+POST reject", "+POST cancel-hold", "+POST checkout"]),
    ("LoansController", "route handlers", ["/api/loans/**"], ["+GET list", "+GET detail", "+POST return"]),
    ("ItemsController", "route handlers", ["/api/items/**"], ["+GET search", "+POST create", "+PATCH update", "+POST clear"]),
    ("AuthController", "route handlers", ["/api/auth/**"], ["+POST register", "+POST login", "+POST logout", "+GET me"]),
    ("AdminUsersController", "route handlers", ["/api/admin/users/**"], ["+PATCH role"]),
    ("ApiHandler", "module", [], ["+apiHandler(handler)", "+parseJsonBody(req, schema)"]),
    ("Guards", "module", [], ["+requireUser()", "+requireRole(...roles)", "+requirePageRole(...roles)"]),
])
cluster("model", "Model  (src/lib/services, src/lib/validation, prisma)", "#F1F7F2", [
    ("RequestService", "service", [], ["+createRequest()", "+listRequests()", "+getRequest()", "+approveRequest()", "+rejectRequest()", "+cancelHold()"]),
    ("LoanService", "service", [], ["+checkoutRequest()", "+listLoans()", "+getLoan()", "+returnLoan()", "+isLoanOverdue()"]),
    ("ItemService", "service", [], ["+searchItems()", "+getItem()", "+createItem()", "+updateItem()", "+clearItem()"]),
    ("AuthService", "service", [], ["+registerUser()", "+authenticateUser()", "+hashPassword()"]),
    ("UserService", "service", [], ["+listUsers()", "+changeUserRole()"]),
    ("Permissions", "module", [], ["+isStaff(role)", "+assertCanAccessOwnedRecord()"]),
    ("Validation", "zod schemas", ["auth, items, requests,", "loans, dates"], []),
    ("AppError", "exception", ["+code", "+status", "+fields"], []),
    ("PrismaClient", "data access", ["User, Item, Request,", "Loan, AuditLog"], ["+$transaction(work)"]),
] + [(e, "exception", [], []) for e in ["ValidationError", "UnauthenticatedError", "ForbiddenError", "NotFoundError", "ConflictError"]])
edges = [("ItemDetailPage", "RequestForm", "composite"), ("ItemDetailPage", "ClearItemForm", "composite"), ("StaffRequestsPage", "RequestActions", "composite"),
         ("RequestActions", "CheckoutForm", "composite"), ("LoanDetailPage", "ReturnForm", "composite"),
         ("RequestForm", "ApiClient", ""), ("RequestActions", "ApiClient", ""), ("CheckoutForm", "ApiClient", ""), ("ReturnForm", "ApiClient", ""), ("ClearItemForm", "ApiClient", ""),
         ("ApiClient", "RequestsController", "HTTP/JSON"), ("ApiClient", "LoansController", "HTTP/JSON"), ("ApiClient", "ItemsController", "HTTP/JSON"),
         ("RequestsController", "ApiHandler", ""), ("RequestsController", "Guards", ""), ("LoansController", "Guards", ""), ("ItemsController", "Guards", ""),
         ("RequestsController", "RequestService", ""), ("RequestsController", "LoanService", ""), ("LoansController", "LoanService", ""), ("ItemsController", "ItemService", ""),
         ("AuthController", "AuthService", ""), ("AdminUsersController", "UserService", ""),
         ("CatalogPage", "ItemService", "server-side read"), ("DashboardPage", "LoanService", "server-side read"), ("AdminUsersPage", "UserService", "server-side read"),
         ("ApiHandler", "Validation", ""), ("ApiHandler", "AppError", "maps to HTTP status"),
         ("RequestService", "Permissions", ""), ("LoanService", "Permissions", ""),
         ("RequestService", "PrismaClient", ""), ("LoanService", "PrismaClient", ""), ("ItemService", "PrismaClient", ""), ("AuthService", "PrismaClient", ""), ("UserService", "PrismaClient", ""),
         ("RequestService", "AppError", "throws"), ("LoanService", "AppError", "throws")]
for a, b, kind in edges:
    if kind == "composite":
        A.append(f'{a} -> {b} [style=solid, dir=back, arrowtail=diamond, arrowhead=none];')
    else:
        A.append(f'{a} -> {b} [xlabel="{kind}"{", constraint=false" if kind == "server-side read" else ""}];' if kind else f"{a} -> {b};")
A.append("ApiClient -> Proxy [style=invis]; DashboardPage -> AuthController [style=invis]; AdminUsersPage -> AdminUsersController [style=invis]; CatalogPage -> ItemsController [style=invis];")
for sub in ["ValidationError", "UnauthenticatedError", "ForbiddenError", "NotFoundError", "ConflictError"]:
    A.append(f'{sub} -> AppError [style=solid, arrowhead=empty];')
A.append("}")
render("class-architecture", "\n".join(A))

# ---------------------------------------------------------------- Statecharts
def statechart(stem, title, states, transitions, notes=(), extra=""):
    S = [f'digraph {stem.replace("-", "_")} {{ graph [rankdir=LR, nodesep=0.7, ranksep=1.3, {FONT}, label="{title}", labelloc=t, fontsize=17, pad=0.3]; {extra}',
         f'node [shape=box, style="rounded,filled", fillcolor="#FAF3F3", color="#5A1F28", penwidth=1.4, {FONT}, fontsize=12, margin="0.25,0.12"];',
         f'edge [{FONT}, fontsize=10, color="#333333", arrowhead=vee];',
         'start [shape=circle, style=filled, fillcolor=black, label="", width=0.22];']
    for s in states:
        S.append(s if s.endswith(";") else f'{s};')
    for a, b, lab in transitions:
        S.append(f'{a} -> {b} [label="{lab}"];')
    for i, (target, text) in enumerate(notes):
        S.append(f'n{i} [shape=note, style=filled, fillcolor="#FFF8DC", color="#999999", fontsize=10, label="{text}"];')
        S.append(f'n{i} -> {target} [style=dotted, arrowhead=none];')
    S.append("}")
    render(stem, "\n".join(S))

FINAL = 'end [shape=doublecircle, style=filled, fillcolor=black, label="", width=0.15]'
statechart("state-item", "Item statechart (ItemStatus)",
    ["Available", "Held", "CheckedOut", "Unavailable"],
    [("start", "Available", "admin creates item\\n[status = Available]"),
     ("start", "Unavailable", "admin creates item\\n[status = Unavailable]"),
     ("Available", "Held", "staff approves request\\n[item Available]\\n/ log RequestApproved"),
     ("Held", "Available", "staff cancels uncollected hold\\n/ log HoldCancelled"),
     ("Held", "CheckedOut", "staff records checkout\\n/ create Active Loan"),
     ("CheckedOut", "Available", "staff records return\\n[condition acceptable]"),
     ("CheckedOut", "Unavailable", "staff records return\\n[needs attention]"),
     ("Available", "Unavailable", "admin edits item\\n(take out of circulation)"),
     ("Unavailable", "Available", "staff/admin clears item\\n/ log ItemCleared")],
    [("Held", "INV-01: one hold per item.\\lOther requests stay Pending\\land cannot be approved.\\l"),
     ("Unavailable", "FR-21: only explicit clearance\\lreturns it to Available.\\lBorrowers cannot request it.\\l")])

statechart("state-request", "Request statechart (RequestStatus)",
    ["Pending", "Approved", "Rejected", "Cancelled", "Fulfilled", FINAL],
    [("start", "Pending", "borrower submits\\n[item Available, intended use given,\\nreturn date after today]"),
     ("Pending", "Approved", "staff approves\\n[item still Available]\\n/ item → Held"),
     ("Pending", "Rejected", "staff rejects [reason given]\\n/ reason shown to borrower"),
     ("Approved", "Fulfilled", "staff checks out\\n/ create Loan, item → CheckedOut"),
     ("Approved", "Cancelled", "staff cancels hold\\n/ item → Available"),
     ("Rejected", "end", ""), ("Fulfilled", "end", ""), ("Cancelled", "end", "")],
    [("Pending", "AC-02: if another request already holds\\lthe item, approve fails with 409 Conflict\\land this request stays Pending.\\l")])

S = [f'digraph state_loan {{ graph [rankdir=LR, compound=true, nodesep=0.7, ranksep=1.2, {FONT}, label="Loan statechart (LoanStatus, with derived Overdue substate)", labelloc=t, fontsize=17, pad=0.3];',
     f'node [shape=box, style="rounded,filled", fillcolor="#FAF3F3", color="#5A1F28", penwidth=1.4, {FONT}, fontsize=12, margin="0.25,0.12"];',
     f'edge [{FONT}, fontsize=10, color="#333333", arrowhead=vee];',
     'start [shape=circle, style=filled, fillcolor=black, label="", width=0.22];',
     'subgraph cluster_active { label=<<B>Active</B>>; style="rounded"; color="#5A1F28"; penwidth=1.6; fontsize=13;',
     'istart [shape=circle, style=filled, fillcolor=black, label="", width=0.16];',
     'OnTime [label="On time"]; Overdue [fillcolor="#F8D7D7"];',
     'istart -> OnTime; OnTime -> Overdue [label="organization date passes\\nagreedDueDate"]; }',
     'Closed; ' + FINAL + ';',
     'start -> istart [lhead=cluster_active, label="staff checks out\\n[request Approved,\\ndue date ≥ checkout date]"];',
     'Overdue -> Closed [ltail=cluster_active, label="staff records return\\n[return date ≥ checkout date,\\nnot in the future]\\n/ item → Available or Unavailable"];',
     'Closed -> end;',
     'n0 [shape=note, style=filled, fillcolor="#FFF8DC", color="#999999", fontsize=10, label="FR-19: Overdue is computed on every read\\l(isLoanOverdue), never stored.\\l"]; n0 -> Overdue [style=dotted, arrowhead=none];',
     'n1 [shape=note, style=filled, fillcolor="#FFF8DC", color="#999999", fontsize=10, label="FR-22: Closed loans stay in history\\lwith dates and condition notes.\\l"]; n1 -> Closed [style=dotted, arrowhead=none];',
     "}"]
render("state-loan", "\n".join(S))

statechart("state-request-actions-ui", "Staff request card UI statechart (RequestActions component)",
    ["PendingIdle [label=\"Pending: idle\"]", "Rejecting", "HoldIdle [label=\"On hold: idle\"]", "CheckingOut [label=\"Checking out\"]",
     "ConfirmingCancel [label=\"Confirming cancel\"]", "Submitting [fillcolor=\"#EFE3C8\"]", "Done [label=\"Done: notice shown,\\nlist refreshed\"]", FINAL],
    [("start", "PendingIdle", "[request Pending]"), ("start", "HoldIdle", "[request Approved]"),
     ("PendingIdle", "Submitting", "Approve [item Available]"),
     ("PendingIdle", "Rejecting", "Reject"), ("Rejecting", "PendingIdle", "Keep pending"),
     ("Rejecting", "Rejecting", "Confirm rejection\\n[reason empty] / field error"),
     ("Rejecting", "Submitting", "Confirm rejection\\n[reason given]"),
     ("HoldIdle", "CheckingOut", "Check out"), ("CheckingOut", "HoldIdle", "Back"),
     ("CheckingOut", "Submitting", "Confirm checkout\\n[fields valid]"),
     ("HoldIdle", "ConfirmingCancel", "Cancel hold"), ("ConfirmingCancel", "HoldIdle", "Keep hold\\n(default focus)"),
     ("ConfirmingCancel", "Submitting", "Yes, cancel hold"),
     ("Submitting", "Done", "2xx response"), ("Submitting", "PendingIdle", "400 / 409 on approve or reject\\n/ show error alert"),
     ("Submitting", "HoldIdle", "400 / 409 on checkout or cancel\\n/ show error alert"), ("Done", "end", "")])
print("ok")
