from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from typing import List
from collections import defaultdict

from app.models import (
    UserCreate, UserLogin, UserResponse, TokenResponse, SetRoleRequest,
    PropertyCreate, PropertyResponse, PropertyListResponse, JoinPropertyRequest,
    PaymentCreate, PaymentResponse, PaymentListResponse, AcceptPaymentRequest,
    DashboardData, TenantDashboardData, MonthlyEarning, TenantMonthlyEarning,
    UserRole, PaymentStatus, PaymentType
)
from app.auth import create_access_token, get_current_user
import os
from dotenv import load_dotenv

load_dotenv('.env.local')

if os.getenv('SUPABASE_URL') and os.getenv('SUPABASE_KEY'):
    from app.supabase_db import db, User, Property, Payment
else:
    from app.database import db, User, Property, Payment

app = FastAPI()

# Disable CORS. Do not remove this for full-stack development.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)


def user_to_response(user: User) -> UserResponse:
    return UserResponse(
        id=user.id,
        email=user.email,
        username=user.username,
        role=user.role,
        property_id=user.property_id
    )


def property_to_response(prop: Property) -> PropertyResponse:
    return PropertyResponse(
        id=prop.id,
        name=prop.name,
        address=prop.address,
        split_utilities=prop.split_utilities,
        landlord_ids=prop.landlord_ids,
        tenant_ids=prop.tenant_ids
    )


def payment_to_response(payment: Payment) -> PaymentResponse:
    tenant = db.get_user_by_id(payment.tenant_id)
    return PaymentResponse(
        id=payment.id,
        tenant_id=payment.tenant_id,
        tenant_username=tenant.username if tenant else "Unknown",
        property_id=payment.property_id,
        amount=payment.amount,
        payment_type=payment.payment_type,
        month=payment.month,
        payment_method=payment.payment_method,
        notes=payment.notes,
        is_partial=payment.is_partial,
        status=payment.status,
        created_at=payment.created_at
    )


@app.get("/healthz")
async def healthz():
    return {"status": "ok"}


# Authentication endpoints
@app.post("/api/auth/signup", response_model=TokenResponse)
async def signup(user_data: UserCreate):
    try:
        user = db.create_user(user_data.email, user_data.username, user_data.password)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    
    access_token = create_access_token(data={"sub": user.id})
    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        user=user_to_response(user)
    )


@app.post("/api/auth/login", response_model=TokenResponse)
async def login(user_data: UserLogin):
    user = db.get_user_by_email(user_data.email)
    if not user or not db.verify_password(user_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password"
        )
    
    access_token = create_access_token(data={"sub": user.id})
    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        user=user_to_response(user)
    )


