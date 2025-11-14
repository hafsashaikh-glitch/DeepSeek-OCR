"""
FastAPI application for OCR-as-a-Service platform
"""
from fastapi import FastAPI, File, UploadFile, Depends, HTTPException, Header, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import Optional, List
from datetime import datetime
import time
import os
import base64
from pathlib import Path

from database import (
    get_db, User, UsageLog, Transaction, 
    PRICING, TIER_LIMITS, verify_password, 
    hash_password, generate_api_key
)

app = FastAPI(
    title="OCR-as-a-Service API",
    description="Professional OCR API powered by DeepSeek-OCR",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create necessary directories
UPLOAD_DIR = Path("/vercel/sandbox/uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

STATIC_DIR = Path("/vercel/sandbox/static")
STATIC_DIR.mkdir(exist_ok=True)

TEMPLATES_DIR = Path("/vercel/sandbox/templates")
TEMPLATES_DIR.mkdir(exist_ok=True)

# Mount static files
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


# Authentication dependency
async def verify_api_key(x_api_key: str = Header(...), db: Session = Depends(get_db)):
    """Verify API key and return user"""
    user = db.query(User).filter(User.api_key == x_api_key).first()
    if not user:
        raise HTTPException(status_code=401, detail="Invalid API key")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is inactive")
    return user


def log_usage(db: Session, user: User, endpoint: str, credits_used: float, 
              file_size: int = None, processing_time: float = None, 
              status: str = "success", error_message: str = None):
    """Log API usage"""
    log = UsageLog(
        user_id=user.id,
        api_key=user.api_key,
        endpoint=endpoint,
        credits_used=credits_used,
        file_size=file_size,
        processing_time=processing_time,
        status=status,
        error_message=error_message
    )
    db.add(log)
    db.commit()


def check_credits(user: User, required_credits: float):
    """Check if user has enough credits"""
    if user.credits < required_credits:
        raise HTTPException(
            status_code=402,
            detail=f"Insufficient credits. Required: {required_credits}, Available: {user.credits}"
        )


def deduct_credits(db: Session, user: User, credits: float):
    """Deduct credits from user account"""
    user.credits -= credits
    db.commit()


# Mock OCR function (replace with actual DeepSeek-OCR integration)
def perform_ocr(file_path: str, prompt: str = "<image>\nFree OCR.") -> dict:
    """
    Perform OCR on image/document
    This is a mock function - integrate with DeepSeek-OCR for production
    """
    # TODO: Integrate with DeepSeek-OCR model
    # For now, return mock data
    return {
        "text": f"[OCR Result] This is a mock OCR result for {file_path}. "
                "In production, this would contain the actual extracted text from the document.",
        "confidence": 0.95,
        "processing_time": 1.2,
        "model": "DeepSeek-OCR",
        "prompt_used": prompt
    }


@app.get("/", response_class=HTMLResponse)
async def root():
    """Serve landing page"""
    html_file = TEMPLATES_DIR / "index.html"
    if html_file.exists():
        return html_file.read_text()
    return """
    <html>
        <head><title>OCR-as-a-Service</title></head>
        <body>
            <h1>OCR-as-a-Service API</h1>
            <p>Visit <a href="/docs">/docs</a> for API documentation</p>
        </body>
    </html>
    """


@app.post("/api/v1/register")
async def register(
    request: Request,
    db: Session = Depends(get_db)
):
    """Register a new user"""
    form = await request.form()
    email = form.get("email")
    username = form.get("username")
    password = form.get("password")
    
    if not email or not username or not password:
        raise HTTPException(status_code=400, detail="Missing required fields")
    
    # Check if user exists
    existing_user = db.query(User).filter(
        (User.email == email) | (User.username == username)
    ).first()
    
    if existing_user:
        raise HTTPException(status_code=400, detail="User already exists")
    
    # Create new user
    new_user = User(
        email=email,
        username=username,
        hashed_password=hash_password(password),
        api_key=generate_api_key(),
        credits=100.0,  # Free credits on signup
        tier="free"
    )
    
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    return {
        "message": "User registered successfully",
        "api_key": new_user.api_key,
        "credits": new_user.credits,
        "tier": new_user.tier
    }


@app.post("/api/v1/login")
async def login(
    request: Request,
    db: Session = Depends(get_db)
):
    """Login and get API key"""
    form = await request.form()
    email = form.get("email")
    password = form.get("password")
    
    if not email or not password:
        raise HTTPException(status_code=400, detail="Missing email or password")
    
    user = db.query(User).filter(User.email == email).first()
    
    if not user or not verify_password(password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Update last login
    user.last_login = datetime.utcnow()
    db.commit()
    
    return {
        "message": "Login successful",
        "api_key": user.api_key,
        "credits": user.credits,
        "tier": user.tier,
        "username": user.username
    }


@app.get("/api/v1/account")
async def get_account(user: User = Depends(verify_api_key), db: Session = Depends(get_db)):
    """Get account information"""
    # Get usage stats
    total_usage = db.query(UsageLog).filter(UsageLog.user_id == user.id).count()
    total_credits_used = sum([log.credits_used for log in db.query(UsageLog).filter(UsageLog.user_id == user.id).all()])
    
    return {
        "username": user.username,
        "email": user.email,
        "credits": user.credits,
        "tier": user.tier,
        "total_requests": total_usage,
        "total_credits_used": total_credits_used,
        "created_at": user.created_at,
        "tier_limits": TIER_LIMITS[user.tier]
    }


@app.post("/api/v1/ocr/image")
async def ocr_image(
    file: UploadFile = File(...),
    prompt: Optional[str] = "<image>\nFree OCR.",
    user: User = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """
    Extract text from an image
    Cost: 1 credit per image
    """
    start_time = time.time()
    credits_required = PRICING["ocr_image"]
    
    # Check credits
    check_credits(user, credits_required)
    
    # Check file size
    file_content = await file.read()
    file_size = len(file_content)
    max_size = TIER_LIMITS[user.tier]["max_file_size_mb"] * 1024 * 1024
    
    if file_size > max_size:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Max size: {TIER_LIMITS[user.tier]['max_file_size_mb']}MB"
        )
    
    # Save file temporarily
    file_path = UPLOAD_DIR / f"{user.id}_{int(time.time())}_{file.filename}"
    with open(file_path, "wb") as f:
        f.write(file_content)
    
    try:
        # Perform OCR
        result = perform_ocr(str(file_path), prompt)
        processing_time = time.time() - start_time
        
        # Deduct credits
        deduct_credits(db, user, credits_required)
        
        # Log usage
        log_usage(db, user, "ocr_image", credits_required, file_size, processing_time)
        
        # Clean up
        os.remove(file_path)
        
        return {
            "success": True,
            "result": result,
            "credits_used": credits_required,
            "credits_remaining": user.credits,
            "processing_time": processing_time
        }
    
    except Exception as e:
        # Log error
        log_usage(db, user, "ocr_image", 0, file_size, time.time() - start_time, "error", str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/ocr/document")
async def ocr_document(
    file: UploadFile = File(...),
    output_format: str = "markdown",
    user: User = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """
    Convert document to markdown/text
    Cost: 2 credits per page
    """
    start_time = time.time()
    credits_required = PRICING["ocr_pdf"]
    
    check_credits(user, credits_required)
    
    file_content = await file.read()
    file_size = len(file_content)
    
    file_path = UPLOAD_DIR / f"{user.id}_{int(time.time())}_{file.filename}"
    with open(file_path, "wb") as f:
        f.write(file_content)
    
    try:
        prompt = "<image>\n<|grounding|>Convert the document to markdown."
        result = perform_ocr(str(file_path), prompt)
        processing_time = time.time() - start_time
        
        deduct_credits(db, user, credits_required)
        log_usage(db, user, "ocr_document", credits_required, file_size, processing_time)
        
        os.remove(file_path)
        
        return {
            "success": True,
            "result": result,
            "output_format": output_format,
            "credits_used": credits_required,
            "credits_remaining": user.credits,
            "processing_time": processing_time
        }
    
    except Exception as e:
        log_usage(db, user, "ocr_document", 0, file_size, time.time() - start_time, "error", str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/ocr/invoice")
async def extract_invoice(
    file: UploadFile = File(...),
    user: User = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """
    Extract structured data from invoices/receipts
    Cost: 1.5 credits per invoice
    """
    start_time = time.time()
    credits_required = PRICING["invoice_extract"]
    
    check_credits(user, credits_required)
    
    file_content = await file.read()
    file_size = len(file_content)
    
    file_path = UPLOAD_DIR / f"{user.id}_{int(time.time())}_{file.filename}"
    with open(file_path, "wb") as f:
        f.write(file_content)
    
    try:
        prompt = "<image>\n<|grounding|>Extract invoice details: vendor, date, total, items."
        result = perform_ocr(str(file_path), prompt)
        processing_time = time.time() - start_time
        
        # Mock structured data
        structured_data = {
            "vendor": "Example Corp",
            "invoice_number": "INV-12345",
            "date": "2025-11-14",
            "total": 1234.56,
            "items": [
                {"description": "Product A", "quantity": 2, "price": 500.00},
                {"description": "Product B", "quantity": 1, "price": 234.56}
            ],
            "raw_text": result["text"]
        }
        
        deduct_credits(db, user, credits_required)
        log_usage(db, user, "extract_invoice", credits_required, file_size, processing_time)
        
        os.remove(file_path)
        
        return {
            "success": True,
            "data": structured_data,
            "credits_used": credits_required,
            "credits_remaining": user.credits,
            "processing_time": processing_time
        }
    
    except Exception as e:
        log_usage(db, user, "extract_invoice", 0, file_size, time.time() - start_time, "error", str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/ocr/business-card")
async def scan_business_card(
    file: UploadFile = File(...),
    user: User = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """
    Extract contact information from business cards
    Cost: 1 credit per card
    """
    start_time = time.time()
    credits_required = PRICING["business_card"]
    
    check_credits(user, credits_required)
    
    file_content = await file.read()
    file_size = len(file_content)
    
    file_path = UPLOAD_DIR / f"{user.id}_{int(time.time())}_{file.filename}"
    with open(file_path, "wb") as f:
        f.write(file_content)
    
    try:
        prompt = "<image>\n<|grounding|>Extract contact information: name, title, company, email, phone."
        result = perform_ocr(str(file_path), prompt)
        processing_time = time.time() - start_time
        
        # Mock structured data
        contact_data = {
            "name": "John Doe",
            "title": "CEO",
            "company": "Tech Solutions Inc.",
            "email": "john.doe@techsolutions.com",
            "phone": "+1-555-0123",
            "website": "www.techsolutions.com",
            "raw_text": result["text"]
        }
        
        deduct_credits(db, user, credits_required)
        log_usage(db, user, "scan_business_card", credits_required, file_size, processing_time)
        
        os.remove(file_path)
        
        return {
            "success": True,
            "contact": contact_data,
            "credits_used": credits_required,
            "credits_remaining": user.credits,
            "processing_time": processing_time
        }
    
    except Exception as e:
        log_usage(db, user, "scan_business_card", 0, file_size, time.time() - start_time, "error", str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/usage")
async def get_usage(
    limit: int = 50,
    user: User = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """Get usage history"""
    logs = db.query(UsageLog).filter(
        UsageLog.user_id == user.id
    ).order_by(UsageLog.timestamp.desc()).limit(limit).all()
    
    return {
        "total_logs": len(logs),
        "logs": [
            {
                "endpoint": log.endpoint,
                "credits_used": log.credits_used,
                "status": log.status,
                "timestamp": log.timestamp,
                "processing_time": log.processing_time
            }
            for log in logs
        ]
    }


@app.get("/api/v1/pricing")
async def get_pricing():
    """Get pricing information"""
    return {
        "pricing": PRICING,
        "tiers": TIER_LIMITS,
        "currency": "credits"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.utcnow()}


if __name__ == "__main__":
    import uvicorn
    print("🚀 Starting OCR-as-a-Service API...")
    print("📖 API Documentation: http://localhost:8000/docs")
    print("🔑 Demo API Key: Check database.py output")
    uvicorn.run(app, host="0.0.0.0", port=8000)
