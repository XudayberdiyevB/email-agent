from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from config.database import Base


class GmailAccount(Base):
    __tablename__ = "gmail_accounts"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    refresh_token = Column(Text, nullable=True)
    access_token = Column(Text)
    token_expires_at = Column(DateTime)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(String, unique=True, index=True, nullable=False)
    customer_email = Column(String, nullable=False)
    amount = Column(String, nullable=False)
    status = Column(String, default="completed")
    refund_requested = Column(Boolean, default=False)
    refund_processed = Column(Boolean, default=False)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())


class UnhandledEmail(Base):
    __tablename__ = "unhandled_emails"

    id = Column(Integer, primary_key=True, index=True)
    from_email = Column(String, nullable=False)
    subject = Column(String)
    body = Column(Text)
    category = Column(String)  # 'question', 'other', 'nonsense'
    importance_level = Column(String)  # 'low', 'medium', 'high'
    gmail_message_id = Column(String, unique=True)
    created_at = Column(DateTime, default=func.now())


class RefundRequest(Base):
    __tablename__ = "refund_requests"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(String, ForeignKey("orders.order_id"))
    customer_email = Column(String, nullable=False)
    status = Column(String, default="pending")  # 'pending', 'approved', 'processed'
    gmail_message_id = Column(String)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    order = relationship("Order", backref="refund_requests")


class NotFoundRefundRequest(Base):
    __tablename__ = "not_found_refund_requests"

    id = Column(Integer, primary_key=True, index=True)
    customer_email = Column(String, nullable=False)
    requested_order_id = Column(String)
    message_content = Column(Text)
    attempt_count = Column(Integer, default=1)
    gmail_message_id = Column(String)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())


class KnowledgeBase(Base):
    __tablename__ = "knowledge_base"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    category = Column(String)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())


class EmailConversation(Base):
    __tablename__ = "email_conversations"

    id = Column(Integer, primary_key=True, index=True)
    thread_id = Column(String, nullable=False)
    customer_email = Column(String, nullable=False)
    subject = Column(String)
    category = Column(String)  # 'question', 'refund', 'other'
    status = Column(String, default="active")  # 'active', 'resolved', 'escalated'
    last_message_id = Column(String)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
