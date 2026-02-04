import os
from pypdf import PdfReader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from database.vector_store import add_documents_to_db
import json
from collections import defaultdict
import datetime


#Aqui nesse arquivo está sendo criado o banco de dados, ao qual as informações
#para a auditoria estão sendo gravados.


#----------------------------------------------------------------------------------------------------------------------------




def log_interaction(user_id=None, context=None, response=None, attachments=None):
    """
    Registra os dados de interação para fins de observabilidade.
    """

    log_entry = {
        "timestamp": datetime.datetime.now().isoformat(),
        "user_id": user_id, #Usuário que está usando
        "context_summary": context[:100] if context else "", # Contexto do usuário
        "full_context": context,           # Para investigação
        "attachments": attachments or [],
        "flagged_inappropriate": False
    }
    # Banco de dados
   
    return log_entry
#-----------------------------------------------------------------------------------------------------------------




#Integrando a document_service com o sistema de analytics de contexto
#Aqui estámos contabilizando os contextos acessados sem armazenar dados dos usuários
#Estamos puxando os dados de llm_service.py para registrar as interações




class ContextAnalytics:
    """
    Sistema de análise de contextos sem divulgar dados dos usuários.
    Contabiliza quantas vezes cada contexto foi acessado.
    """
   
    def __init__(self, storage_file="context_analytics.json"):
        """
        Inicializa o sistema de analytics.
       
        Args:
            storage_file: Arquivo onde os dados de contabilização serão armazenados
        """
        self.storage_file = storage_file
        self.context_access_count = defaultdict(int)
        self.load_from_file()
   
    def load_from_file(self):
        """Carrega os dados de contabilização do arquivo."""
        if os.path.exists(self.storage_file):
            try:
                with open(self.storage_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.context_access_count = defaultdict(int, data)
            except (json.JSONDecodeError, IOError):
                self.context_access_count = defaultdict(int)
        else:
            self.context_access_count = defaultdict(int)
   
    def save_to_file(self):
        """Salva os dados de contabilização no arquivo."""
        try:
            with open(self.storage_file, 'w', encoding='utf-8') as f:
                json.dump(dict(self.context_access_count), f, indent=2, ensure_ascii=False)
        except IOError as e:
            print(f"Erro ao salvar dados de analytics: {e}")
   
    def record_context_access(self, context, user_id=None, response=None, attachments=None):
        """
        Registra um acesso a um contexto (sem armazenar dados do usuário).
       
        Args:
            context: O contexto que foi acessado
            user_id: ID do usuário (será registrado apenas no log_interaction, não aqui)
            response: Resposta fornecida
            attachments: Anexos associados
           
        Returns:
            dict com o registro de contabilização
        """
       
        # Registra no sistema de logging (com dados do usuário)
        log_entry = log_interaction(
            user_id=user_id,
            context=context,
            response=response,
            attachments=attachments
        )
       
        # Contabiliza acesso ao contexto (SEM dados do usuário)
        context_key = context[:50] if context else "contexto_vazio"  # Resumo do contexto
        self.context_access_count[context_key] += 1
       
        # Salva os dados
        self.save_to_file()
       
        return {
            "timestamp": datetime.datetime.now().isoformat(),
            "context_summary": context_key,
            "total_accesses": self.context_access_count[context_key],
            "log_entry": log_entry
        }
   
    def get_context_statistics(self):
        """
        Retorna estatísticas de acesso aos contextos (sem divulgar dados dos usuários).
       
        Returns:
            dict com contextos e seus respectivos números de acessos, ordenado por acessos
        """
        sorted_contexts = sorted(
            self.context_access_count.items(),
            key=lambda x: x[1],
            reverse=True
        )
       
        return {
            "total_unique_contexts": len(self.context_access_count),
            "total_accesses": sum(self.context_access_count.values()),
            "contexts": [
                {
                    "contexto": ctx,
                    "acessos": count
                }
                for ctx, count in sorted_contexts
            ]
        }
   
    def get_top_contexts(self, limit=10):
        """
        Retorna os N contextos mais acessados.
       
        Args:
            limit: Número de contextos a retornar
           
        Returns:
            Lista com os top contextos
        """
        stats = self.get_context_statistics()
        return stats["contexts"][:limit]
   
    def reset_statistics(self):
        """Reseta todas as estatísticas (use com cuidado!)."""
        self.context_access_count = defaultdict(int)
        self.save_to_file()
        print("Estatísticas resetadas com sucesso!")




# Instância global para uso em toda a aplicação
analytics = ContextAnalytics()




def track_context(context, user_id=None, response=None, attachments=None):
    """
    Função de conveniência para registrar acesso a um contexto.
   
    Exemplo de uso:
        from doc import track_context
        track_context("contexto A", user_id="user123")
    """
    return analytics.record_context_access(context, user_id, response, attachments)




def show_context_report():
    """Exibe um relatório formatado dos contextos mais acessados."""
    stats = analytics.get_context_statistics()
   
    print("\n" + "="*60)
    print("RELATÓRIO DE ACESSOS A CONTEXTOS")
    print("="*60)
    print(f"Total de contextos únicos: {stats['total_unique_contexts']}")
    print(f"Total de acessos: {stats['total_accesses']}")
    print("-"*60)
   
    for item in stats['contexts']:
        print(f"Contexto: {item['contexto'][:40]:<40} | Acessos: {item['acessos']:>5}")
   
    print("="*60 + "\n")
   
    return stats
