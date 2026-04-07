import os
os.environ.setdefault("ANONYMIZED_TELEMETRY", "False")

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import io, csv, datetime
from pathlib import Path
from dotenv import load_dotenv

from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_chroma import Chroma
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.documents import Document
from dataset_builder import build_dataset, get_collections_and_counts
from stats_analysis import analyze_dataset

# ---------- Env ----------
ROOT = Path(__file__).resolve().parent
load_dotenv(dotenv_path=ROOT / ".env")
EMBED_MODEL = os.getenv("EMBED_MODEL", "text-embedding-3-large")
CHAT_MODEL  = os.getenv("CHAT_MODEL", "gpt-4o")
DB_DIR = str(ROOT / os.getenv("DB_DIR", "vectorstore"))


def resolve_collection_name() -> str:
    explicit = os.getenv("COLLECTION", "").strip()
    if explicit:
        return explicit

    db_path = ROOT / os.getenv("DB_DIR", "vectorstore")
    try:
        counts = get_collections_and_counts(db_path)
        if counts:
            return counts[0][0]
    except Exception:
        pass

    return "adaptation"


COLLECTION = resolve_collection_name()

app = FastAPI(title="Climate Adaptation Memory Engine API", version="0.2.0")
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"]
)

# ---------- Init ----------
if not os.getenv("OPENAI_API_KEY"):
    raise RuntimeError("Missing OPENAI_API_KEY. Add it to .env or environment.")

embeddings = OpenAIEmbeddings(model=EMBED_MODEL)
db = Chroma(collection_name=COLLECTION, persist_directory=DB_DIR, embedding_function=embeddings)
llm = ChatOpenAI(model=CHAT_MODEL, temperature=0)

SYSTEM = (
    "You are a climate adaptation analyst for city plans.\n"
    "- Synthesize across sources; be specific to the question.\n"
    "- Cite sources with (City, Year, p.#).\n"
    "- If uncertain, state what is unknown and what would confirm it."
)
PROMPT = ChatPromptTemplate.from_messages([
    ("system", SYSTEM),
    ("human", "Question: {question}\n\nContext:\n{context}\n\nReturn a concise, well-structured answer with bullet points and citations.")
])

# ---------- Models ----------
class Filters(BaseModel):
    city: Optional[str] = None
    hazard: Optional[str] = None
    infrastructure: Optional[str] = None
    financing: Optional[str] = None
    stakeholders: Optional[str] = None

class ChatRequest(BaseModel):
    question: str
    filters: Optional[Filters] = None
    top_k: int = Field(5, ge=1, le=20)

class SearchRequest(BaseModel):
    query: str
    filters: Optional[Filters] = None
    k: int = Field(5, ge=1, le=50)

class ExportRequest(BaseModel):
    query: str
    filters: Optional[Filters] = None
    k: int = Field(10, ge=1, le=200)

class MatrixRequest(BaseModel):
    query: str = Field(default="List city, hazards, infrastructure, financing, stakeholders, with short evidence.")
    filters: Optional[Filters] = None
    k: int = Field(12, ge=1, le=100)
    format: str = Field("csv", description="csv or markdown")


class DatasetBuildRequest(BaseModel):
    collection: Optional[str] = None
    output_path: str = "data_exports/megacity_multipass_dataset.csv"
    limit: Optional[int] = Field(default=None, ge=1)


class StatsRequest(BaseModel):
    dataset_path: str = "data_exports/megacity_multipass_dataset.csv"
    top_n: int = Field(25, ge=1, le=200)

# ---------- Helpers ----------
def chroma_filter(f: Optional[Filters]) -> Optional[Dict[str, Any]]:
    flt: Dict[str, Any] = {}
    if not f:
        return None
    if f.city: flt["city"] = {"$contains": f.city}
    if f.hazard: flt["hazards"] = {"$contains": f.hazard}
    if f.infrastructure: flt["infrastructure"] = {"$contains": f.infrastructure}
    if f.financing: flt["financing"] = {"$contains": f.financing}
    if f.stakeholders: flt["stakeholders"] = {"$contains": f.stakeholders}
    return flt or None

def short_cite(d: Document) -> str:
    m = d.metadata
    return f"({m.get('city')}, {m.get('year')}, p.{m.get('page')})"

