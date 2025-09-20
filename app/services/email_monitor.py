import asyncio
from typing import Any

from sqlalchemy.orm import Session

from app.agents.categorization_agent import EmailCategorizationAgent
from app.agents.rag_agent import RAGAgent
from app.agents.refund_agent import RefundAgent
from app.models.models import GmailAccount
from app.services.gmail_service import GmailService
from config.database import SessionLocal
from config.logging import LoggerMixin


class EmailMonitorService(LoggerMixin):
    def __init__(self, check_interval: int = 30):
        self.gmail_service = GmailService()
        self.categorization_agent = EmailCategorizationAgent()
        self.rag_agent = RAGAgent()
        self.refund_agent = RefundAgent()
        self.check_interval = check_interval
        self.is_monitoring = False
        self.monitored_accounts = []

    async def start_monitoring(self):
        self.is_monitoring = True
        self.logger.info("Starting email monitoring service...")

        while self.is_monitoring:
            try:
                await self.check_emails()
                await asyncio.sleep(self.check_interval)
            except Exception as e:
                self.logger.error(f"Error in email monitoring loop: {e}")
                await asyncio.sleep(60)

    async def stop_monitoring(self):
        self.is_monitoring = False
        self.logger.info("Stopping email monitoring service...")

    async def check_emails(self):
        db = SessionLocal()
        try:
            accounts = db.query(GmailAccount).filter(GmailAccount.is_active).all()
            self.monitored_accounts = accounts

            for account in accounts:
                try:
                    await self.process_account_emails(account, db)
                except Exception as e:
                    self.logger.error(f"Error processing emails for account {account.email}: {e}")

        except Exception as e:
            self.logger.error(f"Error checking emails: {e}")
        finally:
            db.close()

    async def process_account_emails(self, account: GmailAccount, db: Session):
        try:
            emails = self.gmail_service.get_unread_emails(account, db)

            for email_data in emails:
                await self.process_single_email(email_data, account, db)

        except Exception as e:
            self.logger.error(f"Error processing account emails for {account.email}: {e}")

    async def process_single_email(self, email_data: dict[str, Any], account: GmailAccount, db: Session):
        try:
            from_email = self._extract_email(email_data.get("from", ""))
            if from_email.lower() == account.email.lower():
                self.logger.info(f"Skipping email from self: {from_email}")
                return

            self.logger.info(
                f"Processing email from {email_data.get('from')} with subject: {email_data.get('subject')}"
            )

            self.gmail_service.mark_as_read(account, email_data.get("id"), db)

            category, importance_level, reasoning = self.categorization_agent.categorize_email(email_data)
            self.logger.info(f"Email categorized as: {category}")

            if category == "refund":
                result = self.refund_agent.process_refund_request(email_data, db)
                if result["needs_reply"]:
                    self._send_reply(email_data, account, result["response_message"], db)

            elif category == "question":
                self.rag_agent.initialize_knowledge_base(db)
                question = f"{email_data.get('subject', '')} {email_data.get('body', '')}"
                result = self.rag_agent.answer_question(question, db)
                if result["can_answer"]:
                    self._send_reply(email_data, account, result["answer"], db)

        except Exception as e:
            self.logger.error(f"Error processing single email: {e}")

    def _send_reply(self, email_data: dict[str, Any], account: GmailAccount, message: str, db: Session):
        try:
            from_email = self._extract_email(email_data.get("from", ""))
            success = self.gmail_service.send_reply(
                account=account,
                thread_id=email_data.get("thread_id"),
                to_email=from_email,
                subject=email_data.get("subject", ""),
                body=message,
                db=db,
            )
            if success:
                self.logger.info(f"Reply sent to {from_email}")
            else:
                self.logger.error(f"Failed to send reply to {from_email}")
        except Exception as e:
            self.logger.error(f"Error sending reply: {e}")

    def _extract_email(self, from_field: str) -> str:
        import re

        match = re.search(r"([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})", from_field)
        return match.group(1) if match else from_field
