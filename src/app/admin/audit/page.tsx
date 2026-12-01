import type { Metadata } from "next";
import { Suspense } from "react";
import { Page } from "@/components/layout/Page";
import { Pagination } from "@/components/Pagination";
import { AuditAction, Role } from "@/generated/prisma/enums";
import { requirePageRole } from "@/lib/auth/guards";
import { formatDateTime } from "@/lib/dates";
import { listAuditEntries } from "@/lib/services/auditService";
import { auditQuerySchema } from "@/lib/validation/audit";

export const metadata: Metadata = { title: "Audit log | BorrowHub" };

// A Record over the enum, so adding an action fails to compile until it has a label here.
const ACTION_LABELS: Record<AuditAction, string> = {
  [AuditAction.ItemCreated]: "Item created",
  [AuditAction.ItemUpdated]: "Item updated",
  [AuditAction.ItemCleared]: "Item cleared",
  [AuditAction.RequestApproved]: "Request approved",
  [AuditAction.RequestRejected]: "Request rejected",
  [AuditAction.HoldCancelled]: "Hold cancelled",
  [AuditAction.ItemCheckedOut]: "Item checked out",
  [AuditAction.ItemReturned]: "Item returned",
  [AuditAction.UserRoleChanged]: "User role changed",
};

function auditHref(page: number) {
  return page > 1 ? `/admin/audit?page=${page}` : "/admin/audit";
}

async function AuditContent({ searchParams }: Pick<PageProps<"/admin/audit">, "searchParams">) {
  await requirePageRole(Role.Administrator); // FR-02, NFR-06, AC-06
  const query = auditQuerySchema.parse(await searchParams);
  const { entries, total, page, pageCount } = await listAuditEntries(query);

  return (
    <>
      <h1 className="page-title">Audit log</h1>

      <p role="status">
        {total} {total === 1 ? "entry" : "entries"}
      </p>

      {entries.length === 0 ? (
        <p>Nothing has been recorded yet.</p>
      ) : (
        // NFR-04: cards rather than a table, so a phone does not need to scroll sideways.
        <ul className="flex flex-col gap-3">
          {entries.map((entry) => (
            <li key={entry.id} className="card">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <h2 className="font-semibold">{ACTION_LABELS[entry.action]}</h2>
                <time dateTime={entry.createdAt.toISOString()} className="text-sm text-muted">
                  {formatDateTime(entry.createdAt)}
                </time>
              </div>
              <dl className="mt-2 grid gap-x-4 gap-y-1 sm:grid-cols-[auto_1fr]">
                <dt className="text-sm font-semibold text-muted">By</dt>
                <dd>{entry.actor.name}</dd>
                <dt className="text-sm font-semibold text-muted">Record</dt>
                <dd>
                  {entry.entityType} <span className="break-all text-muted">{entry.entityId}</span>
                </dd>
              </dl>
            </li>
          ))}
        </ul>
      )}

      <Pagination label="Audit log pages" page={page} pageCount={pageCount} hrefFor={auditHref} />
    </>
  );
}

export default function AdminAuditPage({ searchParams }: PageProps<"/admin/audit">) {
  return (
    <Page>
      <Suspense fallback={<p>Loading the audit log…</p>}>
        <AuditContent searchParams={searchParams} />
      </Suspense>
    </Page>
  );
}
