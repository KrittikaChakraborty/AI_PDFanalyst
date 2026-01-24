import os
from langchain_community.document_loaders import PyPDFLoader


def load_pdfs(pdf_dir: str):
    documents = []

    if not os.path.exists(pdf_dir):
        return documents

    for filename in os.listdir(pdf_dir):
        if not filename.lower().endswith(".pdf"):
            continue

        path = os.path.join(pdf_dir, filename)

        try:
            loader = PyPDFLoader(path)
            pages = loader.load()

            for p in pages:
                if p.page_content and p.page_content.strip():
                    documents.append(p)

        except Exception as e:
            print(f"[WARN] Skipping broken PDF: {filename} → {e}")
            continue

    return documents
