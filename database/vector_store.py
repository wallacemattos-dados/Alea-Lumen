import getpass
import os
from dotenv import load_dotenv
import shutil
import chromadb
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma
from langchain_core.documents import Document

PERSIST_DIRECTORY = "./chroma_db"
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")


def get_vectorstore():
  """
    Inicializa ou carrega o banco de dados vetorial (ChromaDB).
    Usa o Gemini para criar os 'embeddings' (representação numérica do texto).
    """
  if not os.environ.get("GOOGLE_API_KEY"): 
      os.environ["GOOGLE_API_KEY"] = getpass.getpass("Enter API key for Google Gemini: ")

  embedding_function = GoogleGenerativeAIEmbeddings(
      model="models/embedding-001", 
      google_api_key=(GOOGLE_API_KEY)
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
  try:
        db = get_vectorstore()
        
        # Se não houver metadados, cria lista vazia para evitar erro
        if metadatas is None:
            metadatas = [{} for _ in texts]

        # Cria objetos Document do LangChain
        docs = [
            Document(page_content=t, metadata=m) 
            for t, m in zip(texts, metadatas)
        ]
        
        # Adiciona ao banco (Isso gera os arquivos na pasta chroma_db)
        db.add_documents(docs)
        print(f"Sucesso: {len(texts)} chunks adicionados ao banco vetorial.")
        return True
  except Exception as e:
        print(f"Erro ao adicionar documentos: {e}")
        return False
  
def search_context(query, k=3):
  '''
  Busca os 3 trechos mais parecidos com a pergunta do usuário
  '''
  try:
        db = get_vectorstore()
        results = db.similarity_search(query, k=k)
        return results
  except Exception as e:
      print(f"Erro na busca vetorial: {e}")
      return []
  
def clean_database():
    '''
    Utilitário: apaga o banco para resetar dados.
    '''
    if os.path.exists(PERSIST_DIRECTORY):
        shutil.rmtree(PERSIST_DIRECTORY)
        print("Banco de dados limpo")