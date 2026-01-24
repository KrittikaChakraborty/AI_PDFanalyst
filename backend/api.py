from fastapi import FastAPI, Depends, HTTPException
from fastapi.responses import FileResponse
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
from sqlalchemy import text
import json

from . import loader, embeddings, rag, retriever, schema, splitter
from backend.generators.pdf_generator import generate_pdf
from backend.db import SessionLocal
from backend.auth import (
    SECRET_KEY,
    ALGORITHM,
    hash_password,
    verify_password,
    create_access_token,
)

# ---------------- APP ----------------
app = FastAPI(title="AI Business Analyst API")

# ---------------- PATHS ----------------
pdf_dir = "./frontend/data/pdfs"

# ---------------- GLOBAL STATE ----------------
embedding_model = embeddings.get_embedding_model()
vectorstore = None

# ---------------- AUTH ----------------
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")


def get_current_user(token: str = Depends(oauth2_scheme)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email = payload.get("sub")
        user_id = payload.get("user_id")

        if email is None or user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token")

        return {"email": email, "user_id": user_id}

    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")


# ---------------- VECTORSTORE ----------------
def build_vectorstore():
    global vectorstore

    docs = loader.load_pdfs(pdf_dir)
    chunks = splitter.split_documents(docs)

    if not chunks:
        vectorstore = None
        return {"status": "no_documents"}

    vectorstore = retriever.get_vectors(chunks, embedding_model)
    return {"status": "indexed", "chunks": len(chunks)}


@app.on_event("startup")
def startup_event():
    build_vectorstore()


# ---------------- AUTH ENDPOINTS ----------------
@app.post("/register")
def register(user: schema.UserCreate):
    db = SessionLocal()

    existing = db.execute(
        text("SELECT id FROM users WHERE email = :e"),
        {"e": user.email},
    ).fetchone()

    if existing:
        db.close()
        raise HTTPException(status_code=400, detail="User already exists")

    db.execute(
        text("""
            INSERT INTO users (email, password_hash)
            VALUES (:e, :p)
        """),
        {
            "e": user.email,
            "p": hash_password(user.password),
        },
    )

    db.commit()
    db.close()

    return {"message": "Registered successfully"}


@app.post("/login")
def login(user: schema.UserLogin):
    db = SessionLocal()

    row = db.execute(
        text("""
            SELECT id, password_hash
            FROM users
            WHERE email = :e
        """),
        {"e": user.email},
    ).fetchone()

    db.close()

    if not row or not verify_password(user.password, row.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = create_access_token(
        {"sub": user.email, "user_id": row.id}
    )

    return {"access_token": token}


# ---------------- REINDEX ----------------
@app.post("/reindex")
def reindex(current_user: dict = Depends(get_current_user)):
    return build_vectorstore()


# ---------------- SAVE CHAT ----------------
def save_chat(user_id: int, question: str, answer: str, sources: list):
    db = SessionLocal()

    chat_id = db.execute(
        text("""
            INSERT INTO chats (user_id)
            VALUES (:u)
            RETURNING id
        """),
        {"u": user_id},
    ).scalar()

    db.execute(
        text("""
            INSERT INTO messages (chat_id, question, answer, sources)
            VALUES (:c, :q, :a, :s)
        """),
        {
            "c": chat_id,
            "q": question,
            "a": answer,
            "s": json.dumps(sources),
        },
    )

    db.commit()
    db.close()


# ---------------- ASK ----------------
@app.post("/ask")
def ask_question(
    query: schema.Queryrequest,
    current_user: dict = Depends(get_current_user),
):
    print("🔥 ASK ENDPOINT HIT 🔥")

    context = []
    if vectorstore:
        context = retriever.similarity(
            vectorstore,
            query.query,
            query.selected_pdfs,
        )

    print("CONTEXT LENGTH:", len(context))

    if context:
        print("USING DOCUMENT RAG")
        ai_response = rag.answer_question(context, query.query)
        sources = [
            {
                "source": d.metadata.get("source"),
                "page": d.metadata.get("page", 0) + 1,
            }
            for d in context
        ]
    else:
        print("USING GENERIC LLM FALLBACK")
        ai_response = rag.llm_only_answer(query.query)
        sources = []

    answer = (
        ai_response.content
        if hasattr(ai_response, "content")
        else str(ai_response)
    )

    save_chat(
        user_id=current_user["user_id"],
        question=query.query,
        answer=answer,
        sources=sources,
    )

    return {
        "question": query.query,
        "answer": answer,
        "sources": sources,
    }



# ---------------- CHAT HISTORY ----------------
@app.get("/history")
def chat_history(current_user: dict = Depends(get_current_user)):
    db = SessionLocal()

    rows = db.execute(
        text("""
            SELECT m.question, m.answer, m.sources, m.created_at
            FROM messages m
            JOIN chats c ON m.chat_id = c.id
            WHERE c.user_id = :u
            ORDER BY m.created_at DESC
        """),
        {"u": current_user["user_id"]},
    ).fetchall()

    db.close()

    return [
        {
            "question": r.question,
            "answer": r.answer,
            "sources": r.sources,
            "created_at": r.created_at,
        }
        for r in rows
    ]


# ---------------- PDF GENERATION ----------------
@app.post("/generate/pdf")
def create_pdf(
    summary: str,
    current_user: dict = Depends(get_current_user),
):
    path = generate_pdf(summary)
    return FileResponse(path, filename="summary.pdf")
