import os
from pypdf import PdfReader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from database.vector_store import add_documents_to_db
import json
from collections import defaultdict
import datetime
from database import connection

def process_uploaded_file(uploaded_file):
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
                text += page_text + "\n"
        if not text.strip():
            return {"status": "error", "message": "O PDF parece estar vazio ou é uma imagem (sem texto selecionável)."}
        
        #2. Divisor de Texto do PDF
        # Chunk size 1000 caracteres (~200 palavras) com overlap de 100 para manter contexto
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=100,
            separators=["\n\n", "\n", ". ", " ", ""]
        )
        chunks = text_splitter.split_text(text)
        if not chunks:
            return {"status": "error", "message": "Não foi possível dividir o texto em chunks."}
        
        #3. Prepara Metadados
        filename = uploaded_file.name
        metadatas = [{"source": filename, "chunk_index": i} for i in range(len(chunks))]

        #4. Salvar no Banco
        success = add_documents_to_db(chunks, metadatas)

        if success:
            return {
                "status": "success",
                "message": f"Processado com Sucesso!",
                "details": f"Arquivo '{filename}' gerou {len(chunks)} fragmentos de conhecimento."
            }
        else:
            return {"status": "error", "message": "Falha ao salvar no banco de dados."}
    except Exception as e:
        return {"status": "error", "message": f"Erro interno ao processar arquivo: {str(e)}"}
      


