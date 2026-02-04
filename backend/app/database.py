from typing import Dict, List, Optional
from app.models import UserRole, PaymentStatus, PaymentType
import bcrypt
from datetime import datetime


class User:
    def __init__(self, id: int, email: str, username: str, hashed_password: str):
        self.id = id
        self.email = email
        self.username = username
        self.hashed_password = hashed_password
        self.role: Optional[UserRole] = None
        self.property_id: Optional[int] = None


class Property:
    def __init__(self, id: int, name: str, address: str, split_utilities: bool = False):
        self.id = id
        self.name = name
        self.address = address
        self.split_utilities = split_utilities
        self.landlord_ids: List[int] = []
        self.tenant_ids: List[int] = []


class Payment:
    def __init__(
        self,
        id: int,
        tenant_id: int,
        property_id: int,
        amount: float,
        payment_type: PaymentType,
        month: str,
        payment_method: str,
        notes: Optional[str] = None,
        is_partial: bool = False,
    ):
        self.id = id
        self.tenant_id = tenant_id
        self.property_id = property_id
        self.amount = amount
        self.payment_type = payment_type
        self.month = month
        self.payment_method = payment_method
        self.notes = notes
        self.is_partial = is_partial
        self.status = PaymentStatus.PENDING
        self.created_at = datetime.utcnow().isoformat()


class Database:
    def __init__(self):
        self.users: Dict[int, User] = {}
        self.users_by_email: Dict[str, User] = {}
        self.properties: Dict[int, Property] = {}
        self.payments: Dict[int, Payment] = {}
        self.user_id_counter = 1
        self.property_id_counter = 1
        self.payment_id_counter = 1

    def create_user(self, email: str, username: str, password: str) -> User:
        if email in self.users_by_email:
            raise ValueError("Email already registered")
        
        # Hash password using bcrypt directly
        password_bytes = password.encode('utf-8')
        salt = bcrypt.gensalt()
        hashed_password = bcrypt.hashpw(password_bytes, salt).decode('utf-8')
        user = User(self.user_id_counter, email, username, hashed_password)
        self.users[self.user_id_counter] = user
        self.users_by_email[email] = user
        self.user_id_counter += 1
        return user

    def get_user_by_email(self, email: str) -> Optional[User]:
        return self.users_by_email.get(email)

    def get_user_by_id(self, user_id: int) -> Optional[User]:
        return self.users.get(user_id)

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        # Verify password using bcrypt directly
        password_bytes = plain_password.encode('utf-8')
        hashed_bytes = hashed_password.encode('utf-8')
        return bcrypt.checkpw(password_bytes, hashed_bytes)

    def set_user_role(self, user_id: int, role: UserRole) -> Optional[User]:
        user = self.users.get(user_id)
        if user:
            user.role = role
        return user

    def create_property(self, name: str, address: str, split_utilities: bool, landlord_id: int) -> Property:
        prop = Property(self.property_id_counter, name, address, split_utilities)
        prop.landlord_ids.append(landlord_id)
        self.properties[self.property_id_counter] = prop
        
        user = self.users.get(landlord_id)
        if user:
            user.property_id = self.property_id_counter
        
        self.property_id_counter += 1
        return prop

    def get_property(self, property_id: int) -> Optional[Property]:
        return self.properties.get(property_id)

    def get_all_properties(self) -> List[Property]:
        return list(self.properties.values())

    def get_landlord_properties(self, landlord_id: int) -> List[Property]:
        return [p for p in self.properties.values() if landlord_id in p.landlord_ids]

    def join_property_as_landlord(self, property_id: int, landlord_id: int) -> Optional[Property]:
        prop = self.properties.get(property_id)
        if prop and landlord_id not in prop.landlord_ids:
            prop.landlord_ids.append(landlord_id)
            user = self.users.get(landlord_id)
            if user:
                user.property_id = property_id
        return prop

    def join_property_as_tenant(self, property_id: int, tenant_id: int) -> Optional[Property]:
        prop = self.properties.get(property_id)
        user = self.users.get(tenant_id)
        
        if prop and user:
            # Check if tenant is already in another property
            if user.property_id is not None:
                raise ValueError("Tenant already belongs to a property")
            
            if tenant_id not in prop.tenant_ids:
                prop.tenant_ids.append(tenant_id)
                user.property_id = property_id
        return prop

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
        payment = Payment(
            self.payment_id_counter,
            tenant_id,
            property_id,
            amount,
            payment_type,
            month,
            payment_method,
            notes,
            is_partial,
        )
        self.payments[self.payment_id_counter] = payment
        self.payment_id_counter += 1
        return payment

    def get_payment(self, payment_id: int) -> Optional[Payment]:
        return self.payments.get(payment_id)

    def get_pending_payments_for_property(self, property_id: int) -> List[Payment]:
        return [
            p for p in self.payments.values()
            if p.property_id == property_id and p.status == PaymentStatus.PENDING
        ]

    def get_accepted_payments_for_property(self, property_id: int) -> List[Payment]:
        return [
            p for p in self.payments.values()
            if p.property_id == property_id and p.status == PaymentStatus.ACCEPTED
        ]

    def get_payments_for_tenant(self, tenant_id: int) -> List[Payment]:
        return [p for p in self.payments.values() if p.tenant_id == tenant_id]

    def accept_payment(self, payment_id: int) -> Optional[Payment]:
        payment = self.payments.get(payment_id)
        if payment:
            payment.status = PaymentStatus.ACCEPTED
        return payment

    def reject_payment(self, payment_id: int) -> Optional[Payment]:
        payment = self.payments.get(payment_id)
        if payment:
            payment.status = PaymentStatus.REJECTED
        return payment


# Global database instance
db = Database()
