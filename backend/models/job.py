from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List
from datetime import datetime
import uuid
from enum import Enum

class JobRole(str, Enum):
    LOGISTICS = "Logistics"
    SALES = "Sales"
    BILLING = "Billing"
    DELIVERY = "Delivery"
    STORE_MANAGEMENT = "Store Management"
    INVENTORY = "Inventory"
    CUSTOMER_SERVICE = "Customer Service"

class ExperienceLevel(str, Enum):
    FRESHER = "0-1 years"
    JUNIOR = "1-3 years"
    INTERMEDIATE = "3-5 years"
    SENIOR = "5+ years"

class AvailabilityStatus(str, Enum):
    IMMEDIATE = "Immediate Joiner"
    ONE_MONTH = "1 Month Notice"
    TWO_MONTHS = "2 Months Notice"
    NEGOTIABLE = "Negotiable"

class Candidate(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    first_name: str
    last_name: str
    email: EmailStr
    phone_number: str
    current_location: str
    target_role: JobRole
    experience_years: int
    experience_level: ExperienceLevel
    key_skills: List[str] = []
    availability: AvailabilityStatus
    current_company: Optional[str] = None
    current_position: Optional[str] = None
    target_salary: Optional[str] = None
    professional_summary: Optional[str] = None
    work_experience: List[dict] = []  # List of work experience objects
    education: List[dict] = []  # List of education objects
    certifications: List[str] = []
    profile_photo: Optional[str] = None
    is_shortlisted: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class JobPosting(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    company_name: str
    job_role: JobRole
    location: str
    experience_required: ExperienceLevel
    skills_required: List[str] = []
    job_description: str
    salary_range: Optional[str] = None
    is_active: bool = True
    posted_by: str  # User ID
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class CandidateCreate(BaseModel):
    first_name: str
    last_name: str
    email: EmailStr
    phone_number: str
    current_location: str
    target_role: JobRole
    experience_years: int
    key_skills: List[str] = []
    availability: AvailabilityStatus
    current_company: Optional[str] = None
    current_position: Optional[str] = None
    target_salary: Optional[str] = None
    professional_summary: Optional[str] = None

class JobPostingCreate(BaseModel):
    title: str
    company_name: str
    job_role: JobRole
    location: str
    experience_required: ExperienceLevel
    skills_required: List[str] = []
    job_description: str
    salary_range: Optional[str] = None