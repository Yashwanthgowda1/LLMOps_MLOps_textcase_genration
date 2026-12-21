from pathlib import Path
import sys


PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.rag.ingestion.document_loader import document_load_docling
from backend.rag.ingestion.docling_parser import documents_parser
from backend.rag.ingestion.document_cleaner import clean_document
import json

from datetime import datetime, timezone



project_root = Path(__file__).resolve().parents[3]
pdf_directory = project_root / "private_car_product_doc_storage"

files = document_load_docling(pdf_directory)



def document_ingestion_extraction(files):

    all_documents = []
    for file in files[:2]: 
        extracted_document = documents_parser(file)
        cleaned_content = clean_document(extracted_document["content"])
        elements = [
            {
                "element_id": element.get("element_id"),
                "element_type": element["element_type"],
                "page_number": element.get("page_number"),
                "section": element.get("section"),
                "table_id": element.get("table_id"),      # only set for table rows
                "row_index": element.get("row_index"),    # only set for table rows
                "content": clean_document(element["content"]),
            }
            for element in extracted_document["elements"]
        ]
        document_data = {
            "document_id": Path(file.name).stem,
            "document_name": file.name,
            "ingestion_date": datetime.now(timezone.utc).isoformat(),
            "uin": extracted_document.get("uin"),                       # added
            "policy_type": extracted_document["policy_type"],
            "page_count": max(
                (e["page_number"] for e in elements if e["page_number"]),
                default=None,
            ),                                                          # added
            "content": cleaned_content,
            "footnotes": [
                {
                    "page_number": f.get("page_number"),
                    "section": f.get("section"),
                    "content": clean_document(f["content"]),
                }
                for f in extracted_document.get("footnotes", [])
            ],                                                          # added
            "elements": elements,
        }

        all_documents.append(document_data)

        print(f"\n--- {file.name} ---")
        print("Extraction completed")
      

    output_path = Path("extracted_documents.json")

    with output_path.open("w+", encoding="utf-8") as json_file:
        '''simlier to picking but here readable formate '''
        json.dump(
            all_documents,
            json_file,
            indent=4,
            ensure_ascii=False
        )

    print(f"\nTotal documents extracted: {len(all_documents)}")
    print(f"JSON saved at: {output_path}")
    
    

    return all_documents




alldocumnets=document_ingestion_extraction(files)
# read file
with open( "extracted_documents.json", "r", encoding="utf-8") as file:
        extracted_data = json.load(file)
print(extracted_data)
        

