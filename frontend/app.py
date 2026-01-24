import streamlit as st
import requests
import os

# ---------------- CONFIG ----------------
PDF_DIR = "./frontend/data/pdfs"

BASE_API_URL = st.secrets.get("API_URL", "http://localhost:8000")
ASK_API_URL = f"{BASE_API_URL}/ask"
PDF_API_URL = f"{BASE_API_URL}/generate/pdf"
LOGIN_API_URL = f"{BASE_API_URL}/login"
REGISTER_API_URL = f"{BASE_API_URL}/register"
HISTORY_API_URL = f"{BASE_API_URL}/history"

st.set_page_config(page_title="Multi-PDF RAG Assistant", layout="centered")
st.title("📄 Multi-PDF RAG Assistant")

# ---------------- SESSION STATE ----------------
for key, default in {
    "token": None,
    "answer_text": None,
    "sources": [],
    "pdf_bytes": None,
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

# ======================================================
# 🔐 AUTH SECTION
# ======================================================
if not st.session_state.token:
    st.subheader("🔐 Login / Register")

    email = st.text_input("Email")
    password = st.text_input("Password", type="password")

    col1, col2 = st.columns(2)

    with col1:
        if st.button("Login"):
            res = requests.post(
                LOGIN_API_URL,
                json={"email": email, "password": password},
            )

            if res.status_code == 200:
                st.session_state.token = res.json()["access_token"]
                st.success("Logged in successfully")
                st.rerun()
            else:
                st.error(res.text)

    with col2:
        if st.button("Register"):
            res = requests.post(
                REGISTER_API_URL,
                json={"email": email, "password": password},
            )

            if res.status_code == 200:
                st.success("Registered successfully. Please login.")
            else:
                st.error(res.text)

    st.stop()

# ======================================================
# 📤 UPLOAD PDFs
# ======================================================
uploaded_files = st.file_uploader(
    "Upload PDFs",
    type="pdf",
    accept_multiple_files=True,
)

if uploaded_files:
    os.makedirs(PDF_DIR, exist_ok=True)
    for file in uploaded_files:
        with open(os.path.join(PDF_DIR, file.name), "wb") as f:
            f.write(file.getbuffer())
    st.success("PDFs uploaded successfully.")

# ======================================================
# 📑 SELECT PDFs
# ======================================================
pdfs = os.listdir(PDF_DIR) if os.path.exists(PDF_DIR) else []
selected_pdfs = st.multiselect("Select PDFs", pdfs)

# ======================================================
# ❓ ASK QUESTION
# ======================================================
question = st.text_input("Ask a question")

headers = {
    "Authorization": f"Bearer {st.session_state.token}"
}

if st.button("Ask"):
    if not question or not selected_pdfs:
        st.warning("Please enter a question and select PDFs.")
        st.stop()

    response = requests.post(
        ASK_API_URL,
        headers=headers,
        json={
            "query": question,
            "selected_pdfs": selected_pdfs,
        },
    )

    if response.status_code != 200:
        st.error(response.text)
        st.stop()

    data = response.json()
    st.session_state.answer_text = data.get("answer", "")
    st.session_state.sources = data.get("sources", [])
    st.session_state.pdf_bytes = None

# ======================================================
# 📄 SHOW ANSWER + EXPORT
# ======================================================
if st.session_state.answer_text:
    st.subheader("Answer")
    st.write(st.session_state.answer_text)

    st.subheader("Export")

    if st.button("Generate PDF"):
        res = requests.post(
            PDF_API_URL,
            headers=headers,
            params={"summary": st.session_state.answer_text},
        )
        st.session_state.pdf_bytes = res.content

    if st.session_state.pdf_bytes:
        st.download_button(
            label="📄 Download PDF",
            data=st.session_state.pdf_bytes,
            file_name="summary.pdf",
            mime="application/pdf",
        )

    # ---------------- SOURCES ----------------
    st.subheader("Sources")
    if not st.session_state.sources:
        st.write("No sources found.")
    else:
        seen = set()
        for s in st.session_state.sources:
            key = (s["source"], s["page"])
            if key not in seen:
                seen.add(key)
                st.write(f"{s['source']} — page {s['page']}")

# ======================================================
# 📜 CHAT HISTORY
# ======================================================
st.divider()
st.subheader("🕘 Chat History")

hist = requests.get(HISTORY_API_URL, headers=headers)

if hist.status_code == 200:
    for h in hist.json():
        with st.expander(str(h["created_at"])):
            st.markdown(f"**Q:** {h['question']}")
            st.markdown(f"**A:** {h['answer']}")
else:
    st.write("Unable to load chat history.")
