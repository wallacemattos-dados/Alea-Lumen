import datetime
import os
import json
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from database.vector_store import search_context
from services.log_service import log_interaction

load_dotenv()

def get_ai_response(
    user_query: str, 
    system_instruction: str = None, 
    collection_name: str = "corporate_docs", 
    user_id: int = None, 
    user_name: str = "Anonimo", # Mapeia para 'usuario' no banco
    sector: str = "Geral",      # Mapeia para 'setor' no banco
    agent_name: str = "Bot"
):
    '''
    Orquestra o fluxo de RAG:
    1. Busca Contexto no banco vetorial
    2. Monta o Prompt com os documentos encontrados
    3. Envia para o Gemini gerar a resposta
    '''
    API_KEY = os.getenv("GOOGLE_API_KEY")
    if not API_KEY:
        return "Erro: GOOGLE_API_KEY não configurada no arquivo .env"
    try:      
        # 1. Recuperar Contexto e Arquivos
        docs = search_context(user_query, k=4, collection_name=collection_name)
        
        context_text = ""
        files_list = []
        
        if docs:
            context_text = "\n\n".join([doc.page_content.strip() for doc in docs])
            # Extrai nomes únicos dos arquivos usados
            files_list = list(set([doc.metadata.get('source', 'Desconhecido') for doc in docs]))

        #2. Configuração do modelo (Google Gemini)
        llm = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash",
            temperature=0.2,
            google_api_key=API_KEY,
            max_retries=2
        )

        #3. Definição do Prompt.
        if not system_instruction:
            system_instruction = (
                "Você é o assistente virtual corporativo 'Alea-Lumen'. "
                "Responda de forma profissional e direta."
            )
        
        template = """
        {system_instruction}
        
        CONTEXTO: {context}
        PERGUNTA: {query}
        
        --- INSTRUÇÃO DE SAÍDA ---
        Você deve gerar um JSON puro com dois campos:
        1. "resposta": A resposta amigável para o usuário.
        2. "teor": Uma frase curta (máx 5 palavras) resumindo o tema técnico da pergunta (ex: "Análise de Contrato", "Erro Python", "Dúvida de RH").
        
        Responda APENAS o JSON.
        """

        prompt = ChatPromptTemplate.from_template(template)
        chain = prompt | llm | StrOutputParser()


        raw_result = chain.invoke({
            "system_instruction": system_instruction or "Você é um assistente útil.",
            "context": context_text,
            "query": user_query
        })

        try:
            # Limpeza básica caso a IA coloque crase (```json ...)
            clean_json = raw_result.replace("```json", "").replace("```", "").strip()
            parsed = json.loads(clean_json)
            
            final_response = parsed.get("resposta", "Erro ao processar resposta.")
            topic_category = parsed.get("teor", "Geral")
            
        except:
            # Fallback se a IA falhar no JSON
            final_response = raw_result
            topic_category = "Tópico Não Identificado"

        # 4. LOG DE COMPLIANCE (Integração com log_service)
        # Só loga se tiver um user_id válido (evita logar testes de sistema)
        if user_id:
            log_interaction(
                user_id=user_id, 
                user_name=user_name, 
                sector=sector, 
                agent_name=agent_name, 
                query=user_query, 
                response=final_response, 
                topic=topic_category,    # <--- O Compliance verá isso
                files=files_str          # <--- O Compliance verá isso
            )

        return final_response
    
    except Exception as e:
        return f"Erro ao gerar resposta: {str(e)}"