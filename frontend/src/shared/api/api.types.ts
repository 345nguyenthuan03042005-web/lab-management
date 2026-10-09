export type ApiPage<T> = { count: number; next: string | null; previous: string | null; results: T[] };
export type CurrentUser = { id: number; username: string; full_name: string; email: string; is_staff: boolean };
export type Equipment = { id: number; code: string; name: string; status: string; lab_name: string; category_name: string };
export type Borrowing = {
  id: number; code: string; equipment: number; equipment_name: string; equipment_code: string;
  borrower: number; borrower_username: string; borrow_date: string; due_date: string;
  purpose: string; notes: string; status: string; status_display: string; requested_at: string;
};
export type DashboardData = {
  stats: { requests: number; pending: number; active: number; overdue: number; equipment: number; available_equipment: number };
  status_distribution: { status: string; total: number }[];
  monthly_requests: { month: string; total: number }[];
  recent_borrowings: Borrowing[];
};
