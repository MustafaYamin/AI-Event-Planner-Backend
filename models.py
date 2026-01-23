from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

class User(BaseModel):
    id: Optional[str] = None
    email: str
    created_at: Optional[datetime] = None

class ItineraryItem(BaseModel):
    time: str
    activity: str
    location: str
    description: Optional[str] = None
    estimated_cost: float = 0.0
    coordinates: Optional[List[float]] = None # [lat, lng]

class EventPlan(BaseModel):
    id: Optional[str] = None
    user_id: Optional[str] = None
    title: str
    description: str
    date: str
    location: str
    budget: float
    itinerary: List[ItineraryItem]
    created_at: Optional[datetime] = None

class Conversation(BaseModel):
    id: Optional[str] = None
    user_id: str
    title: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

class ConversationMessage(BaseModel):
    id: Optional[str] = None
    conversation_id: str
    role: str
    content: str
    timestamp: Optional[datetime] = None

class ConversationWithMessages(Conversation):
    messages: List[ConversationMessage]
