import sys
import os

def check():
    print("Verificando Saúde do Ambiente Alea-Lumen...")
    
    erros = []

    # 1. Verifica Python
    if sys.version_info < (3, 9):
        erros.append("Versão do Python muito antiga. Use Python 3.9+.")
    else:
        print("Python Version OK")

    # 2. Verifica Bibliotecas Críticas
    try:
        import streamlit
        import langchain_google_genai
        import chromadb
        print("Bibliotecas Instaladas OK")
    except ImportError as e:
        erros.append(f"Biblioteca faltando: {e.name}. Rode 'pip install -r requirements.txt'")

    # 3. Verifica .env
    if not os.path.exists(".env"):
        erros.append("Arquivo .env NÃO encontrado na raiz.")
    else:
        print("Arquivo .env encontrado")
        
        # Verifica Chave
        from dotenv import load_dotenv
        load_dotenv()
        key = os.getenv("GOOGLE_API_KEY")
        if not key or key.startswith("insira"):
            erros.append("❌ GOOGLE_API_KEY inválida ou vazia no .env")
        else:
            print("GOOGLE_API_KEY configurada")

    if erros:
        print("\nPROBLEMAS ENCONTRADOS:")
        for erro in erros:
            print(erro)
        sys.exit(1)
    else:
        print("\nTUDO PRONTO! Pode codar.")

if __name__ == "__main__":
    check()