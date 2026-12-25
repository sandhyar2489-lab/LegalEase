"""Retrieval-augmented generation: find the contract parts that match a question."""

from functools import lru_cache

from langchain_core.vectorstores import InMemoryVectorStore

from utils.chunker import chunk_text

EMBEDDING_MODEL = "gemini-embedding-001"
TOP_K = 5


def _embeddings(api_key: str):
    from langchain_google_genai import GoogleGenerativeAIEmbeddings

    return GoogleGenerativeAIEmbeddings(model=EMBEDDING_MODEL, google_api_key=api_key)


@lru_cache(maxsize=8)
def _index(contract_text: str, api_key: str):
    chunks = chunk_text(contract_text, max_chunk_size=800, overlap=100)
    return InMemoryVectorStore.from_texts(chunks, _embeddings(api_key))


def retrieve(contract_text: str, query: str, api_key: str, k: int = TOP_K) -> str:
    """Return the k most relevant parts of the contract."""
    docs = _index(contract_text, api_key).similarity_search(query, k=k)
    return "\n\n---\n\n".join(d.page_content for d in docs)
