from sqlalchemy import text
from backend.db import SessionLocal
import json


# ---------------- CREATE CHAT ----------------
def create_chat(user_id: int) -> int:
    """
    Create a new chat session for a user.
    Returns chat_id.
    """
    db = SessionLocal()

    chat_id = db.execute(
        text("""
            INSERT INTO chats (user_id)
            VALUES (:user_id)
            RETURNING id
        """),
        {"user_id": user_id}
    ).scalar()

    db.commit()
    db.close()
    return chat_id


# ---------------- SAVE MESSAGE ----------------
def save_message(
    chat_id: int,
    question: str,
    answer: str,
    sources: list
):
    """
    Save a single message (Q&A) inside a chat.
    """
    db = SessionLocal()

    db.execute(
        text("""
            INSERT INTO messages (chat_id, question, answer, sources)
            VALUES (:chat_id, :question, :answer, :sources)
        """),
        {
            "chat_id": chat_id,
            "question": question,
            "answer": answer,
            "sources": json.dumps(sources)
        }
    )

    db.commit()
    db.close()


# ---------------- SAVE CHAT (HELPER) ----------------
def save_chat(
    user_id: int,
    question: str,
    answer: str,
    sources: list
):
    """
    Create a chat and store one message.
    """
    chat_id = create_chat(user_id)
    save_message(chat_id, question, answer, sources)


# ---------------- GET CHAT HISTORY ----------------
def get_user_chat_history(user_id: int, limit: int = 50):
    """
    Fetch chat history for a user.
    """
    db = SessionLocal()

    rows = db.execute(
        text("""
            SELECT
                m.question,
                m.answer,
                m.sources,
                m.created_at
            FROM messages m
            JOIN chats c ON m.chat_id = c.id
            WHERE c.user_id = :user_id
            ORDER BY m.created_at DESC
            LIMIT :limit
        """),
        {
            "user_id": user_id,
            "limit": limit
        }
    ).fetchall()

    db.close()

    return [
        {
            "question": r.question,
            "answer": r.answer,
            "sources": r.sources,
            "created_at": r.created_at
        }
        for r in rows
    ]
