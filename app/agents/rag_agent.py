from typing import Any

from openai import OpenAI
from sqlalchemy.orm import Session

import chromadb
from app.models.models import KnowledgeBase
from chromadb.utils import embedding_functions
from config.settings import settings


class RAGAgent:
    def __init__(self):
        self.client = OpenAI(api_key=settings.OPENAI_API_KEY)
        self.chroma_client = chromadb.PersistentClient(path="./chromadb")
        self.openai_ef = embedding_functions.OpenAIEmbeddingFunction(
            api_key=settings.OPENAI_API_KEY, model_name="text-embedding-ada-002"
        )
        self.collection = self.chroma_client.get_or_create_collection(
            name="knowledge_base", embedding_function=self.openai_ef
        )

    def initialize_knowledge_base(self, db: Session):
        knowledge_items = db.query(KnowledgeBase).filter(KnowledgeBase.is_active).all()

        if not knowledge_items:
            default_knowledge = [
                {
                    "title": "Shipping Policy",
                    "content": "We offer free shipping on orders over $50. Standard shipping takes 3-5 business days. Express shipping takes 1-2 business days and costs $15. International shipping is available and takes 7-14 business days.",
                    "category": "shipping",
                },
                {
                    "title": "Return Policy",
                    "content": "You can return items within 30 days of purchase. Items must be in original condition with tags attached. Return shipping is free for defective items, but customer pays return shipping for other returns.",
                    "category": "returns",
                },
                {
                    "title": "Product Warranty",
                    "content": "All products come with a 1-year manufacturer warranty. This covers defects in materials and workmanship. Warranty does not cover normal wear and tear or damage from misuse.",
                    "category": "warranty",
                },
                {
                    "title": "Account Management",
                    "content": "You can update your account information by logging into your account and going to the 'My Account' section. You can change your password, shipping address, and payment methods there.",
                    "category": "account",
                },
                {
                    "title": "Order Tracking",
                    "content": "Once your order ships, you'll receive a tracking number via email. You can track your package on our website or directly on the carrier's website. Orders typically ship within 1-2 business days.",
                    "category": "tracking",
                },
            ]

            for item in default_knowledge:
                kb_item = KnowledgeBase(title=item["title"], content=item["content"], category=item["category"])
                db.add(kb_item)

            db.commit()
            knowledge_items = db.query(KnowledgeBase).filter(KnowledgeBase.is_active).all()

        documents = []
        metadatas = []
        ids = []

        for item in knowledge_items:
            documents.append(f"{item.title}\n\n{item.content}")
            metadatas.append({"id": item.id, "title": item.title, "category": item.category})
            ids.append(str(item.id))

        try:
            existing_count = self.collection.count()
            if existing_count == 0:
                self.collection.add(documents=documents, metadatas=metadatas, ids=ids)
        except Exception as e:
            print(f"Error initializing knowledge base: {e}")

    def answer_question(self, question: str, db: Session) -> dict[str, Any]:
        """
        Answer a customer question using RAG
        Returns: {
            "answer": str,
            "confidence": float,
            "sources": List[str],
            "can_answer": bool
        }
        """
        try:
            results = self.collection.query(query_texts=[question], n_results=3)

            if not results["documents"] or not results["documents"][0]:
                return {"answer": "", "confidence": 0.0, "sources": [], "can_answer": False}

            context_docs = results["documents"][0]
            context = "\n\n".join(context_docs)

            prompt = f"""
            You are a helpful customer service agent. Use the provided context to answer the customer's question.
            If the context doesn't contain enough information to answer the question, say so honestly.

            Context:
            {context}

            Customer Question: {question}

            Instructions:
            - Provide a helpful, accurate answer based on the context
            - Be concise but complete
            - If you can't answer based on the context, say "I don't have enough information to answer that question accurately."
            - Don't make up information not in the context

            Answer:
            """

            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo", messages=[{"role": "user", "content": prompt}], max_tokens=300, temperature=0.3
            )

            answer = response.choices[0].message.content.strip()

            confidence = self._assess_confidence(answer, context_docs)

            sources = []
            if results["metadatas"] and results["metadatas"][0]:
                sources = [meta["title"] for meta in results["metadatas"][0]]

            can_answer = confidence > 0.6 and "don't have enough information" not in answer.lower()

            return {"answer": answer, "confidence": confidence, "sources": sources, "can_answer": can_answer}

        except Exception as e:
            print(f"Error in RAG answer generation: {e}")
            return {"answer": "", "confidence": 0.0, "sources": [], "can_answer": False}

    def _assess_confidence(self, answer: str, context_docs: list[str]) -> float:
        if "don't have enough information" in answer.lower():
            return 0.2

        if "i'm not sure" in answer.lower() or "might" in answer.lower():
            return 0.4

        answer_lower = answer.lower()
        context_lower = " ".join(context_docs).lower()

        answer_words = set(answer_lower.split())
        context_words = set(context_lower.split())

        overlap = len(answer_words.intersection(context_words))
        answer_length = len(answer_words)

        if answer_length == 0:
            return 0.0

        overlap_ratio = overlap / answer_length

        if overlap_ratio > 0.3:
            return min(0.9, 0.6 + overlap_ratio)
        else:
            return 0.5

    def add_knowledge_item(self, title: str, content: str, category: str, db: Session) -> bool:
        try:
            kb_item = KnowledgeBase(title=title, content=content, category=category)
            db.add(kb_item)
            db.commit()
            db.refresh(kb_item)

            self.collection.add(
                documents=[f"{title}\n\n{content}"],
                metadatas=[{"id": kb_item.id, "title": title, "category": category}],
                ids=[str(kb_item.id)],
            )

            return True

        except Exception as e:
            print(f"Error adding knowledge item: {e}")
            db.rollback()
            return False

    def update_knowledge_item(self, item_id: int, title: str, content: str, category: str, db: Session) -> bool:
        try:
            kb_item = db.query(KnowledgeBase).filter(KnowledgeBase.id == item_id).first()
            if not kb_item:
                return False

            kb_item.title = title
            kb_item.content = content
            kb_item.category = category
            db.commit()

            self.collection.update(
                ids=[str(item_id)],
                documents=[f"{title}\n\n{content}"],
                metadatas=[{"id": item_id, "title": title, "category": category}],
            )

            return True

        except Exception as e:
            print(f"Error updating knowledge item: {e}")
            db.rollback()
            return False
