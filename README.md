# Customer Support Email Agent

An intelligent email automation system that connects to Gmail, categorizes incoming customer emails, and responds automatically using AI — handling questions, refund requests, and more.

## Features

- **Gmail Integration** — OAuth 2.0 authentication for secure Gmail access
- **Smart Categorization** — Automatically classifies emails into questions, refund requests, or other
- **RAG-Powered Q&A** — Answers customer questions using a vector knowledge base (ChromaDB)
- **Refund Automation** — Validates orders and processes refund approvals automatically
- **Real-time Monitoring** — Continuously polls inbox every 30 seconds for new emails
- **REST API** — FastAPI endpoints for managing orders, knowledge base, and Gmail connection

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python, FastAPI |
| Database | PostgreSQL, Alembic |
| AI / LLM | OpenAI GPT-3.5 |
| Vector Store | ChromaDB |
| Email | Gmail API (OAuth 2.0) |

## How It Works

```
Incoming Email
     │
     ▼
Gmail API polling (every 30s)
     │
     ▼
AI Categorization
  ├── Question    → RAG search → auto-reply
  ├── Refund      → Order validation → approve/reject
  └── Other       → logged / ignored
```

## Quick Start

### 1. Clone & install

```bash
git clone <repository-url>
cd email-agent
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Set up the database

```bash
createdb email_agent
alembic upgrade head
```

### 3. Configure environment

Create a `.env` file in the project root:

```env
DATABASE_URL=postgresql://user:pass@localhost:5432/email_agent

GOOGLE_CLIENT_ID=your-client-id
GOOGLE_CLIENT_SECRET=your-client-secret
GOOGLE_REDIRECT_URI=http://localhost:8000/auth/callback

OPENAI_API_KEY=your-openai-key
```

### 4. Run

```bash
python main.py
```

The API will be available at `http://localhost:8000`.

## API Reference

### Gmail

```bash
# Get OAuth URL to connect a Gmail account
GET /connect/url
```

### Orders

```bash
# Add an order (used for refund validation)
POST /orders
{
  "order_id": "ORD123",
  "customer_email": "customer@example.com",
  "amount": "99.99"
}
```

### Knowledge Base

```bash
# Add a knowledge entry for Q&A
POST /knowledge
{
  "title": "Shipping Policy",
  "content": "We offer free shipping on orders over $50.",
  "category": "shipping"
}
```

## Testing

To test refund processing, send an email with the subject:

> **Test Refund Request for Order ID 123**

This triggers the refund flow for order `123`. Make sure the order exists in the database first.
