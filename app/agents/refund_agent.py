from typing import Any

from sqlalchemy.orm import Session

from app.agents.categorization_agent import EmailCategorizationAgent
from app.models.models import EmailConversation, NotFoundRefundRequest, Order, RefundRequest


class RefundAgent:
    def __init__(self):
        self.categorization_agent = EmailCategorizationAgent()

    def process_refund_request(self, email_data: dict[str, Any], db: Session) -> dict[str, Any]:
        """
        Process a refund request email
        Returns: {
            "action": str,  # "request_order_id", "process_refund", "order_not_found", "invalid_request"
            "response_message": str,
            "order_id": str,
            "needs_reply": bool
        }
        """
        customer_email = self._extract_email(email_data.get("from", ""))
        email_body = email_data.get("body", "")
        subject = email_data.get("subject", "")

        order_id = self.categorization_agent.extract_order_id(f"{subject} {email_body}")

        if not order_id:
            return self._handle_missing_order_id()

        order = db.query(Order).filter(Order.order_id == order_id).first()

        if order:
            return self._process_valid_refund(order, email_data, customer_email, db)
        else:
            return self._handle_invalid_order_id(order_id, email_data, customer_email, db)

    def _handle_missing_order_id(self) -> dict[str, Any]:
        response_message = """
Hello,

Thank you for contacting us regarding your refund request.

To process your refund, we need your order ID. You can find this in:
- Your order confirmation email
- Your account order history
- Your receipt

Please reply with your order ID and we'll be happy to help you with your refund.

Best regards,
Customer Support Team
        """.strip()

        return {"action": "request_order_id", "response_message": response_message, "order_id": "", "needs_reply": True}

    def _process_valid_refund(
        self, order: Order, email_data: dict[str, Any], customer_email: str, db: Session
    ) -> dict[str, Any]:
        existing_refund = db.query(RefundRequest).filter(RefundRequest.order_id == order.order_id).first()

        if existing_refund:
            response_message = f"""
Hello,

Thank you for your email. We have already received your refund request for order {order.order_id}.

Current status: {existing_refund.status}

If your refund was approved, it will be processed within 3 business days. You will receive a confirmation email once the refund has been processed.

If you have any questions, please don't hesitate to contact us.

Best regards,
Customer Support Team
            """.strip()
        else:
            refund_request = RefundRequest(
                order_id=order.order_id,
                customer_email=customer_email,
                status="approved",
                gmail_message_id=email_data.get("id"),
            )
            db.add(refund_request)

            order.refund_requested = True
            db.commit()

            response_message = f"""
Hello,

Thank you for your refund request for order {order.order_id}.

We have approved your refund and it will be processed within 3 business days. You will receive a confirmation email once the refund has been completed.

The refund amount of {order.amount} will be credited back to your original payment method.

If you have any questions, please don't hesitate to contact us.

Best regards,
Customer Support Team
            """.strip()

        return {
            "action": "process_refund",
            "response_message": response_message,
            "order_id": order.order_id,
            "needs_reply": True,
        }

    def _handle_invalid_order_id(
        self, order_id: str, email_data: dict[str, Any], customer_email: str, db: Session
    ) -> dict[str, Any]:
        existing_attempt = (
            db.query(NotFoundRefundRequest)
            .filter(
                NotFoundRefundRequest.customer_email == customer_email,
                NotFoundRefundRequest.requested_order_id == order_id,
            )
            .first()
        )

        if existing_attempt:
            existing_attempt.attempt_count += 1
            existing_attempt.message_content = email_data.get("body", "")
            db.commit()

            response_message = f"""
Hello,

We've checked our records again, but we still cannot find order {order_id} in our system.

This might be because:
- The order ID was entered incorrectly
- The order was placed with a different email address
- The order was placed on a different website

Please double-check your order confirmation email or receipt for the correct order ID. If you continue to have trouble, please contact us with any other order details you have (such as the date of purchase or the last 4 digits of the card used).

Best regards,
Customer Support Team
            """.strip()

        else:
            not_found_request = NotFoundRefundRequest(
                customer_email=customer_email,
                requested_order_id=order_id,
                message_content=email_data.get("body", ""),
                gmail_message_id=email_data.get("id"),
            )
            db.add(not_found_request)
            db.commit()

            response_message = f"""
Hello,

Thank you for your refund request. However, we cannot find order {order_id} in our system.

Please check that you have entered the correct order ID. You can find your order ID in:
- Your order confirmation email
- Your account order history
- Your receipt

If you believe this order ID is correct, please reply with additional details such as:
- The date you placed the order
- The email address used for the order
- The last 4 digits of the payment method used

We're here to help resolve this for you.

Best regards,
Customer Support Team
            """.strip()

        return {
            "action": "order_not_found",
            "response_message": response_message,
            "order_id": order_id,
            "needs_reply": True,
        }

    def _extract_email(self, from_field: str) -> str:
        import re

        match = re.search(r"([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})", from_field)
        return match.group(1) if match else from_field

    def handle_follow_up_message(
        self, email_data: dict[str, Any], conversation: EmailConversation, db: Session
    ) -> dict[str, Any]:
        customer_email = self._extract_email(email_data.get("from", ""))
        email_body = email_data.get("body", "")
        subject = email_data.get("subject", "")

        order_id = self.categorization_agent.extract_order_id(f"{subject} {email_body}")

        if order_id:
            order = db.query(Order).filter(Order.order_id == order_id).first()
            if order:
                return self._process_valid_refund(order, email_data, customer_email, db)
            else:
                return self._handle_invalid_order_id(order_id, email_data, customer_email, db)
        else:
            not_found_request = NotFoundRefundRequest(
                customer_email=customer_email,
                requested_order_id="",
                message_content=email_body,
                gmail_message_id=email_data.get("id"),
            )
            db.add(not_found_request)
            db.commit()

            response_message = """
Hello,

Thank you for your message. To help you with your refund request, we still need your order ID.

Please check your order confirmation email or receipt and reply with your order ID so we can assist you.

Best regards,
Customer Support Team
            """.strip()

            return {
                "action": "invalid_request",
                "response_message": response_message,
                "order_id": "",
                "needs_reply": True,
            }
