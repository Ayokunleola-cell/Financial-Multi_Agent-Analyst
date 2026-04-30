from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
import uuid
from datetime import datetime
from app.core.database import Base

class Integration(Base):
    __tablename__ = "integrations"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    organization_id = Column(String, index=True, nullable=False) # In a real app, ForeignKey("organizations.id")
    provider = Column(String, nullable=False) # e.g., 'quickbooks', 'salesforce'
    name = Column(String, nullable=True)
    status = Column(String, default="disconnected") # disconnected, connected, error
    
    # Encrypted credentials (JSON string of access_token, refresh_token, etc.)
    encrypted_credentials = Column(Text, nullable=True)
    
    # Sync Metadata
    last_sync_at = Column(DateTime, nullable=True)
    settings = Column(Text, nullable=True) # JSON string of additional settings
    
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
