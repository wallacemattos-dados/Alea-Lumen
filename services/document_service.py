import os
from pypdf import PdfReader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from database.vector_store import add_documents_to_db

def process_upload_file(uploaded_file):
    '''
    Lê um arquivo em PDF (Upload do Streamlit), extrai o texto e salva no banco.
    '''
    try:
        #1. Extração de Texto do PDF
        pdf_reader = PdfReader(uploaded_file)
        text = ""
        for page in pdf_reader.pages:
            page_text = page.extract_text()
            if page_text:
                page_text += page_text + "\n"
        if not text.strip():
            return {"status": "error", "message": "O PDF parece estar vazio ou é uma imagem (sem texto selecionável)."}
        
       
        
