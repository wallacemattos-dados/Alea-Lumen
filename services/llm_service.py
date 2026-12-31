import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from database.vector_store import search_context
from services.log_service import log_interaction 

load_dotenv()

# Modelo configurável por variável de ambiente (ver .env.example).
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

def get_ai_response(
    user_query: str, 
    system_instruction: str = None, 
    collection_name: str = "corporate_docs", 
    user_id: int = None, 
    user_name: str = "Anonimo", 
    sector: str = "Geral",      
    agent_name: str = "Bot"
):
    """
    Gera resposta e salva no log. Retorna string sempre.
    """
    API_KEY = os.getenv("GOOGLE_API_KEY")
    if not API_KEY:
        return "Erro: GOOGLE_API_KEY não configurada."

    try:      
        # 1. RAG: Busca Contexto
        try:
            docs = search_context(user_query, k=4, collection_name=collection_name)
        except Exception:
            docs = []
        
        context_text = ""
        files_str = "Nenhum"
        
        if docs:
            context_text = "\n\n".join([doc.page_content.strip() for doc in docs])
            sources = list(set([doc.metadata.get('source', 'Desconhecido') for doc in docs]))
            source_note = f"\n\n(📚 Fontes: {', '.join(sources)})"
            files_str = ", ".join(sources)
        else:
            context_text = "Nenhum documento encontrado."
            source_note = ""

        # 2. IA: Gera Resposta
        llm = ChatGoogleGenerativeAI(
            model=GEMINI_MODEL,
            temperature=0.2,
            google_api_key=API_KEY
        )

        template = """
        {system_instruction}
        CONTEXTO: {context}
        PERGUNTA: {query}
        """

        prompt = ChatPromptTemplate.from_template(template)
        chain = prompt | llm | StrOutputParser()
        
        response = chain.invoke({
            "system_instruction": system_instruction or "Você é útil.",
            "context": context_text,
            "query": user_query
        })
        
        final_response = response + source_note

        # 3. LOG: Salva para Auditoria
        # Evita log recursivo do próprio auditor
        if agent_name != "AUDITOR_IA":
            try:
                log_interaction(
                    user_id=user_id,
                    user_name=user_name,
                    sector=sector,
                    agent_name=agent_name,
                    query=user_query,
                    response=final_response,
                    topic="Geral", # Simplificado para estabilidade
                    files=files_str
                )
            except Exception as e:
                print(f"Erro de log: {e}")

        return final_response

    except Exception as e:
        return f"Erro na IA: {str(e)}"