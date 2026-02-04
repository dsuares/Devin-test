import { AuthResponse, User, Property, Payment, DashboardData, TenantDashboardData, UserRole, PaymentType } from './types';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

class ApiClient {
  private token: string | null = null;

  constructor() {
    this.token = localStorage.getItem('token');
  }

  setToken(token: string | null) {
    this.token = token;
    if (token) {
      localStorage.setItem('token', token);
    } else {
      localStorage.removeItem('token');
    }
  }

  getToken(): string | null {
    return this.token;
  }

  private async request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
    const headers: HeadersInit = {
      'Content-Type': 'application/json',
      ...options.headers,
    };

    if (this.token) {
      (headers as Record<string, string>)['Authorization'] = `Bearer ${this.token}`;
    }

    const response = await fetch(`${API_URL}${endpoint}`, {
      ...options,
      headers,
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'An error occurred' }));
      throw new Error(error.detail || 'An error occurred');
    }

    return response.json();
  }

  async signup(email: string, username: string, password: string): Promise<AuthResponse> {
    const response = await this.request<AuthResponse>('/api/auth/signup', {
      method: 'POST',
      body: JSON.stringify({ email, username, password }),
    });
    this.setToken(response.access_token);
    return response;
  }

  async login(email: string, password: string): Promise<AuthResponse> {
    const response = await this.request<AuthResponse>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    });
    this.setToken(response.access_token);
    return response;
  }

  async getMe(): Promise<User> {
    return this.request<User>('/api/auth/me');
  }

  async setRole(role: UserRole): Promise<User> {
    return this.request<User>('/api/user/role', {
      method: 'POST',
      body: JSON.stringify({ role }),
    });
  }

  async createProperty(name: string, address: string, splitUtilities: boolean): Promise<Property> {
    return this.request<Property>('/api/properties', {
      method: 'POST',
      body: JSON.stringify({ name, address, split_utilities: splitUtilities }),
    });
  }

  async listProperties(): Promise<{ properties: Property[] }> {
    return this.request<{ properties: Property[] }>('/api/properties');
  }

  async getMyProperties(): Promise<{ properties: Property[] }> {
    return this.request<{ properties: Property[] }>('/api/properties/my');
  }

  async getProperty(propertyId: number): Promise<Property> {
    return this.request<Property>(`/api/properties/${propertyId}`);
  }

  async joinProperty(propertyId: number): Promise<Property> {
    return this.request<Property>('/api/properties/join', {
      method: 'POST',
      body: JSON.stringify({ property_id: propertyId }),
    });
  }

  async createPayment(
    amount: number,
    paymentType: PaymentType,
    month: string,
    paymentMethod: string,
    notes: string | null,
    isPartial: boolean
  ): Promise<Payment> {
    return this.request<Payment>('/api/payments', {
      method: 'POST',
      body: JSON.stringify({
        amount,
        payment_type: paymentType,
        month,
        payment_method: paymentMethod,
        notes,
        is_partial: isPartial,
      }),
    });
  }

  async getPendingPayments(propertyId: number): Promise<{ payments: Payment[] }> {
    return this.request<{ payments: Payment[] }>(`/api/payments/pending/${propertyId}`);
  }

  async getMyPayments(): Promise<{ payments: Payment[] }> {
    return this.request<{ payments: Payment[] }>('/api/payments/my');
  }

  async acceptPayment(paymentId: number): Promise<Payment> {
    return this.request<Payment>('/api/payments/accept', {
      method: 'POST',
      body: JSON.stringify({ payment_id: paymentId }),
    });
  }

  async rejectPayment(paymentId: number): Promise<Payment> {
    return this.request<Payment>(`/api/payments/reject/${paymentId}`, {
      method: 'POST',
    });
  }

  async getLandlordDashboard(propertyId: number): Promise<DashboardData> {
    return this.request<DashboardData>(`/api/dashboard/landlord/${propertyId}`);
  }

  async getTenantDashboard(): Promise<TenantDashboardData> {
    return this.request<TenantDashboardData>('/api/dashboard/tenant');
  }

  logout() {
    this.setToken(null);
  }
}

export const api = new ApiClient();
