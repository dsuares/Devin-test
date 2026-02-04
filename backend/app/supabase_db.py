from typing import Dict, List, Optional
from app.models import UserRole, PaymentStatus, PaymentType
import bcrypt
from datetime import datetime
import os
from dotenv import load_dotenv
from supabase import create_client, Client

load_dotenv('.env.local')

SUPABASE_URL = os.getenv('SUPABASE_URL')
SUPABASE_KEY = os.getenv('SUPABASE_KEY')


class User:
    def __init__(self, id: int, email: str, username: str, hashed_password: str, role: Optional[str] = None, property_id: Optional[int] = None):
        self.id = id
        self.email = email
        self.username = username
        self.hashed_password = hashed_password
        self.role: Optional[UserRole] = UserRole(role) if role else None
        self.property_id: Optional[int] = property_id


class Property:
    def __init__(self, id: int, name: str, address: str, split_utilities: bool = False, landlord_ids: Optional[List[int]] = None, tenant_ids: Optional[List[int]] = None):
        self.id = id
        self.name = name
        self.address = address
        self.split_utilities = split_utilities
        self.landlord_ids: List[int] = landlord_ids or []
        self.tenant_ids: List[int] = tenant_ids or []


class Payment:
    def __init__(
        self,
        id: int,
        tenant_id: int,
        property_id: int,
        amount: float,
        payment_type: str,
        month: str,
        payment_method: str,
        notes: Optional[str] = None,
        is_partial: bool = False,
        status: str = "pending",
        created_at: Optional[str] = None,
    ):
        self.id = id
        self.tenant_id = tenant_id
        self.property_id = property_id
        self.amount = amount
        self.payment_type = PaymentType(payment_type)
        self.month = month
        self.payment_method = payment_method
        self.notes = notes
        self.is_partial = is_partial
        self.status = PaymentStatus(status)
        self.created_at = created_at or datetime.utcnow().isoformat()


