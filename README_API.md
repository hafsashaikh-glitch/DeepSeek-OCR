# OCR-as-a-Service API

🚀 **Professional Document Processing API powered by DeepSeek-OCR**

Transform documents into data with our powerful OCR API. Extract text, process invoices, scan business cards, and digitize documents at scale.

## 🌟 Features

- **Document OCR**: Convert images and PDFs to text or markdown
- **Invoice Extraction**: Extract structured data from invoices and receipts
- **Business Card Scanning**: Extract contact information automatically
- **Batch Processing**: Process multiple documents efficiently
- **Credit-Based Pricing**: Pay only for what you use
- **Multiple Tiers**: Free, Pro, and Enterprise plans

## 🚀 Quick Start

### 1. Installation

```bash
# Install dependencies
pip install -r requirements-api.txt

# Initialize database
python3 database.py

# Start the server
python3 app.py
```

The API will be available at `http://localhost:8000`

### 2. Get Your API Key

**Option A: Use Demo Account**
- Email: `demo@ocrservice.com`
- Password: `demo123`
- API Key: Check the output when running `database.py`

**Option B: Register New Account**
```bash
curl -X POST "http://localhost:8000/api/v1/register" \
  -d "username=yourname&email=your@email.com&password=yourpassword"
```

### 3. Make Your First Request

```bash
curl -X POST "http://localhost:8000/api/v1/ocr/image" \
  -H "X-API-Key: YOUR_API_KEY" \
  -F "file=@document.jpg"
```

## 📚 API Endpoints

### Authentication

#### Register
```http
POST /api/v1/register
Content-Type: application/x-www-form-urlencoded

username=john&email=john@example.com&password=secret123
```

#### Login
```http
POST /api/v1/login
Content-Type: application/x-www-form-urlencoded

email=john@example.com&password=secret123
```

### OCR Services

#### Image OCR
Extract text from images (JPG, PNG, etc.)

```http
POST /api/v1/ocr/image
X-API-Key: YOUR_API_KEY
Content-Type: multipart/form-data

file: [image file]
prompt: "<image>\nFree OCR." (optional)
```

**Cost**: 1 credit per image

**Response**:
```json
{
  "success": true,
  "result": {
    "text": "Extracted text content...",
    "confidence": 0.95,
    "processing_time": 1.2,
    "model": "DeepSeek-OCR"
  },
  "credits_used": 1.0,
  "credits_remaining": 99.0,
  "processing_time": 1.2
}
```

#### Document OCR
Convert documents to markdown or text

```http
POST /api/v1/ocr/document
X-API-Key: YOUR_API_KEY
Content-Type: multipart/form-data

file: [document file]
output_format: "markdown" (optional)
```

**Cost**: 2 credits per page

#### Invoice Extraction
Extract structured data from invoices

```http
POST /api/v1/ocr/invoice
X-API-Key: YOUR_API_KEY
Content-Type: multipart/form-data

file: [invoice image/pdf]
```

**Cost**: 1.5 credits per invoice

**Response**:
```json
{
  "success": true,
  "data": {
    "vendor": "Example Corp",
    "invoice_number": "INV-12345",
    "date": "2025-11-14",
    "total": 1234.56,
    "items": [...]
  },
  "credits_used": 1.5,
  "credits_remaining": 97.5
}
```

#### Business Card Scanning
Extract contact information from business cards

```http
POST /api/v1/ocr/business-card
X-API-Key: YOUR_API_KEY
Content-Type: multipart/form-data

file: [business card image]
```

**Cost**: 1 credit per card

### Account Management

#### Get Account Info
```http
GET /api/v1/account
X-API-Key: YOUR_API_KEY
```

**Response**:
```json
{
  "username": "john",
  "email": "john@example.com",
  "credits": 100.0,
  "tier": "free",
  "total_requests": 5,
  "total_credits_used": 5.0,
  "tier_limits": {
    "max_file_size_mb": 5,
    "max_batch_size": 10,
    "rate_limit_per_minute": 10
  }
}
```

#### Get Usage History
```http
GET /api/v1/usage?limit=50
X-API-Key: YOUR_API_KEY
```

#### Get Pricing
```http
GET /api/v1/pricing
```

## 💰 Pricing

### Tiers

