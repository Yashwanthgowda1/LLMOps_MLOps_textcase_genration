import json
import hashlib
from itertools import groupby

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter


class Chunking:
    def __init__(self, chunk_size: int = 2000, chunk_overlap: int = 200):
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", ". ", " ", ""],
            add_start_index=True,
        )

    # ---- step 1: JSON -> LangChain Documents (grouped, not one per line) ----
    def to_documents(self, doc: dict) -> list[Document]:
        doc_meta = {
            "document_id": doc["document_id"],
            "document_name": doc["document_name"],
            "policy_type": doc.get("policy_type"),
            "uin": doc.get("uin"),
        }
        out = []

        # group consecutive elements that share a section (and tables by table_id)
        # def key(e):
        #     return e.get("table_id") or e.get("section")

        for _, group in groupby(doc["elements"]):
            group = [e for e in group if (e.get("content") or "").strip()]
            if not group:
                continue

            is_table = group[0]["element_type"] == "table_row"
            pages = [e["page_number"] for e in group if e.get("page_number")]

            out.append(Document(
                page_content="\n".join(e["content"] for e in group),
                metadata={
                    **doc_meta,
                    "element_type": "table" if is_table else "text",
                    "section": group[0].get("section"),
                    "table_id": group[0].get("table_id"),
                    "page_start": min(pages, default=None),
                    "page_end": max(pages, default=None),
                },
            ))
        return out

    # ---- step 2: split + clean metadata + ids ----
    def convert_chunks(self, documents: list[dict]) -> list[Document]:
        raw = [d for doc in documents for d in self.to_documents(doc)]
        chunks = self.splitter.split_documents(raw)   # metadata copied automatically

        for i, c in enumerate(chunks):
            c.metadata = {k: v for k, v in c.metadata.items() if v is not None}
            c.metadata["chunk_id"] = hashlib.md5(
                f"{c.metadata['document_id']}-{i}-{c.page_content[:50]}".encode()
            ).hexdigest()
            # put the section in the text so the embedding "knows" where it came from
            if c.metadata.get("section"):
                c.page_content = f"[{c.metadata['section']}]\n{c.page_content}"
        return chunks


    def show_chunks(self, docs, n=3):
        print(f"\nTotal chunks: {len(docs)}\n")
        for i, d in enumerate(docs):
            print(f"{'=' * 70}\nCHUNK {i}")
            print("METADATA:")
            for k, v in d.metadata.items():
                print(f"  {k}: {v}")
            print(f"LENGTH: {len(d.page_content)} chars")
            print("TEXT:")
            print(d.page_content[:400], "..." if len(d.page_content) > 400 else "")


    
    
    
    
    