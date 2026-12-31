import os
import re
import shutil
import time
import gc
from functools import lru_cache
from dotenv import load_dotenv

# --- IMPORTAÇÃO CORRETA (VERSÃO ATUALIZADA) ---
from langchain_huggingface import HuggingFaceEmbeddings 
from langchain_chroma import Chroma
from langchain_core.documents import Document

load_dotenv()

# Diretório onde o banco vetorial será salvo
PERSIST_DIRECTORY = "./chroma_db"

# Modelo de embeddings multilíngue (português). Pode ser trocado por variável de ambiente.
# O baseline anterior era "sentence-transformers/all-MiniLM-L6-v2" (voltado ao inglês).
# Medição em eval/README.md: Hit@1 de 37,5% para 83,3% nos documentos de teste.
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "intfloat/multilingual-e5-base")

# Modelos E5 exigem prefixos: "query: " na pergunta e "passage: " no trecho indexado.
_IS_E5 = "e5" in EMBEDDING_MODEL.lower()
QUERY_PREFIX = "query: " if _IS_E5 else ""
PASSAGE_PREFIX = "passage: " if _IS_E5 else ""


class _PrefixedEmbeddings(HuggingFaceEmbeddings):
    """Aplica os prefixos query/passage exigidos pelos modelos E5."""

    def embed_documents(self, texts):
        return super().embed_documents([PASSAGE_PREFIX + t for t in texts])

    def embed_query(self, text):
        return super().embed_query(QUERY_PREFIX + text)


def _collection_key(collection_name):
    """
    Sufixo com o modelo no nome da coleção: coleções gravadas com outro modelo
    (outra dimensão de vetor) ficam isoladas e não quebram a busca.
    É preciso reenviar os documentos para indexá-los com o modelo novo.
    """
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", EMBEDDING_MODEL.split("/")[-1]).strip("-").lower()
    return f"{collection_name}__{slug}"[:63]


@lru_cache(maxsize=1)
def _get_embeddings():
    """Carrega o modelo uma vez só (antes era recarregado a cada busca)."""
    return _PrefixedEmbeddings(
        model_name=EMBEDDING_MODEL,
        encode_kwargs={"normalize_embeddings": True},
    )


def get_vectorstore(collection_name="corporate_docs"):
    """
    Inicializa o ChromaDB para uma coleção específica.
    """
    embedding_function = _get_embeddings()

    vectorstore = Chroma(
        collection_name=_collection_key(collection_name),
        embedding_function=embedding_function,
        persist_directory=PERSIST_DIRECTORY,
        collection_metadata={"hnsw:space": "cosine"},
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