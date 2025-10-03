from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
import uuid
from enum import Enum

class FeedbackType(str, Enum):
    POSITIVE = "Positive"
    NEGATIVE = "Negative"
    NEUTRAL = "Neutral"

class Shop(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    gst_number: str
    phone_number: str
    address: str
    deals_with: List[str] = []  # Products/services they deal with
    owner_name: Optional[str] = None
    email: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    pincode: Optional[str] = None
    is_active: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class Feedback(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    shop_id: str
    user_id: str
    feedback_text: str
    feedback_type: FeedbackType
    is_recommended: bool  # yes or no option
    rating: Optional[int] = Field(None, ge=1, le=5)  # 1-5 star rating
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class ShopCreate(BaseModel):
    name: str
    gst_number: str
    phone_number: str
    address: str
    deals_with: List[str] = []
    owner_name: Optional[str] = None
    email: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    pincode: Optional[str] = None

class FeedbackCreate(BaseModel):
    shop_id: str
    feedback_text: str
    feedback_type: FeedbackType
    is_recommended: bool
    rating: Optional[int] = Field(None, ge=1, le=5)

class ShopWithFeedback(BaseModel):
    shop: Shop
    total_feedbacks: int
    average_rating: Optional[float] = None
    positive_feedbacks: int
    negative_feedbacks: int
    neutral_feedbacks: int