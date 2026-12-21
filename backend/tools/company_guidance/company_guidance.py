from pathlib import Path

from langchain.tools import tool


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DOCUMENTS_PATH = PROJECT_ROOT / "extracted_documents.json"


def _get_guidance_retriever():
    from backend.rag.ingestion.embedding import convert_chunks_embedding_and_validate

    return convert_chunks_embedding_and_validate(DOCUMENTS_PATH)


@tool
def search_company_guidance(question: str) -> str:
    """Search insurer policy wording and company guidance for an insurance question."""
    documents = _get_guidance_retriever().invoke(question)
    if not documents:
        return "No supporting policy or company-guidance passages were found."

    passages = []
    for document in documents[:5]:
        metadata = document.metadata
        
        source = metadata.get("document_name", "Insurance document")
        page_start = metadata.get("page_start")
        page_end = metadata.get("page_end")
        element_type=metadata.get('element_type')
        if page_start is not None:
            page = str(page_start)
            if page_end is not None and page_end != page_start:
                page += f"-{page_end}"
            source += f", page {page}"

        passages.append(
            f"Source: {source}\n"
            f"Section: {metadata.get('section', 'Not specified')}\n"
            f"Passage: {document.page_content[:1600]} \n"
            f"element_type :  {element_type}"
        )

    return "\n\n".join(passages)
