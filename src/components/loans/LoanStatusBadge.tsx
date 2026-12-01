import { LoanStatus } from "@/generated/prisma/enums";
import { isDueSoon } from "@/lib/dates";

const ACTIVE = "bg-[#fbefd5] text-[#7a5a12]";
const DUE_SOON = "bg-[#fde4c8] text-[#8a3f00]";
const OVERDUE = "bg-[#f8e1e1] text-[#9b1c1c]";
const CLOSED = "bg-[#ede7e1] text-muted";

// FR-19: Overdue is a display of an Active loan, not a third status. "Due soon" is the same kind
// of display, shown only when the caller passes the loan's due date.
export function LoanStatusBadge({
  status,
  overdue,
  dueDate,
}: {
  status: LoanStatus;
  overdue: boolean;
  dueDate?: Date;
}) {
  const dueSoon =
    !overdue && status === LoanStatus.Active && dueDate !== undefined && isDueSoon(dueDate);
  const label = overdue
    ? "Overdue"
    : dueSoon
      ? "Due soon"
      : status === LoanStatus.Active
        ? "Active"
        : "Returned";
  const classes = overdue
    ? OVERDUE
    : dueSoon
      ? DUE_SOON
      : status === LoanStatus.Active
        ? ACTIVE
        : CLOSED;

  return (
    <span
      className={`inline-block rounded-full px-2.5 py-1 text-xs font-bold whitespace-nowrap ${classes}`}
    >
      {label}
    </span>
  );
}
