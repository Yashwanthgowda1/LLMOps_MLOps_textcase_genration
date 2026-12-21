
''' used for not pdf extraction

rglob() means recursive globbing.

It searches for PDF files inside: 
 we can use the pdf_dircetery.iter() path.is_file() amd path.endwith("pdf) after string convertion 
'''

from pathlib import Path
from docling.document_converter import DocumentConverter
from pypdf import PdfReader


types_files=[]

def pdf_loader_read(pdf_directory):
    pdf_files=pdf_directory.rglob("*.pdf")
    if not pdf_files:
        raise FileNotFoundError(f"No PDF files found in {pdf_directory}")

    for pdf_file in pdf_files:
        reader = PdfReader(str(pdf_file))
        types_files.extend("\n".join(
            page.extract_text() for page in reader.pages
        ))

    return sorted(types_files)
        
        
def document_load_docling(pdf_directory):
    for _type_of_files in ["*.pdf", "*.doc", "*.xlsx"]:
        # return the gernrater
        types_files.extend(pdf_directory.rglob(_type_of_files))
        
    for each_file in types_files:
        print(each_file)    
    return sorted(types_files)


