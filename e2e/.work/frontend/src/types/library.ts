/** Mirrors the API schemas in backend/app/schemas. */
export type Role = "admin" | "librarian" | "user";

export interface CurrentUser {
  id: string;
  name: string;
  role: Role;
  photo_url: string | null;
}

export interface Message {
  message: string;
}

export interface Book {
  id: string;
  title: string | null;
  author: string | null;
  branch_code: string | null;
  available_copies: number;
  total_copies: number;
}

export interface User {
  id: string;
  prn: string | null;
  name: string | null;
  user_type: "Student" | "Staff";
  course: string | null;
  subcourse: string | null;
  year: string | null;
  contact: string | null;
  email: string | null;
}

export interface Option {
  value: string;
  label: string;
  disabled: boolean;
}

export interface Librarian {
  photo: string | null;
  id: string;
  name: string | null;
  email: string | null;
  shift: string | null;
  status: string | null;
}

export interface Loan {
  id: string;
  user_id: string | null;
  prn: string | null;
  user_name: string | null;
  book_id: string | null;
  book_title: string | null;
  issue_date: string | null;
  due_date: string | null;
  return_date: string | null;
  status: string | null;
  fine_amount: number | null;
  fine_paid: boolean;
  days_overdue: number;
  fine_estimate: number;
}

export interface UserProfile {
  user: User;
  transactions: Loan[];
  summary: { total_transactions: number; currently_issued: number; total_fine_paid: number };
}

export interface LoginLog {
  id: number;
  librarian_id: string | null;
  librarian_name: string | null;
  login_time: string | null;
  logout_time: string | null;
}

export interface Stats {
  total_books: number;
  total_users: number;
  total_librarians: number;
  active_issued: number;
  overdue_count: number;
  total_fine_collected: number;
}

interface Series {
  labels: string[];
  values: number[];
}

export interface Analytics {
  status_breakdown: Record<string, number>;
  circulation_trend: Series;
  fines_trend: Series;
  branch_books: Record<string, number>;
  branch_users: Record<string, number>;
  top_books: { book_id: string; title: string; count: number }[];
}

export interface BookRequest {
  id: number;
  title: string;
  author: string | null;
  branch_code: string;
  copies: number;
  librarian_name: string;
  librarian_remark: string | null;
  admin_remark: string | null;
  status: "Pending" | "Approved" | "Rejected" | "Fulfilled";
  created_at: string;
}

export interface Newspaper {
  id: number;
  name: string;
  language: string;
  published_on: string;
  headline: string | null;
  link: string | null;
}

export interface Payment {
  id: number;
  loan_id: string;
  user_id: string;
  user_name: string;
  amount: number;
  method: string;
  reference: string | null;
  status: "Submitted" | "Verified" | "Rejected";
  created_at: string;
}

export interface Dashboard {
  user: User;
  loans: Loan[];
  pending_fine: number;
  accruing_fine: number;
  payments: Payment[];
}

export interface PaymentOptions {
  amount: number;
  upi_link: string | null;
  qr: string | null;
  bank: Record<string, string> | null;
}

export interface Resources {
  topic: string;
  items: { title: string; authors: string; year: string; url: string }[];
}

export interface Contest {
  id: number;
  title: string;
  description: string | null;
  prize: string;
  starts_at: string;
  ends_at: string;
  state: "Upcoming" | "Open" | "Closed";
  question_count: number;
  entries: number;
  attempted: boolean;
  my_score: number | null;
  winner: string | null;
}

export interface Question {
  text: string;
  options: string[];
  answer: number;
}

export interface Post {
  id: number;
  author_name: string;
  kind: string;
  title: string;
  body: string;
  status: "Pending" | "Approved" | "Rejected";
  remark: string | null;
  created_at: string;
  has_file: boolean;
  mine: boolean;
  likes: number;
  liked: boolean;
  comments: { id: number; author_name: string; body: string; can_delete: boolean }[];
}
