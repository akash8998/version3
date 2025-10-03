from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
import uuid
from enum import Enum

class VehicleType(str, Enum):
    CAR = "Car"
    TRUCK = "Truck"
    VAN = "Van"
    BIKE = "Bike"
    BUS = "Bus"

class BookingStatus(str, Enum):
    PENDING = "Pending"
    CONFIRMED = "Confirmed"
    IN_PROGRESS = "In Progress"
    COMPLETED = "Completed"
    CANCELLED = "Cancelled"

class Vehicle(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    registration_number: str
    vehicle_type: VehicleType
    make: str
    model: str
    year: int
    capacity: Optional[str] = None
    is_available: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class Driver(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    first_name: str
    last_name: str
    license_number: str
    phone_number: str
    email: Optional[str] = None
    address: Optional[str] = None
    is_available: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class Booking(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    customer_name: str
    customer_phone: str
    vehicle_id: str
    driver_id: Optional[str] = None
    pickup_location: str
    drop_location: str
    booking_date: datetime
    pickup_time: datetime
    status: BookingStatus = BookingStatus.PENDING
    notes: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class VehicleCreate(BaseModel):
    registration_number: str
    vehicle_type: VehicleType
    make: str
    model: str
    year: int
    capacity: Optional[str] = None

class DriverCreate(BaseModel):
    first_name: str
    last_name: str
    license_number: str
    phone_number: str
    email: Optional[str] = None
    address: Optional[str] = None

class BookingCreate(BaseModel):
    customer_name: str
    customer_phone: str
    vehicle_id: str
    driver_id: Optional[str] = None
    pickup_location: str
    drop_location: str
    booking_date: datetime
    pickup_time: datetime
    notes: Optional[str] = None