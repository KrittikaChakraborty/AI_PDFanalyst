from langchain_google_genai import ChatGoogleGenerativeAI

llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash-lite",
    max_output_tokens=2048,
    temperature=0.3
)

def answer_question(docs, question):
    if not docs:
        return "Answer not found in selected document."

    context = "\n\n".join([d.page_content for d in docs])

    q = question.lower()

    if "summarize" in q or "summary" in q:
        prompt = f"""
        You are given content from multiple documents.
        Combine the information and write ONE concise paragraph summary.
        Do not add anything outside the provided text.

        Content:
        {context}
        """
        return llm.invoke(prompt).content

    prompt = f"""
    Answer the question ONLY using the context below.
    If the answer is not present, say:
    "Answer not found in selected document."

    Context:
    {context}

    Question:
    {question}
    """
    return llm.invoke(prompt).content

def answer_generic(query: str, selected_pdfs: list):
    """
    Used when vector retrieval fails.
    Produces a document-level answer.
    """

    prompt = f"""
You are an AI assistant analyzing documents.

The user asked:
"{query}"

The answer may require summarization or inference
based on the overall document content.

Provide a clear, concise, human-readable answer.
Do NOT mention missing context.
"""

    response = llm.invoke(prompt)
    return response.content

def llm_only_answer(question: str):
    prompt = f"""
    Answer the question clearly and professionally:

    Question: {question}
    """
    return llm.invoke(prompt)


