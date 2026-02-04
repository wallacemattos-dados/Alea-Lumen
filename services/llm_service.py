
<<<<<<< Updated upstream
=======
load_dotenv()

def get_ai_response(user_query, system_instruction=None):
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
        # 1. Busca o contexto (Retrieval)      
        docs = search_context(user_query, k=4)
        
        if docs:
            # Junta o conteúdo e limpa quebras de linha excessivas
            context_text = "\n\n".join([doc.page_content.strip() for doc in docs])
            # Extrai fontes únicas
            sources = list(set([doc.metadata.get('source', 'Desconhecido') for doc in docs]))
            source_note = f"\n\n(📚 Fontes: {', '.join(sources)})"
        else:
            context_text = "Nenhum documento específico encontrado no banco de dados."
            source_note = ""

        # 2. Configuração do modelo (Google Gemini)
        llm = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash",
            temperature=0.2,
            google_api_key=API_KEY,
            max_retries=2
        )

        # 3. Definição do Prompt
        if not system_instruction:
            system_instruction = (
                "Você é o assistente virtual corporativo 'Alea-Lumen'. "
                "Responda de forma profissional, direta e baseada em fatos."
            )
        
        template = """
        {system_instruction}

        Use EXCLUSIVAMENTE o contexto abaixo para responder à pergunta do usuário.
        Se a resposta não estiver no contexto, diga educadamente que não encontrou a informação nos documentos internos.
        
        --- CONTEXTO ---
        {context}
        ----------------
        
        Pergunta do Usuário: {query}
        """

        prompt = ChatPromptTemplate.from_template(template)

        # 4. Execução (Chain)
        chain = prompt | llm | StrOutputParser()
        
        response = chain.invoke({
            "system_instruction": system_instruction,
            "context": context_text,
            "query": user_query
        })
        
        # Opcional: Logar a interação (não bloqueante)
        try:
            log_interaction(user_id="anonymous", context=context_text, response=response)
        except:
            pass # Logs não devem parar o sistema

        return response + source_note

    except Exception as e:
        return f"Erro ao gerar resposta: {str(e)}"


def log_interaction(user_id=None, context=None, response=None, attachments=None):
    """
    Registra os dados de interação para fins de observabilidade.
    """
    # Tratamento para evitar erro se context for None
    safe_context = context or ""
    
    log_entry = {
        "timestamp": datetime.datetime.now().isoformat(),
        "user_id": user_id, 
        "context_summary": safe_context[:100] + "..." if len(safe_context) > 100 else safe_context,
        "response_summary": (response or "")[:50],
        "attachments": attachments or [],
        "flagged_inappropriate": False 
    }
    
    # Aqui entraria o código para salvar no banco SQL futuramente
    # print(f"LOG: {log_entry}") # Descomente para debug
<<<<<<< Updated upstream
    return log_entry
>>>>>>> Stashed changes
=======
    return log_entry
>>>>>>> Stashed changes
