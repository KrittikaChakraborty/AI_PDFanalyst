import os
from langchain_community.vectorstores import Chroma

vector_dir="./vectors/chroma"

def get_vectors(chunks,embedding_model):
    os.makedirs(vector_dir, exist_ok=True)

    return Chroma.from_documents(
        documents=chunks,
        embedding=embedding_model,
        persist_directory=vector_dir)
        
        
def similarity(vectorstore, query, selected_pdfs):
    docs = []
    seen = set()
    if not selected_pdfs:
        return []

    for pdf in selected_pdfs:
        res = vectorstore.similarity_search(
            query,
            k=100,
            filter={"source": pdf}
        )
        
        if not res:
            continue

        for d in res:
            key = (d.metadata["source"], d.metadata.get("page"), d.page_content)
            if key not in seen:
              seen.add(key)
              docs.append(d)
    return docs
