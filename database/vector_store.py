import getpass
import os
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