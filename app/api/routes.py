from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.models.models import GmailAccount, KnowledgeBase, Order
from app.services.gmail_service import GmailService
from config.database import get_db

router = APIRouter()


class OrderCreate(BaseModel):
    order_id: str
    customer_email: str
    amount: str


class KnowledgeCreate(BaseModel):
    title: str
    content: str
    category: str


@router.get("/connect/url")
async def get_connection_url():
    gmail_service = GmailService()
    auth_url = gmail_service.get_authorization_url()
    return {"auth_url": auth_url}


@router.get("/api/v1/gmail/callback")
async def auth_callback(code: str, db: Session = Depends(get_db)):
    gmail_service = GmailService()
    try:
        result = gmail_service.exchange_code_for_tokens(code, db)
        return {"success": True, "message": "Gmail account connected successfully", "account": result}
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to connect Gmail account: {str(e)}") from e


@router.get("/accounts")
async def get_accounts(db: Session = Depends(get_db)):
    accounts = db.query(GmailAccount).filter(GmailAccount.is_active).all()
    return [
        {"id": account.id, "email": account.email, "created_at": account.created_at, "is_active": account.is_active}
        for account in accounts
    ]


@router.post("/accounts/{account_id}/disconnect")
async def disconnect_account(account_id: int, db: Session = Depends(get_db)):
    account = db.query(GmailAccount).filter(GmailAccount.id == account_id).first()
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")

    account.is_active = False
    db.commit()

    return {"success": True, "message": "Account disconnected successfully"}


@router.get("/orders")
async def get_orders(db: Session = Depends(get_db)):
    orders = db.query(Order).order_by(Order.created_at.desc()).limit(50).all()
    return [
        {
            "id": order.id,
            "order_id": order.order_id,
            "customer_email": order.customer_email,
            "amount": order.amount,
            "status": order.status,
            "refund_requested": order.refund_requested,
            "refund_processed": order.refund_processed,
            "created_at": order.created_at,
        }
        for order in orders
    ]


@router.post("/orders")
async def create_order(order: OrderCreate, db: Session = Depends(get_db)):
    existing_order = db.query(Order).filter(Order.order_id == order.order_id).first()
    if existing_order:
        raise HTTPException(status_code=400, detail="Order ID already exists")

    new_order = Order(order_id=order.order_id, customer_email=order.customer_email, amount=order.amount)
    db.add(new_order)
    db.commit()
    db.refresh(new_order)

    return {"success": True, "message": "Order created successfully", "order_id": new_order.order_id}


@router.get("/knowledge")
async def get_knowledge_items(db: Session = Depends(get_db)):
    items = db.query(KnowledgeBase).filter(KnowledgeBase.is_active).all()
    return [
        {
            "id": item.id,
            "title": item.title,
            "content": item.content,
            "category": item.category,
            "created_at": item.created_at,
        }
        for item in items
    ]


@router.post("/knowledge")
async def create_knowledge_item(knowledge: KnowledgeCreate, db: Session = Depends(get_db)):
    from app.agents.rag_agent import RAGAgent

    rag_agent = RAGAgent()
    success = rag_agent.add_knowledge_item(knowledge.title, knowledge.content, knowledge.category, db)

    if success:
        return {"success": True, "message": "Knowledge item created successfully"}
    else:
        raise HTTPException(status_code=500, detail="Failed to create knowledge item")
