# Alea-Lumen — Playground corporativo de IA com RAG, controle de acesso e auditoria

Aplicação web em que cada setor de uma empresa conversa com **agentes de IA** que respondem a partir dos documentos (PDF) cadastrados para aquele agente, com login, papéis, acesso por setor e registro de uso para compliance.

> Projeto desenvolvido em equipe durante um MVP de 4 dias, com fluxo de branches e pull requests rastreado no Jira (ver [CONTRIBUTING.md](CONTRIBUTING.md)).

**Stack:** Python · Streamlit · LangChain · Gemini 2.5 Flash · ChromaDB · Embeddings `all-MiniLM-L6-v2` · SQLite · JWT + bcrypt · Plotly · pytest

## O que ele faz

- **Agentes especialistas:** o administrador cria agentes (nome, função, prompt de sistema), cada um com a sua própria coleção vetorial.
- **RAG sobre PDFs:** o admin envia PDFs para um agente; o texto é extraído, dividido em trechos, indexado e consultado a cada pergunta.
- **Acesso por setor:** cada agente pode ser restrito a setores específicos. Agente sem setores definidos fica aberto a qualquer usuário logado. O admin vê todos.
- **Login e papéis:** `ADMIN`, `NORMAL` e `COMPLIANCE`. Senhas com bcrypt; sessão com JWT (expiração, emissor e claims obrigatórias validados).
- **Auditoria:** cada interação (usuário, setor, agente, pergunta, resposta, arquivos de contexto e tokens estimados) é gravada; o papel `COMPLIANCE` vê o painel com gastos por setor e por agente e pode pedir uma análise de riscos feita por IA.

## Arquitetura

```mermaid
flowchart LR
  A[Admin envia PDF] --> B[pypdf: extração]
  B --> C["Chunking 1000 / 100"]
  C --> D["Embeddings all-MiniLM-L6-v2"]
  D --> E[("ChromaDB: 1 coleção por agente")]
  U[Usuário] --> L[Login JWT] --> F[Chat Streamlit]
  F --> G["Busca top-4"]
  E --> G
  G --> H["Prompt + contexto"] --> I[Gemini 2.5 Flash] --> F
  F --> J[("SQLite: interações e tokens")] --> K[Painel de Compliance]
```

| Etapa | Implementação | Arquivo |
|---|---|---|
| Ingestão | PDF com texto, via `pypdf` (sem OCR); somente o admin envia | `services/document_service.py` |
| Chunking | `RecursiveCharacterTextSplitter`, 1000 caracteres, overlap 100 | `services/document_service.py` |
| Embeddings | `sentence-transformers/all-MiniLM-L6-v2` (HuggingFace) | `database/vector_store.py` |
| Vector store | ChromaDB local em `./chroma_db`, uma coleção por agente | `database/vector_store.py` |
| Retrieval | `similarity_search`, k = 4 | `database/vector_store.py` |
| Geração | `gemini-2.5-flash`, temperatura 0.2, via LangChain; as fontes (nomes dos arquivos) são anexadas à resposta | `services/llm_service.py` |
| Agentes e acesso | `agents_config.json`; `allowed_sectors` por agente | `services/agent_service.py` |
| Autenticação | bcrypt + JWT | `services/auth_service.py` |
| Auditoria | tabela `interactions` (tokens estimados em `len(texto)/4`) | `services/log_service.py` |

Fluxo de dependências: `ui` → `services` → `database`.

## Como rodar

Requisitos: Python 3.11+ e uma chave do [Google AI Studio](https://aistudio.google.com/apikey). A primeira execução baixa o modelo de embeddings e instala o PyTorch como dependência, então leva alguns minutos.

```bash
git clone https://github.com/wallacemattos-dados/Alea-Lumen.git
cd Alea-Lumen
python -m venv venv
source venv/bin/activate        # Windows: .\venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # Windows: copy .env.example .env
```

Edite o `.env`:

| Variável | Obrigatória | Para quê |
|---|---|---|
| `GOOGLE_API_KEY` | sim | chave do Gemini |
| `JWT_SECRET_KEY` | sim | segredo dos tokens; gere com `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `ADMIN_EMAIL`, `ADMIN_PASSWORD` | no primeiro uso | cria o administrador inicial (senha com 8+ caracteres) |
| `JWT_ALGORITHM`, `JWT_ISSUER`, `JWT_TOKEN_TTL_HOURS` | não | padrões: `HS256`, `alea-lumen-auth`, `8` |

```bash
python -m database.init_db      # cria as tabelas e o admin definido no .env
streamlit run app.py            # http://localhost:8501
```

Não existe usuário nem senha padrão. Sem `ADMIN_EMAIL`/`ADMIN_PASSWORD`, crie o admin com:
`python -m database.create_user --nivel 0 --usuario NOME --email EMAIL --setor SETOR`.

**Primeiros passos:** entre como admin → aba *Usuários* (crie usuários e informe o setor de cada um) → aba *Agentes* (crie um agente, defina os setores com acesso e envie um PDF) → entre como usuário do setor e pergunte.

Bancos criados antes desta versão que tenham o admin antigo `Admin`/`Admin`: troque essa senha ou apague o usuário. Rodar `python -m database.init_db` de novo adiciona as tabelas novas sem apagar dados.

## Testes

```bash
pip install -r requirements-dev.txt
python -m pytest -q
```

Cobrem criação do esquema, ausência de admin padrão, login com setor no token, auditoria e a regra de acesso a agentes por setor. Não chamam a API do Gemini.

## Limitações conhecidas

- Sem avaliação do RAG (nenhum conjunto de perguntas ou métrica de acerto) e sem testes de ponta a ponta.
- Embeddings focados em inglês; sem reranking, limiar de similaridade ou busca híbrida; sem histórico de conversa enviado ao modelo.
- O modelo de embeddings é carregado a cada consulta e a cada ingestão (sem cache).
- Só PDF com texto. Sem OCR.
- Tudo roda no Streamlit: não há API REST, Docker, CI nem deploy público.
- Perguntas e respostas ficam em texto puro no SQLite, sem política de retenção (atenção à LGPD).
- A restrição por setor vale para a interface; as coleções vetoriais em si não têm controle de acesso próprio.
- `services/audit_service.py` usa um preço por token fixo no código e não é chamado pelo app.
- `ui/alea-lumen---csv-chat/` é um protótipo em React gerado no AI Studio, não integrado ao app.

## Equipe

Irlan Wallace dos Santos Mattos ([@wallacemattos-dados](https://github.com/wallacemattos-dados)), Amir Albuquerque, josilago888-eng e GuilhermeLossio, conforme o histórico do Git.
