"""
Database models and initialization for OCR-as-a-Service platform
"""
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Boolean, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import secrets
import hashlib

DATABASE_URL = "sqlite:///./ocr_service.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class User(Base):
    """User model for authentication and billing"""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    username = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    api_key = Column(String, unique=True, index=True, nullable=False)
    credits = Column(Float, default=100.0)  # Free credits on signup
    tier = Column(String, default="free")  # free, pro, enterprise
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime, default=datetime.utcnow)


class UsageLog(Base):
    """Track API usage for billing and analytics"""
    __tablename__ = "usage_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, index=True, nullable=False)
    api_key = Column(String, index=True, nullable=False)
    endpoint = Column(String, nullable=False)
    credits_used = Column(Float, nullable=False)
    file_size = Column(Integer)  # in bytes
    processing_time = Column(Float)  # in seconds
    status = Column(String, default="success")  # success, error
    error_message = Column(Text, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)


class Transaction(Base):
    """Payment and credit purchase history"""
    __tablename__ = "transactions"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, index=True, nullable=False)
    amount = Column(Float, nullable=False)  # USD
    credits = Column(Float, nullable=False)
    transaction_type = Column(String, nullable=False)  # purchase, refund, bonus
    payment_method = Column(String)  # stripe, paypal, etc.
    payment_id = Column(String, unique=True)
    status = Column(String, default="pending")  # pending, completed, failed
    timestamp = Column(DateTime, default=datetime.utcnow)


def generate_api_key():
    """Generate a secure API key"""
    return f"ocr_{secrets.token_urlsafe(32)}"


def hash_password(password: str) -> str:
    """Hash password using SHA256"""
    return hashlib.sha256(password.encode()).hexdigest()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password against hash"""
    return hash_password(plain_password) == hashed_password


def init_db():
    """Initialize database and create tables"""
    Base.metadata.create_all(bind=engine)
    print("✅ Database initialized successfully!")


def get_db():
    """Dependency for getting database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_demo_user():
    """Create a demo user for testing"""
    db = SessionLocal()
    try:
        # Check if demo user exists
        existing_user = db.query(User).filter(User.email == "demo@ocrservice.com").first()
        if existing_user:
            print(f"Demo user already exists. API Key: {existing_user.api_key}")
            return existing_user.api_key
        
        # Create new demo user
        demo_user = User(
            email="demo@ocrservice.com",
            username="demo",
            hashed_password=hash_password("demo123"),
            api_key=generate_api_key(),
            credits=1000.0,  # Give demo user extra credits
            tier="pro"
        )
        db.add(demo_user)
        db.commit()
        db.refresh(demo_user)
        print(f"✅ Demo user created!")
        print(f"   Email: demo@ocrservice.com")
        print(f"   Password: demo123")
        print(f"   API Key: {demo_user.api_key}")
        return demo_user.api_key
    finally:
        db.close()


# Pricing configuration
PRICING = {
    "ocr_image": 1.0,  # 1 credit per image
    "ocr_pdf": 2.0,    # 2 credits per PDF page
    "batch_ocr": 0.8,  # 0.8 credits per image in batch (20% discount)
    "invoice_extract": 1.5,  # 1.5 credits per invoice
    "business_card": 1.0,  # 1 credit per business card
}

TIER_LIMITS = {
    "free": {
        "max_credits": 100,
        "max_file_size_mb": 5,
        "max_batch_size": 10,
        "rate_limit_per_minute": 10
    },
    "pro": {
        "max_credits": 10000,
        "max_file_size_mb": 50,
        "max_batch_size": 100,
        "rate_limit_per_minute": 100
    },
    "enterprise": {
        "max_credits": float('inf'),
        "max_file_size_mb": 500,
        "max_batch_size": 1000,
        "rate_limit_per_minute": 1000
    }
}


if __name__ == "__main__":
    print("Initializing OCR Service Database...")
    init_db()
    create_demo_user()
