import getpass
import os
import chromadb
if not os.environ.get("GOOGLE_API_KEY"):
  os.environ["GOOGLE_API_KEY"] = getpass.getpass("Enter API key for Google Gemini: ")

from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma
from langchain_core.documents import Document

PERSIST_DIRECTORY = "./chroma_db"

def get_vectorstore():
  """
    Inicializa ou carrega o banco de dados vetorial (ChromaDB).
    Usa o Gemini para criar os 'embeddings' (representação numérica do texto).
    """
  embedding_function = GoogleGenerativeAIEmbeddings(
    model="models/embedding-001,",
    google_api_key=os.getenv=(GOOGLE_API_KEY)
  )

  vectorstore = Chroma(
    collection_name="corporate_docs",
    embedding_function=embedding_function,
    persist_directory=PERSIST_DIRECTORY
  )

  return vectorstore

def add_documents_to_db(texts, metadatas=None):
  '''
    Recebe uma lista de textos e salva no banco.
  '''
  db = get_vectorstore()
  docs = [Document(page_content=t, metadata=m) for t, m in zip(texts, metadatas)]
  db.add_documents(docs)
  print(f" {len(texts)} trechos adicionados ao banco.")

def search_context(query, k=3):
  '''
  Busca os 3 trechos mais parecidos com a pergunta do usuário
  '''
  db = get_vectorstore()
  results = db.similarity_search(query, k=k)
  
  return results
  