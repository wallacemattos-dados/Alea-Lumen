# Avaliação de recuperação (RAG) do Alea Lumen

Mede se o trecho certo aparece entre os resultados da busca vetorial, trocando só o modelo de embeddings.
**Não mede a resposta final do Gemini** (ver "Limites").

## Como rodar
```bash
pip install -r requirements.txt
python eval/run_eval.py --model sentence-transformers/all-MiniLM-L6-v2 --prod          # linha de base (replica o código antigo)
python eval/run_eval.py --model intfloat/multilingual-e5-base --prefix-q "query: " --prefix-d "passage: "
```
Usa um Chroma temporário; não toca em `./chroma_db`. Resultados brutos (por pergunta) em `eval/results/`.

## Dados (escritos pelo Claude, não são documentos reais)
- `eval/corpus/`: 5 documentos fictícios em português da empresa inventada "Nimbus Logística" (férias, reembolso, segurança, contrato de entrega, FAQ), ~1.400 palavras no total.
- `eval/questions.json`: 24 perguntas escritas à mão, quase todas parafraseadas (pouca palavra em comum com o texto), com a evidência literal que precisa estar no trecho recuperado.
- Critério de acerto: algum trecho entre os k primeiros contém a evidência literal.
- Os documentos têm assuntos parecidos de propósito (prazo de férias vs. prazo de reembolso, etc.).

## Resultados (24 perguntas)
Chunking de produção (1000 caracteres, overlap 100 → 13 trechos). A produção usa k=4.

| Modelo | Hit@1 | Hit@3 | Hit@4 | MRR |
|---|---|---|---|---|
| all-MiniLM-L6-v2 (antes) | 37,5% | 66,7% | 75,0% | 0,55 |
| paraphrase-multilingual-MiniLM-L12-v2 | 62,5% | 91,7% | 91,7% | 0,77 |
| multilingual-e5-small | 70,8% | 91,7% | 91,7% | 0,82 |
| **multilingual-e5-base (escolhido)** | **83,3%** | **100%** | **100%** | **0,90** |

Teste de estresse com trechos menores (400/40 → 32 trechos): antes 50,0% Hit@1 / 66,7% Hit@4; e5-base 87,5% / 95,8%; e5-small 95,8% / 100%; paraphrase-multilingual 79,2% / 95,8%.

O código real (`database/vector_store.py`) foi rodado ponta a ponta com o mesmo corpus: Hit@1 83,3% e Hit@4 100%, igual ao script.

## Como ler
- A troca para um modelo multilíngue melhora em todos os cenários testados. É a conclusão firme.
- Escolha entre e5-base e e5-small: com 24 perguntas, 1 pergunta = 4,2 pontos percentuais. A diferença entre os dois muda de lado conforme o tamanho do trecho, então **não dá para afirmar que um é melhor que o outro**. O e5-base ficou por ser o melhor no chunking que a aplicação usa hoje; o e5-small é ~3x mais rápido na consulta (16 ms vs. 45 ms por pergunta, CPU) e pode ser usado com `EMBEDDING_MODEL=intfloat/multilingual-e5-small`.
- Tamanho pequeno e corpus sintético escrito pelo mesmo autor das perguntas: os números mostram a direção, não um percentual para publicar como "acerto do produto". Antes de divulgar, repetir com documentos reais.

## Limites (o que NÃO foi medido)
- Resposta final do Gemini (precisa de `GOOGLE_API_KEY`, que não estava disponível). A troca `gemini-2.5-flash` → `gemini-3.8-flash` **não foi testada com chamada real**.
- Custo por pergunta (depende do uso de tokens do Gemini).
- Latência de indexação/consulta foi medida em CPU de container, sem GPU.

## Mudanças no código
- `database/vector_store.py`: embeddings `intfloat/multilingual-e5-base` (configurável por `EMBEDDING_MODEL`), prefixos `query:`/`passage:` exigidos pelo E5, vetores normalizados com métrica cosseno, modelo carregado uma vez (antes recarregava a cada busca). O nome da coleção ganha o sufixo do modelo.
- `services/llm_service.py`: modelo via `GEMINI_MODEL` (padrão `gemini-3.8-flash`). A página de deprecations do Google (cópia de 02/11/2026) lista 2.5 Flash sem data de desligamento, mas com acesso limitado a quem já usava, e recomenda `gemini-3.8-flash` ou `gemini-3.5-flash-lite` para projetos novos.
- `requirements.txt`: `langchain-google-genai>=2.1.5,<3` e remoção do pin `google-generativeai==0.7.2` (nada no código o importa; o pin impedia atualizar). Resolução de dependências conferida com `pip install --dry-run`; 11 testes existentes passam.

## Reindexar (obrigatório)
Embeddings novos têm outra dimensão (768 vs. 384) e as coleções antigas ficam sem uso (o sufixo no nome evita erro, mas elas não serão encontradas). Reenvie os documentos pelo painel admin. Para liberar espaço: apague `./chroma_db`.
Na primeira execução o modelo (~1 GB) é baixado do Hugging Face.
