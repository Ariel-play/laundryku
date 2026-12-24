export type UserRole = "ADMIN" | "KASIR";

export type OrderStatus =
  | "DITERIMA"
  | "DICUCI"
  | "DIKERINGKAN"
  | "DISETRIKA"
  | "SIAP_DIAMBIL"
  | "SELESAI"
  | "DIBATALKAN";

export type PaymentMethodCode = "TUNAI" | "TRANSFER" | "EWALLET";

export interface User {
  id: number;
  full_name: string;
  username: string;
  email: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface Customer {
  id: number;
  name: string;
  phone: string;
  address: string;
  created_at: string;
  updated_at: string;
}

export interface Service {
  id: number;
  name: string;
  description: string;
  price_per_kg: number;
  estimated_hours: number;
  is_active: boolean;
  created_at?: string;
  updated_at?: string;
}

export interface OrderItem {
  id: number;
  service_id: number;
  service_name: string;
  weight_kg: number;
  unit_price: number;
  subtotal: number;
}

export interface PaymentSummary {
  id: number;
  order_id: number;
  method: PaymentMethodCode;
  amount_due: number;
  amount_paid: number;
  change_amount: number;
  status: "LUNAS" | "GAGAL";
  reference_code: string | null;
  paid_at: string;
}

export interface PaymentListItem extends PaymentSummary {
  order_code: string;
  customer_name: string;
}

export interface OrderStatusHistoryItem {
  id: number;
  from_status: string | null;
  to_status: string;
  note: string;
  changed_by: string | null;
  changed_at: string;
}

export interface AIEvaluation {
  grade: "A" | "B" | "C" | "D";
  similarity_score: number;
  notes: string;
  evaluator_name: string;
  source: "primary" | "fallback";
  attempts: number;
  created_at: string;
}

export interface Review {
  id: number;
  rating: number;
  comment: string;
  reviewer_name: string;
  created_at: string;
  evaluation: AIEvaluation | null;
}

export interface Order {
  id: number;
  order_code: string;
  tracking_token: string;
  customer_id: number;
  customer_name: string;
  customer_phone: string;
  status: OrderStatus;
  total_price: number;
  notes: string;
  created_at: string;
  updated_at: string;
  items: OrderItem[];
  payment: PaymentSummary | null;
  status_history: OrderStatusHistoryItem[];
  review: Review | null;
}

export interface PublicTrackData {
  order_code: string;
  customer_name: string;
  status: OrderStatus;
  total_price: number;
  is_paid: boolean;
  notes: string;
  created_at: string;
  updated_at: string;
  items: OrderItem[];
  status_history: OrderStatusHistoryItem[];
  review: Review | null;
}

export interface Paginated<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface StatusCountItem {
  status: string;
  count: number;
}

export interface DailyRevenueItem {
  date: string;
  total_orders: number;
  revenue: number;
}

export interface TopServiceItem {
  service_id: number;
  service_name: string;
  total_orders: number;
  total_weight_kg: number;
  total_revenue: number;
}

export interface DashboardSummary {
  today_orders: number;
  total_customers: number;
  total_revenue: number;
  active_orders: number;
  status_summary: StatusCountItem[];
  daily_revenue_7d: DailyRevenueItem[];
  top_services: TopServiceItem[];
}

export interface PublicSummaryData {
  updated_at: string;
  source: string;
  active_queue_count: number;
  queue_by_status: StatusCountItem[];
  services: Array<{
    id: number;
    name: string;
    description: string;
    price_per_kg: number;
    estimated_hours: number;
  }>;
}

export interface AuditLogSummary {
  total_requests: number;
  frequency_by_status: Record<string, number>;
  endpoints_by_status: Record<string, string[]>;
  unique_ip_count: number;
  recent_entries: Array<{
    timestamp: string;
    ip_address: string;
    endpoint: string;
    status_code: number;
  }>;
}

export interface AuditLogDbItem {
  id: number;
  ip_address: string;
  endpoint: string;
  method: string;
  status_code: number;
  user_id: number | null;
  action: string;
  detail: string;
  created_at: string;
}

export interface RetryLogEntry {
  timestamp: string;
  service_name: string;
  attempt: number;
  status: string;
  error: string | null;
  fallback_used: boolean;
}
