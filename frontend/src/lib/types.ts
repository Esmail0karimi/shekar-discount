export interface Store {
  id: number;
  name: string;
  slug: string;
  description?: string | null;
  logo_url?: string | null;
  address?: string | null;
  lat?: number | null;
  lng?: number | null;
  phone?: string | null;
  website?: string | null;
  telegram_channel?: string | null;
  is_active: boolean;
  branch_count: number;
  last_checked_at?: string | null;
}

export interface Branch {
  id: number;
  store_id: number;
  name: string;
  address?: string | null;
  lat?: number | null;
  lng?: number | null;
  phone?: string | null;
  working_hours?: string | null;
  is_active: boolean;
}

export interface StoreDetail extends Store {
  branches: Branch[];
}

export interface Category {
  id: number;
  name: string;
  slug: string;
  icon?: string | null;
  parent_id?: number | null;
  is_active?: boolean;
}

export interface Product {
  id: number;
  name: string;
  english_name?: string | null;
  brand?: string | null;
  category_id?: number | null;
  image_url?: string | null;
  barcode?: string | null;
  weight?: number | null;
  volume?: number | null;
  unit?: string | null;
  description?: string | null;
  is_active: boolean;
  merged_into_id?: number | null;
}

export interface Discount {
  id: number;
  name: string;
  product_id?: number | null;
  store_id: number;
  branch_id?: number | null;
  old_price?: number | null;
  new_price?: number | null;
  discount_percent?: number | null;
  currency: string;
  start_date?: string | null;
  end_date?: string | null;
  status: "pending" | "active" | "expired" | "rejected";
  verification: "verified" | "unverified";
  conditions?: string | null;
  purchase_limit?: string | null;
  source_url?: string | null;
  collected_at?: string | null;
  created_at: string;
  store_name?: string | null;
  branch_name?: string | null;
  product_name?: string | null;
  product_brand?: string | null;
  computed_percent?: number | null;
}

export interface PriceRecord {
  id: number;
  product_id: number;
  store_id: number;
  branch_id?: number | null;
  price: number;
  previous_price?: number | null;
  recorded_at: string;
  source?: string | null;
  verification: "verified" | "unverified";
}

export interface PriceHistoryPoint {
  recorded_at: string;
  price: number;
  store_id: number;
  store_name: string;
  verification: "verified" | "unverified";
}

export interface DashboardStats {
  stores: number;
  branches: number;
  products: number;
  active_discounts: number;
  expired_discounts: number;
  new_discounts_24h: number;
  pending_review: number;
  sources_total: number;
  sources_error: number;
  last_collector_run?: string | null;
}

export interface ReviewItem {
  id: number;
  title: string;
  payload: string;
  image_url?: string | null;
  status: "pending" | "approved" | "rejected";
  notes?: string | null;
  created_at: string;
}

export interface AdminUser {
  id: number;
  username: string;
  full_name?: string | null;
  role: "admin" | "editor" | "viewer";
  is_active: boolean;
  created_at: string;
}

export interface CollectorRun {
  id: number;
  source_id: number;
  source_name?: string | null;
  store_name?: string | null;
  started_at: string;
  finished_at?: string | null;
  status: "success" | "partial" | "failed";
  found_count: number;
  new_count: number;
  error?: string | null;
}

export interface ReportData {
  generated_at: string;
  totals: Record<string, number>;
  per_store: {
    store_id: number;
    store_name: string;
    active_discounts: number;
    total_discounts: number;
  }[];
  top_products: {
    product_id: number;
    product_name: string;
    brand?: string | null;
    active_discounts: number;
    min_price?: number | null;
  }[];
  recent_runs: CollectorRun[];
  unverified_discounts: number;
}