def retrieval_context(docs: List[Document]) -> str:
    ctx = []
    for i, d in enumerate(docs, 1):
        m = d.metadata
        ctx.append(
            f"[{i}] {d.page_content}\n"
            f"(META: city={m.get('city')}, year={m.get('year')}, page={m.get('page')}, "
            f"haz={m.get('hazards')}, infra={m.get('infrastructure')}, fin={m.get('financing')}, src={m.get('source')})"
        )
    return "\n\n".join(ctx)

# ---------- Routes ----------
@app.get("/health")
def health():
    try:
        count = db._collection.count()  # type: ignore[attr-defined]
    except Exception:
        count = None
    return {"status": "ok", "time": datetime.datetime.utcnow().isoformat() + "Z", "docs": count}

@app.post("/search")
def search(req: SearchRequest):
    flt = chroma_filter(req.filters)
    docs = db.similarity_search(req.query, k=req.k, filter=flt)
    return {
        "count": len(docs),
        "results": [{"content": d.page_content, "metadata": d.metadata, "cite": short_cite(d)} for d in docs],
    }

@app.post("/chat")
def chat(req: ChatRequest):
    flt = chroma_filter(req.filters)
    steer = " ".join([x for x in [
        req.filters.hazard if req.filters else None,
        req.filters.infrastructure if req.filters else None,
        req.filters.financing if req.filters else None,
        req.filters.stakeholders if req.filters else None] if x])
    docs = db.similarity_search(req.question + (" " + steer if steer else ""), k=req.top_k, filter=flt)
    ctx = retrieval_context(docs)
    out = llm.invoke(PROMPT.format_messages(question=req.question, context=ctx))
    return {"answer": out.content, "citations": [short_cite(d) for d in docs]}

@app.post("/export")
def export_csv(req: ExportRequest):
    flt = chroma_filter(req.filters)
    docs = db.similarity_search(req.query, k=req.k, filter=flt)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["city","year","page","hazards","infrastructure","financing","stakeholders","source","passage"])
    for d in docs:
        m = d.metadata
        writer.writerow([
            m.get("city"), m.get("year"), m.get("page"),
            m.get("hazards"), m.get("infrastructure"), m.get("financing"), m.get("stakeholders"),
            m.get("source"), d.page_content.replace("\n", " "),
        ])
    return {"filename": f"export_{datetime.datetime.utcnow().strftime('%Y%m%dT%H%M%SZ')}.csv", "csv": buf.getvalue()}

@app.post("/matrix")
def matrix(req: MatrixRequest):
    flt = chroma_filter(req.filters)
    docs = db.similarity_search(req.query, k=req.k, filter=flt)
    ctx = retrieval_context(docs)
    fmt = "CSV" if req.format.lower() == "csv" else "GFM Markdown table"
    prompt = ChatPromptTemplate.from_template(
        """Build a structured comparison table with columns:
City | Hazards | Infrastructure | Financing | Stakeholders | Evidence | Source
- Group synonymous intervention terms; keep financing instruments verbatim.
- Evidence ≤ 25 words; Source like (City, Year, p.#).
- OUTPUT as {fmt} only. No commentary.

CONTEXT:
{context}
""")
    out = llm.invoke(prompt.format_messages(context=ctx, fmt=fmt))
    return {"format": req.format.lower(), "table": out.content}


@app.get("/collections")
def collections():
    db_path = ROOT / os.getenv("DB_DIR", "vectorstore")
    counts = get_collections_and_counts(db_path)
    return {
        "selected_collection": COLLECTION,
        "collections": [{"name": name, "documents": count} for name, count in counts],
    }


@app.post("/dataset/build")
def dataset_build(req: DatasetBuildRequest):
    db_path = ROOT / os.getenv("DB_DIR", "vectorstore")
    output_path = ROOT / req.output_path
    result = build_dataset(
        db_dir=db_path,
        output_csv=output_path,
        collection_name=req.collection,
        limit=req.limit,
    )
    return result


@app.post("/stats/analyze")
def stats_analyze(req: StatsRequest):
    dataset_path = ROOT / req.dataset_path
    if not dataset_path.exists():
        return {
            "error": "Dataset not found",
            "hint": "Run /dataset/build first",
            "dataset_path": str(dataset_path),
        }
    return analyze_dataset(dataset_path=dataset_path, top_n=req.top_n)

# Local run:
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api:app", host="0.0.0.0", port=8000, reload=True)
