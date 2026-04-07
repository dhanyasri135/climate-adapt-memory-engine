# --- Streamlit UI (cleaned) ---
import os
os.environ.setdefault("ANONYMIZED_TELEMETRY", "False")

import traceback
from pathlib import Path
from typing import Dict, Any, List, Optional
from dotenv import load_dotenv
import streamlit as st

# Load env
ROOT = Path(__file__).resolve().parent
load_dotenv(dotenv_path=ROOT / ".env")

st.set_page_config(page_title="🌿 Climate Adaptation Memory Engine", layout="wide")

errors = []
if not os.getenv("OPENAI_API_KEY"):
    errors.append("Missing OPENAI_API_KEY in .env")
if errors:
    st.error(" • ".join(errors))
    st.stop()

# Heavy deps
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_chroma import Chroma
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.documents import Document

EMBED_MODEL = os.getenv("EMBED_MODEL", "text-embedding-3-large")
CHAT_MODEL  = os.getenv("CHAT_MODEL", "gpt-4o")

st.title("🌿 Climate Adaptation Memory Engine")

with st.sidebar:
    st.header("Filters")
    f_city   = st.text_input("City contains")
    f_hazard = st.selectbox("Hazard", ["", "flood", "heat", "drought"])
    f_infra  = st.selectbox("Infrastructure", ["", "stormwater", "cool roofs", "urban greening"])
    f_fin    = st.selectbox("Financing", ["", "green bonds", "PPP", "federal", "carbon pricing"])
    f_stake  = st.selectbox("Stakeholders", ["", "utilities", "community orgs", "transport dept", "public health"])
    top_k    = st.slider("Top-K passages", 2, 12, 5)

# Init vector store & LLM
try:
    embeddings = OpenAIEmbeddings(model=EMBED_MODEL)
    
    # Always use the latest/largest collection (complete 45-document database)
    db_path = ROOT / "vectorstore"
    collection_name = "adaptation"
    
    # Check if there's a timestamped collection with more data (from force re-ingestion)
    try:
        # First check the default collection
        test_db = Chroma(collection_name=collection_name, persist_directory=str(db_path), embedding_function=embeddings)
        default_count = test_db._collection.count()
        
        # Look for timestamped collections that might have more complete data
        import sqlite3
        db_file = db_path / "chroma.sqlite3"
        if db_file.exists():
            conn = sqlite3.connect(str(db_file))
            cursor = conn.execute("""
                SELECT c.name, COUNT(e.id) as doc_count 
                FROM collections c
                LEFT JOIN segments s ON c.id = s.collection 
                LEFT JOIN embeddings e ON s.id = e.segment_id
                GROUP BY c.name 
                ORDER BY doc_count DESC 
                LIMIT 1
            """)
            result = cursor.fetchone()
            if result and result[1] > default_count:
                collection_name = result[0]
                st.info(f"🎯 Using complete database: {collection_name} ({result[1]} documents)")
            conn.close()
            
    except Exception as e:
        st.warning(f"Using default collection (some issues detecting latest): {e}")
    
    db = Chroma(collection_name=collection_name, persist_directory=str(db_path), embedding_function=embeddings)
    
    # Display database stats
    try:
        doc_count = db._collection.count()
        if doc_count > 5000:
            st.success(f"✅ Complete database loaded: {doc_count} document chunks from 45 climate plans")
        else:
            st.warning(f"⚠️ Database may be incomplete: {doc_count} documents (expected >5000)")
    except:
        pass
        
    llm = ChatOpenAI(model=CHAT_MODEL, temperature=0)
except Exception:
    st.error("Initialization failed:")
    st.code(traceback.format_exc())
    st.stop()

# Warn if empty
try:
    if db._collection.count() == 0:  # type: ignore[attr-defined]
        st.warning("Vector store looks empty. Add PDFs to `data/` and run `python ingest.py`.")
except Exception:
    pass

SYSTEM = (
    "You are a climate adaptation analyst for city plans.\n"
    "- Synthesize across sources; be specific to the question.\n"
    "- Cite sources with (City, Year, p.#).\n"
    "- If uncertain, say what is unknown and what would confirm it."
)
PROMPT = ChatPromptTemplate.from_messages([
    ("system", SYSTEM),
    ("human", "Question: {question}\n\nContext:\n{context}\n\nReturn a concise, well-structured answer with bullet points and citations.")
])

def chroma_filter() -> Optional[Dict[str, Any]]:
    flt: Dict[str, Any] = {}
    if f_city:   flt["city"] = {"$contains": f_city}
    if f_hazard: flt["hazards"] = {"$contains": f_hazard}
    if f_infra:  flt["infrastructure"] = {"$contains": f_infra}
    if f_fin:    flt["financing"] = {"$contains": f_fin}
    if f_stake:  flt["stakeholders"] = {"$contains": f_stake}
    return flt or None

def format_citations(docs: List[Document]) -> str:
    cites = []
    for d in docs:
        c = d.metadata.get("city")
        y = d.metadata.get("year")
        p = d.metadata.get("page")
        cites.append(f"({c}, {y}, p.{p})")
    return ", ".join(sorted(set(cites)))

def answer_query(q: str):
    flt = chroma_filter()
    steer = " ".join([x for x in [f_hazard, f_infra, f_fin, f_stake] if x])
    docs = db.similarity_search(q + (" " + steer if steer else ""), k=top_k, filter=flt)

    context = ""
    for i, d in enumerate(docs, 1):
        m = d.metadata
        context += (
            f"[{i}] {d.page_content}\n\n"
            f"(META: city={m.get('city')}, year={m.get('year')}, page={m.get('page')}, "
            f"haz={m.get('hazards')}, infra={m.get('infrastructure')}, fin={m.get('financing')})\n\n"
        )
    out = llm.invoke(PROMPT.format_messages(question=q, context=context))
    return out.content, docs

q = st.chat_input("Ask: e.g., What cities use green bonds for flood adaptation?")
if q:
    with st.spinner("Analyzing…"):
        resp, docs = answer_query(q)
    st.markdown(resp)
    with st.expander("Retrieved Passages"):
        for i, d in enumerate(docs, 1):
            m = d.metadata
            st.markdown(f"**[{i}] {m.get('city')} ({m.get('year')}), p.{m.get('page')}** — {m.get('source')}")
            st.write(d.page_content[:1200] + ("..." if len(d.page_content) > 1200 else ""))
    st.caption("Citations: " + format_citations(docs))
else:
    st.info("Tip: try **Show cities addressing heat islands** and set Hazard → heat in the sidebar.")
