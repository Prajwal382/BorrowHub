import type { Prisma } from "@/generated/prisma/client";
import { prisma } from "@/lib/db";
import type { AuditQuery } from "@/lib/validation/audit";

export const AUDIT_PAGE_SIZE = 20;

// details is left out: it can hold free-text notes, and the list shows only who did what, when.
const auditEntrySelect = {
  id: true,
  createdAt: true,
  action: true,
  entityType: true,
  entityId: true,
  actor: { select: { name: true } },
} satisfies Prisma.AuditLogSelect;

export type AuditEntry = Prisma.AuditLogGetPayload<{ select: typeof auditEntrySelect }>;

/**
 * NFR-06: the audit trail, newest first. Read-only; callers check that the user is an
 * administrator before calling it.
 */
export async function listAuditEntries({ page: requested }: AuditQuery) {
  const total = await prisma.auditLog.count();
  const pageCount = Math.max(1, Math.ceil(total / AUDIT_PAGE_SIZE));
  const page = Math.min(requested, pageCount);

  const entries = await prisma.auditLog.findMany({
    select: auditEntrySelect,
    // id breaks ties between entries written in the same millisecond, so pages stay stable.
    orderBy: [{ createdAt: "desc" }, { id: "desc" }],
    skip: (page - 1) * AUDIT_PAGE_SIZE,
    take: AUDIT_PAGE_SIZE,
  });

  return { entries, total, page, pageCount, pageSize: AUDIT_PAGE_SIZE };
}