class SupabaseDatabase:
    def __init__(self):
        if not SUPABASE_URL or not SUPABASE_KEY:
            raise ValueError("SUPABASE_URL and SUPABASE_KEY must be set in .env.local")
        self.client: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

    def create_user(self, email: str, username: str, password: str) -> User:
        existing = self.client.table('users').select('*').eq('email', email).execute()
        if existing.data:
            raise ValueError("Email already registered")
        
        password_bytes = password.encode('utf-8')
        salt = bcrypt.gensalt()
        hashed_password = bcrypt.hashpw(password_bytes, salt).decode('utf-8')
        
        result = self.client.table('users').insert({
            'email': email,
            'username': username,
            'hashed_password': hashed_password,
            'role': None,
            'property_id': None
        }).execute()
        
        user_data = result.data[0]
        return User(
            id=user_data['id'],
            email=user_data['email'],
            username=user_data['username'],
            hashed_password=user_data['hashed_password'],
            role=user_data.get('role'),
            property_id=user_data.get('property_id')
        )

    def get_user_by_email(self, email: str) -> Optional[User]:
        result = self.client.table('users').select('*').eq('email', email).execute()
        if not result.data:
            return None
        user_data = result.data[0]
        return User(
            id=user_data['id'],
            email=user_data['email'],
            username=user_data['username'],
            hashed_password=user_data['hashed_password'],
            role=user_data.get('role'),
            property_id=user_data.get('property_id')
        )

    def get_user_by_id(self, user_id: int) -> Optional[User]:
        result = self.client.table('users').select('*').eq('id', user_id).execute()
        if not result.data:
            return None
        user_data = result.data[0]
        return User(
            id=user_data['id'],
            email=user_data['email'],
            username=user_data['username'],
            hashed_password=user_data['hashed_password'],
            role=user_data.get('role'),
            property_id=user_data.get('property_id')
        )

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        password_bytes = plain_password.encode('utf-8')
        hashed_bytes = hashed_password.encode('utf-8')
        return bcrypt.checkpw(password_bytes, hashed_bytes)

    def set_user_role(self, user_id: int, role: UserRole) -> Optional[User]:
        result = self.client.table('users').update({'role': role.value}).eq('id', user_id).execute()
        if not result.data:
            return None
        return self.get_user_by_id(user_id)

    def create_property(self, name: str, address: str, split_utilities: bool, landlord_id: int) -> Property:
        result = self.client.table('properties').insert({
            'name': name,
            'address': address,
            'split_utilities': split_utilities,
            'landlord_ids': [landlord_id],
            'tenant_ids': []
        }).execute()
        
        prop_data = result.data[0]
        
        self.client.table('users').update({'property_id': prop_data['id']}).eq('id', landlord_id).execute()
        
        return Property(
            id=prop_data['id'],
            name=prop_data['name'],
            address=prop_data['address'],
            split_utilities=prop_data['split_utilities'],
            landlord_ids=prop_data.get('landlord_ids', []),
            tenant_ids=prop_data.get('tenant_ids', [])
        )

    def get_property(self, property_id: int) -> Optional[Property]:
        result = self.client.table('properties').select('*').eq('id', property_id).execute()
        if not result.data:
            return None
        prop_data = result.data[0]
        return Property(
            id=prop_data['id'],
            name=prop_data['name'],
            address=prop_data['address'],
            split_utilities=prop_data['split_utilities'],
            landlord_ids=prop_data.get('landlord_ids', []),
            tenant_ids=prop_data.get('tenant_ids', [])
        )

    def get_all_properties(self) -> List[Property]:
        result = self.client.table('properties').select('*').execute()
        return [
            Property(
                id=p['id'],
                name=p['name'],
                address=p['address'],
                split_utilities=p['split_utilities'],
                landlord_ids=p.get('landlord_ids', []),
                tenant_ids=p.get('tenant_ids', [])
            )
            for p in result.data
        ]

    def get_landlord_properties(self, landlord_id: int) -> List[Property]:
        result = self.client.table('properties').select('*').execute()
        return [
            Property(
                id=p['id'],
                name=p['name'],
                address=p['address'],
                split_utilities=p['split_utilities'],
                landlord_ids=p.get('landlord_ids', []),
                tenant_ids=p.get('tenant_ids', [])
            )
            for p in result.data
            if landlord_id in (p.get('landlord_ids') or [])
        ]

    def join_property_as_landlord(self, property_id: int, landlord_id: int) -> Optional[Property]:
        prop = self.get_property(property_id)
        if not prop:
            return None
        
        if landlord_id not in prop.landlord_ids:
            new_landlord_ids = prop.landlord_ids + [landlord_id]
            self.client.table('properties').update({'landlord_ids': new_landlord_ids}).eq('id', property_id).execute()
            self.client.table('users').update({'property_id': property_id}).eq('id', landlord_id).execute()
        
        return self.get_property(property_id)

    def join_property_as_tenant(self, property_id: int, tenant_id: int) -> Optional[Property]:
        prop = self.get_property(property_id)
        user = self.get_user_by_id(tenant_id)
        
        if not prop or not user:
            return None
        
        if user.property_id is not None:
            raise ValueError("Tenant already belongs to a property")
        
        if tenant_id not in prop.tenant_ids:
            new_tenant_ids = prop.tenant_ids + [tenant_id]
            self.client.table('properties').update({'tenant_ids': new_tenant_ids}).eq('id', property_id).execute()
            self.client.table('users').update({'property_id': property_id}).eq('id', tenant_id).execute()
        
        return self.get_property(property_id)

    def create_payment(
        self,
        tenant_id: int,
        property_id: int,
        amount: float,
        payment_type: PaymentType,
        month: str,
        payment_method: str,
        notes: Optional[str] = None,
        is_partial: bool = False,
    ) -> Payment:
        result = self.client.table('payments').insert({
            'tenant_id': tenant_id,
            'property_id': property_id,
            'amount': amount,
            'payment_type': payment_type.value,
            'month': month,
            'payment_method': payment_method,
            'notes': notes,
            'is_partial': is_partial,
            'status': PaymentStatus.PENDING.value,
            'created_at': datetime.utcnow().isoformat()
        }).execute()
        
        payment_data = result.data[0]
        return Payment(
            id=payment_data['id'],
            tenant_id=payment_data['tenant_id'],
            property_id=payment_data['property_id'],
            amount=payment_data['amount'],
            payment_type=payment_data['payment_type'],
            month=payment_data['month'],
            payment_method=payment_data['payment_method'],
            notes=payment_data.get('notes'),
            is_partial=payment_data['is_partial'],
            status=payment_data['status'],
            created_at=payment_data['created_at']
        )

    def get_payment(self, payment_id: int) -> Optional[Payment]:
        result = self.client.table('payments').select('*').eq('id', payment_id).execute()
        if not result.data:
            return None
        payment_data = result.data[0]
        return Payment(
            id=payment_data['id'],
            tenant_id=payment_data['tenant_id'],
            property_id=payment_data['property_id'],
            amount=payment_data['amount'],
            payment_type=payment_data['payment_type'],
            month=payment_data['month'],
            payment_method=payment_data['payment_method'],
            notes=payment_data.get('notes'),
            is_partial=payment_data['is_partial'],
            status=payment_data['status'],
            created_at=payment_data['created_at']
        )

    def get_pending_payments_for_property(self, property_id: int) -> List[Payment]:
        result = self.client.table('payments').select('*').eq('property_id', property_id).eq('status', PaymentStatus.PENDING.value).execute()
        return [
            Payment(
                id=p['id'],
                tenant_id=p['tenant_id'],
                property_id=p['property_id'],
                amount=p['amount'],
                payment_type=p['payment_type'],
                month=p['month'],
                payment_method=p['payment_method'],
                notes=p.get('notes'),
                is_partial=p['is_partial'],
                status=p['status'],
                created_at=p['created_at']
            )
            for p in result.data
        ]

    def get_accepted_payments_for_property(self, property_id: int) -> List[Payment]:
        result = self.client.table('payments').select('*').eq('property_id', property_id).eq('status', PaymentStatus.ACCEPTED.value).execute()
        return [
            Payment(
                id=p['id'],
                tenant_id=p['tenant_id'],
                property_id=p['property_id'],
                amount=p['amount'],
                payment_type=p['payment_type'],
                month=p['month'],
                payment_method=p['payment_method'],
                notes=p.get('notes'),
                is_partial=p['is_partial'],
                status=p['status'],
                created_at=p['created_at']
            )
            for p in result.data
        ]

    def get_payments_for_tenant(self, tenant_id: int) -> List[Payment]:
        result = self.client.table('payments').select('*').eq('tenant_id', tenant_id).execute()
        return [
            Payment(
                id=p['id'],
                tenant_id=p['tenant_id'],
                property_id=p['property_id'],
                amount=p['amount'],
                payment_type=p['payment_type'],
                month=p['month'],
                payment_method=p['payment_method'],
                notes=p.get('notes'),
                is_partial=p['is_partial'],
                status=p['status'],
                created_at=p['created_at']
            )
            for p in result.data
        ]

    def accept_payment(self, payment_id: int) -> Optional[Payment]:
        result = self.client.table('payments').update({'status': PaymentStatus.ACCEPTED.value}).eq('id', payment_id).execute()
        if not result.data:
            return None
        return self.get_payment(payment_id)

    def reject_payment(self, payment_id: int) -> Optional[Payment]:
        result = self.client.table('payments').update({'status': PaymentStatus.REJECTED.value}).eq('id', payment_id).execute()
        if not result.data:
            return None
        return self.get_payment(payment_id)


def get_database():
    if SUPABASE_URL and SUPABASE_KEY:
        return SupabaseDatabase()
    else:
        from app.database import Database
        return Database()


db = get_database()
