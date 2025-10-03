from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List
from datetime import datetime
import uuid
from enum import Enum

class UserRole(str, Enum):
    ADMIN = "Admin"
    OWNER = "Owner"
    COMPANY = "Company"
    EMPLOYEE = "Employee"

class User(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    first_name: str
    last_name: str
    email: EmailStr
    mobile_number: str
    password: str  # Will be hashed
    role: UserRole
    address: Optional[str] = None
    allowed_ip: Optional[str] = None
    is_active: bool = True
    is_online: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    last_login: Optional[datetime] = None

class UserCreate(BaseModel):
    first_name: str
    last_name: str
    email: EmailStr
    mobile_number: str
    password: str
    confirm_password: str
    role: UserRole
    address: Optional[str] = None
    allowed_ip: Optional[str] = None

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: str
    first_name: str
    last_name: str
    email: str
    mobile_number: str
    role: UserRole
    address: Optional[str]
    is_active: bool
    is_online: bool
    created_at: datetime
    last_login: Optional[datetime]

class Role(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    description: Optional[str] = None
    permissions: List[str] = []
    created_at: datetime = Field(default_factory=datetime.utcnow)

class RoleCreate(BaseModel):
    name: str
    description: Optional[str] = None
    permissions: List[str] = []