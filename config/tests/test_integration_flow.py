import pytest
from services.document_service import process_uploaded_file
from services.llm_service import get_ai_response
from database.vector_store import clear_database

# Marca para rodar apenas se tivermos internet/API Key (opcional, mas boa prática)
@pytest.mark.integration
def test_fluxo_completo_rag(mock_pdf_file):
    print("\n--- INICIANDO TESTE DE INTEGRAÇÃO (End-to-End) ---")

    # 0. Limpar banco para garantir teste limpo
    clear_database()

    # 1. TESTE DE UPLOAD (Service -> Vector Store)
    print("1. Enviando PDF para processamento...")
    resultado_upload = process_uploaded_file(mock_pdf_file)
    
    assert resultado_upload["status"] == "success", "FALHA: O upload do PDF falhou."
    assert "chunks" in resultado_upload["details"] or "fragmentos" in resultado_upload["details"], "FALHA: Detalhes do upload incorretos."
    print("Upload OK: Documento vetorizado e salvo no ChromaDB.")

    # 2. TESTE DE RECUPERAÇÃO E GERAÇÃO (LLM Service -> Vector Store -> Google Gemini)
    print("2. Fazendo pergunta ao Gemini sobre o documento...")
    pergunta = "Qual é o segredo da empresa?"
    
    resposta = get_ai_response(pergunta)
    
    print(f"Resposta recebida: {resposta}")

    # 3. VALIDAÇÕES (Asserts)
    # Verifica se a resposta não é um erro
    assert "Erro" not in resposta, "FALHA: A IA retornou uma mensagem de erro."
    
    # Verifica se a IA leu o contexto (A palavra 'azul' estava no PDF fake)
    assert "azul" in resposta.lower() or "blue" in resposta.lower(), \
        "FALHA DE INTEGRAÇÃO: A IA respondeu, mas não usou o contexto do PDF (Alucinação ou Falha na Busca)."

    print("\nSUCESSO! Todos os componentes (PDF -> Chroma -> Gemini) estão conversando.")