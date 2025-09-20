import re
from typing import Any

from openai import OpenAI

from config.settings import settings


class EmailCategorizationAgent:
    def __init__(self):
        self.client = OpenAI(api_key=settings.OPENAI_API_KEY)
        self.refund_keywords = [
            "refund",
            "return",
            "money back",
            "cancel order",
            "dispute",
            "chargeback",
            "reverse payment",
            "reimburse",
            "credit back",
        ]
        self.question_keywords = [
            "how",
            "what",
            "where",
            "when",
            "why",
            "can you",
            "could you",
            "help",
            "support",
            "question",
            "inquiry",
            "information",
        ]

    def categorize_email(self, email_data: dict[str, Any]) -> tuple[str, str, str]:
        """
        Categorize email into: question, refund, or other
        Returns: (category, importance_level, reasoning)
        """
        subject = email_data.get("subject", "").lower()
        body = email_data.get("body", "").lower()
        combined_text = f"{subject} {body}"

        category = self._quick_categorize(combined_text)

        if category == "uncertain":
            category = self._ai_categorize(email_data)

        importance_level = self._assess_importance(email_data, category)
        reasoning = self._get_reasoning(email_data, category)

        return category, importance_level, reasoning

    def _quick_categorize(self, text: str) -> str:
        refund_score = sum(1 for keyword in self.refund_keywords if keyword in text)
        question_score = sum(1 for keyword in self.question_keywords if keyword in text)

        order_pattern = r"order\s*(?:id|number)?\s*[:\#]?\s*([a-zA-Z0-9\-]+)"
        has_order_id = bool(re.search(order_pattern, text, re.IGNORECASE))

        if refund_score > 0 or has_order_id:
            return "refund"
        elif question_score > 1:
            return "question"
        elif any(word in text for word in ["spam", "advertisement", "promotion", "unsubscribe"]):
            return "other"
        else:
            return "uncertain"

    def _ai_categorize(self, email_data: dict[str, Any]) -> str:
        prompt = f"""
        Analyze this customer email and categorize it into one of three categories:

        1. "question" - Customer is asking for information, help, or support
        2. "refund" - Customer wants a refund, return, or is disputing a charge
        3. "other" - Spam, nonsense, irrelevant, or unclear emails

        Email Subject: {email_data.get("subject", "No subject")}
        Email Body: {email_data.get("body", "No body")}

        Respond with only one word: question, refund, or other
        """

        try:
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo", messages=[{"role": "user", "content": prompt}], max_tokens=10, temperature=0.1
            )

            category = response.choices[0].message.content.strip().lower()
            if category in ["question", "refund", "other"]:
                return category
            else:
                return "other"

        except Exception as e:
            print(f"AI categorization failed: {e}")
            return "other"

    def _assess_importance(self, email_data: dict[str, Any], category: str) -> str:
        subject = email_data.get("subject", "").lower()
        body = email_data.get("body", "").lower()
        combined_text = f"{subject} {body}"

        high_priority_keywords = [
            "urgent",
            "emergency",
            "asap",
            "immediately",
            "critical",
            "angry",
            "frustrated",
            "disappointed",
            "legal action",
            "lawsuit",
            "complaint",
            "escalate",
            "manager",
            "supervisor",
        ]

        medium_priority_keywords = [
            "soon",
            "quickly",
            "important",
            "need help",
            "issue",
            "problem",
            "concern",
            "worried",
            "confused",
        ]

        if any(keyword in combined_text for keyword in high_priority_keywords):
            return "high"
        elif any(keyword in combined_text for keyword in medium_priority_keywords):
            return "medium"
        elif category == "refund":
            return "medium"
        else:
            return "low"

    def _get_reasoning(self, email_data: dict[str, Any], category: str) -> str:
        subject = email_data.get("subject", "")

        if category == "refund":
            return f"Categorized as refund based on subject: '{subject}' and content analysis"
        elif category == "question":
            return f"Categorized as question based on inquiry patterns in: '{subject}'"
        else:
            return "Categorized as other - may be spam, irrelevant, or unclear content"

    def extract_order_id(self, text: str) -> str:
        patterns = [
            r"order\s*(?:id|number|#)?\s*[:\#]?\s*([a-zA-Z0-9\-]+)",
            r"order\s+([a-zA-Z0-9\-]+)",
            r"(?:id|number)\s*[:\#]?\s*([a-zA-Z0-9\-]+)",
            r"\#([a-zA-Z0-9\-]+)",
            r"([A-Z]{2,}[0-9]{3,})",
            r"([0-9]{3,})",
        ]

        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                order_id = match.group(1).strip()
                if len(order_id) >= 1 and not order_id.isspace():
                    return order_id

        return ""
