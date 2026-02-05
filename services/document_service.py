import os
from pypdf import PdfReader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from database.vector_store import add_documents_to_db
import json
from collections import defaultdict
import datetime
from database import connection

# ====== FUNÇÕES PARA OBTER DADOS DOS USUÁRIOS ======

def get_user_info(user_id):
    """
    Retorna informações do usuário pelo ID.
   
    Args:
        user_id: ID do usuário
       
    Returns:
        dict com 'nome' (email) e 'setor', ou None se não encontrado
    """
    conn = connection.get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT email, setor FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()
    conn.close()
   
    if user:
        return {
            "nome": user[0],  # email
            "setor": user[1]
        }
    return None




def get_all_users():
    """
    Retorna todos os usuários do banco de dados.
   
    Returns:
        Lista de dicts com 'id', 'nome' (email) e 'setor'
    """
    conn = connection.get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, email, setor FROM users")
    users = cursor.fetchall()
    conn.close()
   
    return [{"id": u[0], "nome": u[1], "setor": u[2]} for u in users]


#--------------------------------------------------------------------------------------------------------------------------
# Rankeando os setores com mais usuários da Alea-Lumen
# Vamos mostar em uma tabela os setores com mais usuários da Alea-Lumen


def get_users_by_sector_ranking():
    """
    Retorna ranking dos setores com mais usuários.
   
    Returns:
        Lista de dicts com 'setor', 'total_usuarios' e 'ranking'
    """
    conn = connection.get_connection()
    cursor = conn.cursor()
   
    # Contar usuários por setor e ordenar decrescente
    cursor.execute("""
        SELECT setor, COUNT(*) as total_usuarios
        FROM users
        GROUP BY setor
        ORDER BY total_usuarios DESC
    """)
   
    sectors = cursor.fetchall()
    conn.close()
   
    # Criar lista com ranking
    ranking_data = [
        {
            "ranking": idx + 1,
            "setor": s[0],
            "total_usuarios": s[1]
        }
        for idx, s in enumerate(sectors)
    ]
   
    return ranking_data




def show_sector_users_table():
    """
    Exibe tabela formatada dos setores com mais usuários.
    """
    ranking = get_users_by_sector_ranking()
   
    print("\n" + "=" * 70)
    print("RANKING DE USUÁRIOS POR SETOR")
    print("=" * 70)
    print(f"{'RANKING':<10} {'SETOR':<30} {'TOTAL DE USUÁRIOS':<20}")
    print("-" * 70)
   
    for item in ranking:
        print(f"{item['ranking']:<10} {item['setor']:<30} {item['total_usuarios']:<20}")
   
    print("=" * 70)
    print(f"Total geral de usuários: {sum(item['total_usuarios'] for item in ranking)}")
    print("=" * 70 + "\n")
   
    return ranking
#----------------------------------------------------------------------------------------------------------------------------

# ====== SISTEMA DE AUDITORIA E ANALYTICS ======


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
   
    return statsimport os
from pypdf import PdfReader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from database.vector_store import add_documents_to_db

def process_uploaded_file(uploaded_file):
    '''
    Lê um arquivo em PDF (Upload do Streamlit), extrai o texto e salva no banco.
    '''
    try:
        #1. Extração de Texto do PDF
        pdf_reader = PdfReader(uploaded_file)
        text = ""
        for page in pdf_reader.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
        if not text.strip():
            return {"status": "error", "message": "O PDF parece estar vazio ou é uma imagem (sem texto selecionável)."}
        
        #2. Divisor de Texto do PDF
        # Chunk size 1000 caracteres (~200 palavras) com overlap de 100 para manter contexto
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=100,
            separators=["\n\n", "\n", ". ", " ", ""]
        )
        chunks = text_splitter.split_text(text)
        if not chunks:
            return {"status": "error", "message": "Não foi possível dividir o texto em chunks."}
        
        #3. Prepara Metadados
        filename = uploaded_file.name
        metadatas = [{"source": filename, "chunk_index": i} for i in range(len(chunks))]

        #4. Salvar no Banco
        success = add_documents_to_db(chunks, metadatas)

        if success:
            return {
                "status": "success",
                "message": f"Processado com Sucesso!",
                "details": f"Arquivo '{filename}' gerou {len(chunks)} fragmentos de conhecimento."
            }
        else:
            return {"status": "error", "message": "Falha ao salvar no banco de dados."}
    except Exception as e:
        return {"status": "error", "message": f"Erro interno ao processar arquivo: {str(e)}"}