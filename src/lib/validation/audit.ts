import { z } from "zod";

/**
 * A bad page number in a URL falls back to the first page rather than failing the page.
 */
export const auditQuerySchema = z.object({
  page: z.coerce.number().int().min(1).max(1_000_000).catch(1),
});

export type AuditQuery = z.output<typeof auditQuerySchema>;
