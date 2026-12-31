"""Mede recuperação (Hit@k, MRR) do RAG sobre eval/corpus com várias configurações de embeddings.

Uso: python eval/run_eval.py --model sentence-transformers/all-MiniLM-L6-v2 [--chunk 1000 --overlap 100] [--prefix-q 'query: ' --prefix-d 'passage: ']
Gold: um trecho é relevante se contém a evidência literal da pergunta (questions.json -> "ev").
Chroma temporário em disco; não toca em ./chroma_db.
"""
import argparse, json, pathlib, tempfile, shutil, time
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_core.documents import Document

HERE = pathlib.Path(__file__).parent

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--chunk", type=int, default=1000)
    ap.add_argument("--overlap", type=int, default=100)
    ap.add_argument("--prefix-q", default="")
    ap.add_argument("--prefix-d", default="")
    ap.add_argument("--prod", action="store_true", help="replica o código atual: sem normalizar, métrica L2 padrão do Chroma")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    splitter = RecursiveCharacterTextSplitter(chunk_size=a.chunk, chunk_overlap=a.overlap,
                                              separators=["\n\n", "\n", ". ", " ", ""])
    docs = []
    for f in sorted((HERE / "corpus").glob("*.md")):
        for i, c in enumerate(splitter.split_text(f.read_text(encoding="utf-8"))):
            docs.append(Document(page_content=c, metadata={"source": f.name, "chunk_index": i}))
    qs = json.loads((HERE / "questions.json").read_text(encoding="utf-8"))
    for q in qs:
        assert any(q["ev"] in d.page_content for d in docs), f"evidência dividida/ausente: {q['ev']}"

    class Emb(HuggingFaceEmbeddings):
        def embed_documents(self, texts): return super().embed_documents([a.prefix_d + t for t in texts])
        def embed_query(self, text): return super().embed_query(a.prefix_q + text)

    t0 = time.time()
    emb = Emb(model_name=a.model, encode_kwargs={} if a.prod else {"normalize_embeddings": True})
    tmp = tempfile.mkdtemp()
    db = Chroma(collection_name="eval", embedding_function=emb, persist_directory=tmp,
                collection_metadata=None if a.prod else {"hnsw:space": "cosine"})
    db.add_documents(docs)
    index_s = time.time() - t0

    hits = {1: 0, 3: 0, 4: 0}; rr = 0.0; rows = []
    t1 = time.time()
    for q in qs:
        res = db.similarity_search(q["q"], k=len(docs))
        rank = next((i + 1 for i, d in enumerate(res) if q["ev"] in d.page_content), None)
        for k in hits: hits[k] += bool(rank and rank <= k)
        rr += 1 / rank if rank else 0
        rows.append({"q": q["q"], "rank": rank})
    n = len(qs)
    out = {"model": a.model, "chunk": a.chunk, "overlap": a.overlap, "prod_config": a.prod, "n_questions": n, "n_chunks": len(docs),
           "hit@1": hits[1] / n, "hit@3": hits[3] / n, "hit@4": hits[4] / n, "mrr": rr / n,
           "index_seconds": round(index_s, 1), "query_seconds_per_q": round((time.time() - t1) / n, 3), "rows": rows}
    print(json.dumps({k: v for k, v in out.items() if k != "rows"}, ensure_ascii=False))
    if a.out: pathlib.Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    shutil.rmtree(tmp, ignore_errors=True)

if __name__ == "__main__":
    main()
