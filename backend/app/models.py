from pydantic import BaseModel, EmailStr
from typing import Optional, List
from enum import Enum
from datetime import datetime


class UserRole(str, Enum):
    LANDLORD = "landlord"
    TENANT = "tenant"


class PaymentType(str, Enum):
    RENT = "rent"
    UTILITY = "utility"


class PaymentStatus(str, Enum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


class UserCreate(BaseModel):
    email: str
    username: str
    password: str


class UserLogin(BaseModel):
    email: str
    password: str


class UserResponse(BaseModel):
    id: int
    email: str
    username: str
    role: Optional[UserRole] = None
    property_id: Optional[int] = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse


class SetRoleRequest(BaseModel):
    role: UserRole


class PropertyCreate(BaseModel):
    name: str
    address: str
    split_utilities: bool = False


class PropertyResponse(BaseModel):
    id: int
    name: str
    address: str
    split_utilities: bool
    landlord_ids: List[int]
    tenant_ids: List[int]


class PropertyListResponse(BaseModel):
    properties: List[PropertyResponse]


class JoinPropertyRequest(BaseModel):
    property_id: int


class PaymentCreate(BaseModel):
    amount: float
    payment_type: PaymentType
    month: str  # Format: "YYYY-MM"
    payment_method: str
    notes: Optional[str] = None
    is_partial: bool = False


class PaymentResponse(BaseModel):
    id: int
    tenant_id: int
    tenant_username: str
    property_id: int
    amount: float
    payment_type: PaymentType
    month: str
    payment_method: str
    notes: Optional[str]
    is_partial: bool
    status: PaymentStatus
    created_at: str


class PaymentListResponse(BaseModel):
    payments: List[PaymentResponse]


class AcceptPaymentRequest(BaseModel):
    payment_id: int


class MonthlyEarning(BaseModel):
    month: str
    rent_total: float
    utility_total: float
    total: float


class TenantMonthlyEarning(BaseModel):
    tenant_id: int
    tenant_username: str
    month: str
    rent: float
    utility: float


class DashboardData(BaseModel):
    monthly_earnings: List[MonthlyEarning]
    tenant_earnings: List[TenantMonthlyEarning]
    utility_breakdown: List[TenantMonthlyEarning]
    property: PropertyResponse


class TenantDashboardData(BaseModel):
    payments: List[PaymentResponse]
    monthly_summary: List[MonthlyEarning]
    property: Optional[PropertyResponse]
