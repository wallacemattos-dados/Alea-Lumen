import os
import shutil
import time
import gc
from dotenv import load_dotenv

# --- IMPORTAÇÃO CORRETA (VERSÃO ATUALIZADA) ---
from langchain_huggingface import HuggingFaceEmbeddings 
from langchain_chroma import Chroma
from langchain_core.documents import Document

load_dotenv()

# Diretório onde o banco vetorial será salvo
PERSIST_DIRECTORY = "./chroma_db"

def get_vectorstore(collection_name="corporate_docs"):
    """
    Inicializa o ChromaDB para uma coleção específica.
    """
    # Define o modelo de Embeddings (Open Source e Leve)
    # model_name="sentence-transformers/all-MiniLM-L6-v2" é rápido e eficiente para CPU
    embedding_function = HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2"
    )

    # Inicializa o banco (Chroma)
    vectorstore = Chroma(
        collection_name=collection_name,
        embedding_function=embedding_function,
        persist_directory=PERSIST_DIRECTORY
    )
    return vectorstore

def add_documents_to_db(texts, metadatas=None, collection_name="corporate_docs"):
    """
    Recebe textos e metadados, cria embeddings e salva na coleção escolhida.
    """
    try:
        print(f"Salvando {len(texts)} fragmentos na coleção '{collection_name}'...")
        
        db = get_vectorstore(collection_name)
        
        if metadatas is None:
            metadatas = [{} for _ in texts]

        # Cria objetos Document do LangChain
        docs = [
            Document(page_content=t, metadata=m) 
            for t, m in zip(texts, metadatas)
        ]
        
        # Adiciona ao banco (isso gera os arquivos no disco)
        db.add_documents(docs)
        print("Documentos indexados e salvos com sucesso.")
        return True
        
    except Exception as e:
        print(f"Erro ao adicionar documentos: {e}")
        return False

def search_context(query, k=4, collection_name="corporate_docs"):
    """
    Realiza a busca semântica na coleção específica.
    """
    try:
        db = get_vectorstore(collection_name)
        # Busca os k documentos mais similares à query
        results = db.similarity_search(query, k=k)
        return results
    except Exception as e:
        print(f"Erro na busca vetorial: {e}")
        return []

def clear_collection(collection_name):
    """
    Limpa/Deleta uma coleção específica (memória de um agente).
    """
    try:
        # Tenta forçar a liberação de memória (útil no Windows)
        gc.collect()
        
        db = get_vectorstore(collection_name)
        db.delete_collection()
        print(f"Coleção '{collection_name}' apagada.")
        return True
    except Exception as e:
        print(f"Erro ao limpar coleção '{collection_name}': {e}")
        return False