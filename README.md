# Customer Support Email Agent

Automatic email processing system with Gmail integration for customer support automation.

## Core Features

- **Gmail Integration**: OAuth 2.0 connection to Gmail accounts
- **Smart Categorization**: Automatic email classification (questions, refunds, other)
- **Question Answering**: RAG-powered responses using knowledge base
- **Refund Processing**: Order validation and automatic refund approval
- **Real-time Monitoring**: Continuous email processing with 30s intervals

## Tech Stack

Python • FastAPI • PostgreSQL • OpenAI GPT-3.5 • ChromaDB • Gmail API

## Quick Setup

```bash
# Clone and setup
git clone <repository-url>
cd email-agent
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Database
createdb email_agent
alembic upgrade head

# Environment (.env file)
DATABASE_URL=postgresql://user:pass@localhost:5432/email_agent
GOOGLE_CLIENT_ID=your-client-id
GOOGLE_CLIENT_SECRET=your-client-secret
GOOGLE_REDIRECT_URI=http://localhost:8000/auth/callback
OPENAI_API_KEY=your-openai-key

# Run
python main.py
```

## Usage

```bash
# Connect Gmail
curl http://localhost:8000/connect/url

# Add test order
curl -X POST http://localhost:8000/orders \
  -H "Content-Type: application/json" \
  -d '{"order_id": "ORD123", "customer_email": "test@example.com", "amount": "99.99"}'

# Add knowledge
curl -X POST http://localhost:8000/knowledge \
  -H "Content-Type: application/json" \
  -d '{"title": "Shipping", "content": "Free shipping over $50", "category": "shipping"}'
```

## Testing

Send email with subject: **"Test Refund Request for Order ID 123"** to test refund processing.
*Note: Currently filters by "Test Refund Request for Order" - can be expanded later.*

## How It Works

1. **Email Received** → Gmail API monitoring
2. **Categorization** → AI classifies email type
3. **Processing** → RAG answers questions / validates refunds
4. **Response** → Automatic reply sent via Gmail