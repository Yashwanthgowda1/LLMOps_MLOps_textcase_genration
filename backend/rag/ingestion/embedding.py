
import os
import json
import sys
import hashlib
from functools import lru_cache

from pathlib import Path
from dotenv import load_dotenv

from langchain_openai import OpenAIEmbeddings
from langchain_chroma import Chroma
from langchain_community.retrievers import BM25Retriever


PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.rag.ingestion.chunking import Chunking

# Compatibility imports
try:
    from langchain_classic.retrievers import EnsembleRetriever
    from langchain_classic.embeddings import CacheBackedEmbeddings
    from langchain_classic.storage import LocalFileStore
except ImportError:
    from langchain.retrievers import EnsembleRetriever
    from langchain.embeddings import CacheBackedEmbeddings
    from langchain.storage import LocalFileStore



load_dotenv(PROJECT_ROOT / ".env")

MODEL = "openai/text-embedding-3-small"
OPENROUTER_BASE_URL = os.getenv['BASE_URL']
# prod time need the s3 bucket path
VECTOR_DB_PATH = "./chroma_db"
CACHE_PATH = "./embedding_cache"
api_key = os.getenv["OPENROUTER_API_KEY"]

# Check API key


def embedding_chunks(chunks):

 

    if not api_key:
        raise ValueError("OPENAI_router_API_KEY is missing from .env")

    # 1. Initialize base embedding model
    base_embeddings = OpenAIEmbeddings(
        model=MODEL,
        dimensions=1024,
        chunk_size=256,
        max_retries=2,
        api_key=api_key,
        base_url=OPENROUTER_BASE_URL,
    )

    # 2. Create embedding cache in prod make it redies
    store = LocalFileStore(CACHE_PATH)

    embeddings = CacheBackedEmbeddings.from_bytes_store(
        base_embeddings,
        store,
        namespace=f"{MODEL}-1024",
        query_embedding_cache=True,
    )

    # 3. Generate stable document IDs
    ids = [
        hashlib.sha256(
            f"{doc.page_content}{doc.metadata}".encode("utf-8")
        ).hexdigest()
        for doc in chunks
    ]

    # 4. Store embeddings in ChromaDB
    vectorstore = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        ids=ids,
        collection_name="insurance_documents",
        persist_directory=VECTOR_DB_PATH,
    )

    print(f"Successfully stored {len(chunks)} chunks in ChromaDB")

    return vectorstore


def create_hybrid_retriever(chunks, vectorstore):

    # 1. Semantic search
    vector_retriever = vectorstore.as_retriever(
        search_kwargs={"k": 5},
         search_type="similarity",

    )

    # 2. Keyword search
    bm25_retriever = BM25Retriever.from_documents(chunks)
    bm25_retriever.k = 5

    # 3. Combine both retrievers
    ensemble_retriever = EnsembleRetriever(
        retrievers=[
            vector_retriever,
            bm25_retriever
        ],
         weights=[0.6, 0.4]
    )

    return ensemble_retriever


@lru_cache(maxsize=1)
def convert_chunks_embedding_and_validate(filepath: str | Path):
    filepath = Path(filepath)
    if not filepath.is_absolute():
        filepath = PROJECT_ROOT / filepath

    # 1. Load extracted documents
    with open(filepath, encoding="utf-8") as f:
        extracted = json.load(f)

    # 2. Convert documents into chunks
    chunks = Chunking().convert_chunks(extracted)

    # Chunking().show_chunks(chunks)

    # 3. Create embeddings and store in ChromaDB
    vectorstore = embedding_chunks(chunks)

    # 4. Create hybrid retriever
    retriever = create_hybrid_retriever(chunks, vectorstore)
    return retriever
    

    # 5. Test retrieval
    # query = "What are the conditions for insurance claim approval?"

    # results = retriever.invoke(query)

    # for index, doc in enumerate(results, start=1):
    #     print(f"\nResult {index}")
    #     print(doc.page_content[:500])
    #     print("Metadata:", doc.metadata)


"""pending task: need to adopt prtesistent concept where idompodent in nature insted of getting mutipall time reading
the files once read add if any updates"""