| Tier | Price | Credits | Max File Size | Rate Limit |
|------|-------|---------|---------------|------------|
| **Free** | $0/month | 100 | 5MB | 10/min |
| **Pro** | $49/month | 10,000 | 50MB | 100/min |
| **Enterprise** | Custom | Unlimited | 500MB | 1000/min |

### Per-Use Pricing

| Service | Credits |
|---------|---------|
| Image OCR | 1.0 |
| PDF OCR (per page) | 2.0 |
| Invoice Extraction | 1.5 |
| Business Card | 1.0 |
| Batch Processing | 0.8 (20% discount) |

## 🔧 Integration Examples

### Python
```python
import requests

API_KEY = "your_api_key_here"
API_URL = "http://localhost:8000"

# Upload and process image
with open("document.jpg", "rb") as f:
    response = requests.post(
        f"{API_URL}/api/v1/ocr/image",
        headers={"X-API-Key": API_KEY},
        files={"file": f}
    )
    
result = response.json()
print(result["result"]["text"])
```

### JavaScript (Node.js)
```javascript
const FormData = require('form-data');
const fs = require('fs');
const axios = require('axios');

const apiKey = 'your_api_key_here';
const apiUrl = 'http://localhost:8000';

const formData = new FormData();
formData.append('file', fs.createReadStream('document.jpg'));

axios.post(`${apiUrl}/api/v1/ocr/image`, formData, {
  headers: {
    'X-API-Key': apiKey,
    ...formData.getHeaders()
  }
}).then(response => {
  console.log(response.data.result.text);
});
```

### cURL
```bash
curl -X POST "http://localhost:8000/api/v1/ocr/image" \
  -H "X-API-Key: your_api_key_here" \
  -F "file=@document.jpg"
```

## 🎯 Use Cases

1. **Document Digitization**: Convert paper documents to searchable text
2. **Invoice Processing**: Automate invoice data extraction for accounting
3. **Business Card Management**: Build contact databases from business cards
4. **Receipt Scanning**: Extract data from receipts for expense tracking
5. **Form Processing**: Extract data from filled forms
6. **Archive Digitization**: Convert historical documents to digital format

## 🔒 Security

- API keys are required for all requests
- All data is transmitted over HTTPS (in production)
- Files are processed and immediately deleted
- No data is stored permanently without consent

## 📊 Rate Limits

Rate limits are based on your tier:
- **Free**: 10 requests/minute
- **Pro**: 100 requests/minute
- **Enterprise**: 1000 requests/minute

## 🐛 Error Handling

The API uses standard HTTP status codes:

- `200`: Success
- `400`: Bad request (invalid parameters)
- `401`: Unauthorized (invalid API key)
- `402`: Payment required (insufficient credits)
- `403`: Forbidden (account inactive)
- `413`: Payload too large (file size exceeded)
- `429`: Too many requests (rate limit exceeded)
- `500`: Internal server error

## 📖 Documentation

- **Interactive API Docs**: http://localhost:8000/docs
- **Web Interface**: http://localhost:8000
- **Health Check**: http://localhost:8000/health

## 🚀 Deployment

### Production Deployment

1. Set up environment variables:
```bash
export DATABASE_URL="postgresql://user:pass@host/db"
export SECRET_KEY="your-secret-key"
```

2. Use a production ASGI server:
```bash
gunicorn app:app -w 4 -k uvicorn.workers.UvicornWorker
```

3. Set up HTTPS with nginx or similar
4. Configure rate limiting and monitoring

## 💡 Tips

1. **Batch Processing**: Use batch endpoints for multiple documents to save credits
2. **Optimize Images**: Compress images before upload to reduce processing time
3. **Cache Results**: Cache OCR results to avoid reprocessing
4. **Monitor Usage**: Check your usage regularly to avoid running out of credits

## 🤝 Support

- **Email**: support@ocrservice.com
- **Documentation**: http://localhost:8000/docs
- **Issues**: Create an issue on GitHub

## 📝 License

This project is licensed under the MIT License.

## 🙏 Acknowledgments

Powered by [DeepSeek-OCR](https://github.com/deepseek-ai/DeepSeek-OCR) - an advanced OCR model for document processing.

---

**Start earning money with your OCR API today!** 🚀💰
