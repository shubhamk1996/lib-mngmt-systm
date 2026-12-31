import { Badge, LoanStatusBadge } from "@/components/ui/Badge";
import type { Column } from "@/components/ui/DataTable";
import { UserLink } from "@/features/users/UserLink";
import { dateOnly, rupees } from "@/lib/format";
import type { Loan } from "@/types/library";

/** Column definitions shared by every loan table. */
export const loanColumns = {
  userId: { header: "User ID", cell: (l) => l.user_id, className: "mono" },
  prn: { header: "PRN", cell: (l) => l.prn, className: "mono" },
  user: {
    header: "Name",
    cell: (l) => <UserLink id={l.user_id} name={l.user_name} />,
  },
  bookId: { header: "Book ID", cell: (l) => l.book_id, className: "mono" },
  book: { header: "Book Title", cell: (l) => l.book_title },
  issued: { header: "Issue Date", cell: (l) => dateOnly(l.issue_date) },
  due: { header: "Due Date", cell: (l) => dateOnly(l.due_date) },
  returned: { header: "Return Date", cell: (l) => dateOnly(l.return_date) },
  status: { header: "Status", cell: (l) => <LoanStatusBadge status={l.status} /> },
  fine: { header: "Fine (INR)", cell: (l) => rupees(l.fine_amount) },
  overdue: {
    header: "Days Overdue",
    cell: (l) => <Badge tone="overdue">{l.days_overdue} days</Badge>,
  },
  estimate: { header: "Fine (INR)", cell: (l) => rupees(l.fine_estimate) },
} satisfies Record<string, Column<Loan>>;
