import { afterAll, beforeEach, describe, expect, it } from "vitest";
import AdminAuditPage from "@/app/admin/audit/page";
import { AuditAction, Role } from "@/generated/prisma/client";
import { prisma } from "@/lib/db";
import { withCookies } from "../cookie-jar";
import { PAGE_NOT_FOUND, pageProps, renderPage, signIn } from "../acceptance/support";
import { createUser, resetDatabase } from "../helpers";

const openAuditLog = () => renderPage(AdminAuditPage(pageProps()));

describe("audit log page access (FR-02, NFR-06, AC-06)", () => {
  beforeEach(resetDatabase);
  afterAll(() => prisma.$disconnect());

  it.each([Role.Borrower, Role.Staff])("renders as not found for a %s", async (role) => {
    const session = await signIn(await createUser("visitor", role));
    await expect(session(openAuditLog)).rejects.toMatchObject(PAGE_NOT_FOUND);
  });

  it("sends someone signed out to the login page", async () => {
    await expect(withCookies(new Map(), openAuditLog)).rejects.toMatchObject({
      digest: expect.stringContaining("/login"),
    });
  });

  it("shows an administrator every entry, newest first", async () => {
    const admin = await createUser("avery", Role.Administrator);
    await prisma.auditLog.createMany({
      data: [
        {
          actorId: admin.id,
          action: AuditAction.ItemCreated,
          entityType: "Item",
          entityId: "older-entity",
          createdAt: new Date("2026-11-01T15:00:00Z"),
        },
        {
          actorId: admin.id,
          action: AuditAction.UserRoleChanged,
          entityType: "User",
          entityId: "newer-entity",
          createdAt: new Date("2026-11-02T15:00:00Z"),
        },
      ],
    });

    const text = await (await signIn(admin))(openAuditLog);

    expect(text).toContain("2 entries");
    expect(text).toContain("avery");
    expect(text.indexOf("User role changed")).toBeGreaterThan(-1);
    expect(text.indexOf("User role changed")).toBeLessThan(text.indexOf("Item created"));
    expect(text.indexOf("newer-entity")).toBeLessThan(text.indexOf("older-entity"));
  });
});
