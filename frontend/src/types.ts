export type UserRole = 'landlord' | 'tenant';

export type PaymentType = 'rent' | 'utility';

export type PaymentStatus = 'pending' | 'accepted' | 'rejected';

export interface User {
  id: number;
  email: string;
  username: string;
  role: UserRole | null;
  property_id: number | null;
}

export interface Property {
  id: number;
  name: string;
  address: string;
  split_utilities: boolean;
  landlord_ids: number[];
  tenant_ids: number[];
}

export interface Payment {
  id: number;
  tenant_id: number;
  tenant_username: string;
  property_id: number;
  amount: number;
  payment_type: PaymentType;
  month: string;
  payment_method: string;
  notes: string | null;
  is_partial: boolean;
  status: PaymentStatus;
  created_at: string;
}

export interface MonthlyEarning {
  month: string;
  rent_total: number;
  utility_total: number;
  total: number;
}

export interface TenantMonthlyEarning {
  tenant_id: number;
  tenant_username: string;
  month: string;
  rent: number;
  utility: number;
}

export interface DashboardData {
  monthly_earnings: MonthlyEarning[];
  tenant_earnings: TenantMonthlyEarning[];
  utility_breakdown: TenantMonthlyEarning[];
  property: Property;
}

export interface TenantDashboardData {
  payments: Payment[];
  monthly_summary: MonthlyEarning[];
  property: Property | null;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}