@app.get("/api/auth/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    return user_to_response(current_user)


# Role management
@app.post("/api/user/role", response_model=UserResponse)
async def set_role(role_data: SetRoleRequest, current_user: User = Depends(get_current_user)):
    user = db.set_user_role(current_user.id, role_data.role)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user_to_response(user)


# Property endpoints
@app.post("/api/properties", response_model=PropertyResponse)
async def create_property(prop_data: PropertyCreate, current_user: User = Depends(get_current_user)):
    if current_user.role != UserRole.LANDLORD:
        raise HTTPException(status_code=403, detail="Only landlords can create properties")
    
    prop = db.create_property(
        prop_data.name,
        prop_data.address,
        prop_data.split_utilities,
        current_user.id
    )
    return property_to_response(prop)


@app.get("/api/properties", response_model=PropertyListResponse)
async def list_properties(current_user: User = Depends(get_current_user)):
    properties = db.get_all_properties()
    return PropertyListResponse(properties=[property_to_response(p) for p in properties])


@app.get("/api/properties/my", response_model=PropertyListResponse)
async def get_my_properties(current_user: User = Depends(get_current_user)):
    if current_user.role == UserRole.LANDLORD:
        properties = db.get_landlord_properties(current_user.id)
    else:
        if current_user.property_id:
            prop = db.get_property(current_user.property_id)
            properties = [prop] if prop else []
        else:
            properties = []
    return PropertyListResponse(properties=[property_to_response(p) for p in properties])


@app.get("/api/properties/{property_id}", response_model=PropertyResponse)
async def get_property(property_id: int, current_user: User = Depends(get_current_user)):
    prop = db.get_property(property_id)
    if not prop:
        raise HTTPException(status_code=404, detail="Property not found")
    return property_to_response(prop)


@app.post("/api/properties/join", response_model=PropertyResponse)
async def join_property(join_data: JoinPropertyRequest, current_user: User = Depends(get_current_user)):
    if current_user.role == UserRole.LANDLORD:
        prop = db.join_property_as_landlord(join_data.property_id, current_user.id)
    elif current_user.role == UserRole.TENANT:
        try:
            prop = db.join_property_as_tenant(join_data.property_id, current_user.id)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
    else:
        raise HTTPException(status_code=400, detail="User role not set")
    
    if not prop:
        raise HTTPException(status_code=404, detail="Property not found")
    return property_to_response(prop)


# Payment endpoints
@app.post("/api/payments", response_model=PaymentResponse)
async def create_payment(payment_data: PaymentCreate, current_user: User = Depends(get_current_user)):
    if current_user.role != UserRole.TENANT:
        raise HTTPException(status_code=403, detail="Only tenants can submit payments")
    
    if not current_user.property_id:
        raise HTTPException(status_code=400, detail="Tenant must join a property first")
    
    payment = db.create_payment(
        tenant_id=current_user.id,
        property_id=current_user.property_id,
        amount=payment_data.amount,
        payment_type=payment_data.payment_type,
        month=payment_data.month,
        payment_method=payment_data.payment_method,
        notes=payment_data.notes,
        is_partial=payment_data.is_partial
    )
    return payment_to_response(payment)


@app.get("/api/payments/pending/{property_id}", response_model=PaymentListResponse)
async def get_pending_payments(property_id: int, current_user: User = Depends(get_current_user)):
    if current_user.role != UserRole.LANDLORD:
        raise HTTPException(status_code=403, detail="Only landlords can view pending payments")
    
    prop = db.get_property(property_id)
    if not prop or current_user.id not in prop.landlord_ids:
        raise HTTPException(status_code=403, detail="Not authorized to view this property's payments")
    
    payments = db.get_pending_payments_for_property(property_id)
    return PaymentListResponse(payments=[payment_to_response(p) for p in payments])


@app.get("/api/payments/my", response_model=PaymentListResponse)
async def get_my_payments(current_user: User = Depends(get_current_user)):
    if current_user.role != UserRole.TENANT:
        raise HTTPException(status_code=403, detail="Only tenants can view their payments")
    
    payments = db.get_payments_for_tenant(current_user.id)
    return PaymentListResponse(payments=[payment_to_response(p) for p in payments])


@app.post("/api/payments/accept", response_model=PaymentResponse)
async def accept_payment(accept_data: AcceptPaymentRequest, current_user: User = Depends(get_current_user)):
    if current_user.role != UserRole.LANDLORD:
        raise HTTPException(status_code=403, detail="Only landlords can accept payments")
    
    payment = db.get_payment(accept_data.payment_id)
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    
    prop = db.get_property(payment.property_id)
    if not prop or current_user.id not in prop.landlord_ids:
        raise HTTPException(status_code=403, detail="Not authorized to accept this payment")
    
    payment = db.accept_payment(accept_data.payment_id)
    return payment_to_response(payment)


@app.post("/api/payments/reject/{payment_id}", response_model=PaymentResponse)
async def reject_payment(payment_id: int, current_user: User = Depends(get_current_user)):
    if current_user.role != UserRole.LANDLORD:
        raise HTTPException(status_code=403, detail="Only landlords can reject payments")
    
    payment = db.get_payment(payment_id)
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    
    prop = db.get_property(payment.property_id)
    if not prop or current_user.id not in prop.landlord_ids:
        raise HTTPException(status_code=403, detail="Not authorized to reject this payment")
    
    payment = db.reject_payment(payment_id)
    return payment_to_response(payment)


# Dashboard endpoints
@app.get("/api/dashboard/landlord/{property_id}", response_model=DashboardData)
async def get_landlord_dashboard(property_id: int, current_user: User = Depends(get_current_user)):
    if current_user.role != UserRole.LANDLORD:
        raise HTTPException(status_code=403, detail="Only landlords can view landlord dashboard")
    
    prop = db.get_property(property_id)
    if not prop or current_user.id not in prop.landlord_ids:
        raise HTTPException(status_code=403, detail="Not authorized to view this property")
    
    accepted_payments = db.get_accepted_payments_for_property(property_id)
    
    # Calculate monthly earnings
    monthly_data = defaultdict(lambda: {"rent": 0.0, "utility": 0.0})
    for payment in accepted_payments:
        if payment.payment_type == PaymentType.RENT:
            monthly_data[payment.month]["rent"] += payment.amount
        else:
            monthly_data[payment.month]["utility"] += payment.amount
    
    monthly_earnings = [
        MonthlyEarning(
            month=month,
            rent_total=data["rent"],
            utility_total=data["utility"],
            total=data["rent"] + data["utility"]
        )
        for month, data in sorted(monthly_data.items())
    ]
    
    # Calculate tenant earnings
    tenant_monthly = defaultdict(lambda: defaultdict(lambda: {"rent": 0.0, "utility": 0.0}))
    for payment in accepted_payments:
        tenant = db.get_user_by_id(payment.tenant_id)
        if tenant:
            if payment.payment_type == PaymentType.RENT:
                tenant_monthly[payment.tenant_id][payment.month]["rent"] += payment.amount
            else:
                tenant_monthly[payment.tenant_id][payment.month]["utility"] += payment.amount
    
    tenant_earnings = []
    utility_breakdown = []
    for tenant_id, months in tenant_monthly.items():
        tenant = db.get_user_by_id(tenant_id)
        for month, data in sorted(months.items()):
            tenant_earnings.append(TenantMonthlyEarning(
                tenant_id=tenant_id,
                tenant_username=tenant.username if tenant else "Unknown",
                month=month,
                rent=data["rent"],
                utility=data["utility"]
            ))
            if prop.split_utilities:
                utility_breakdown.append(TenantMonthlyEarning(
                    tenant_id=tenant_id,
                    tenant_username=tenant.username if tenant else "Unknown",
                    month=month,
                    rent=0,
                    utility=data["utility"]
                ))
    
    # If utilities are not split, show monthly totals instead
    if not prop.split_utilities:
        for month, data in sorted(monthly_data.items()):
            utility_breakdown.append(TenantMonthlyEarning(
                tenant_id=0,
                tenant_username="Total",
                month=month,
                rent=0,
                utility=data["utility"]
            ))
    
    return DashboardData(
        monthly_earnings=monthly_earnings,
        tenant_earnings=tenant_earnings,
        utility_breakdown=utility_breakdown,
        property=property_to_response(prop)
    )


@app.get("/api/dashboard/tenant", response_model=TenantDashboardData)
async def get_tenant_dashboard(current_user: User = Depends(get_current_user)):
    if current_user.role != UserRole.TENANT:
        raise HTTPException(status_code=403, detail="Only tenants can view tenant dashboard")
    
    payments = db.get_payments_for_tenant(current_user.id)
    
    # Calculate monthly summary
    monthly_data = defaultdict(lambda: {"rent": 0.0, "utility": 0.0})
    for payment in payments:
        if payment.status == PaymentStatus.ACCEPTED:
            if payment.payment_type == PaymentType.RENT:
                monthly_data[payment.month]["rent"] += payment.amount
            else:
                monthly_data[payment.month]["utility"] += payment.amount
    
    monthly_summary = [
        MonthlyEarning(
            month=month,
            rent_total=data["rent"],
            utility_total=data["utility"],
            total=data["rent"] + data["utility"]
        )
        for month, data in sorted(monthly_data.items())
    ]
    
    prop = None
    if current_user.property_id:
        prop_obj = db.get_property(current_user.property_id)
        if prop_obj:
            prop = property_to_response(prop_obj)
    
    return TenantDashboardData(
        payments=[payment_to_response(p) for p in payments],
        monthly_summary=monthly_summary,
        property=prop
    )
