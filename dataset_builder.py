import re
import csv
import sqlite3
from pathlib import Path
from typing import Dict, List, Optional, Tuple

REGION_COLUMNS = [
    "Reg_Africa",
    "Reg_East asia",
    "Reg_Europe",
    "Reg_middle east",
    "Reg_North America",
    "Reg_South America",
    "Reg_South Asia",
]

PLAN_TYPE_COLUMNS = [
    "Plan_Adaptation",
    "Plan_A&M",
    "Plan_Mitigation",
]

INFRA_COLUMNS = [
    "Infra_Elec_Grid",
    "Infra_DWT",
    "Infra_WWT",
    "Infra_T_PT",
    "Infra_EV",
    "Infra_C/H",
    "Infra_Green",
    "Infra_WM",
    "Infra_BU",
    "Infra_other",
]

CLIMATE_RISK_COLUMNS = [
    "CR_SLR",
    "CR_Dr",
    "CR_PV",
    "CR_IFIH",
    "CR_EPIF",
    "CR_AirPol",
    "CR_WaterPol",
    "CR_Pol",
    "CR_UHI",
    "CR_Other",
]

DISASTER_COLUMNS = [
    "ND_EQ",
    "ND_HC",
    "ND_Dr",
    "ND_F/ER",
    "ND_Other Hazards",
]

FINANCE_COLUMNS = [
    "Fin_NG",
    "Fin_SNG",
    "Fin_LG",
    "Fin_PSC",
    "Fin_C/N",
    "Fin_I/P",
    "Fin_In_N/G",
    "Fin_Other",
]

CLIMATE_REPORT_COLUMNS = [
    "Plan_Yes",
    "Plan_No",
]

STAKEHOLDER_COLUMNS = [
    "SH_NG",
    "SH_SNG",
    "SH_LG",
    "SH_PSC",
    "SH_C/N-I",
    "SH_C/N-L/S",
    "SH_I/C",
    "SH_I-N/G",
    "SH-A/S",
    "SH_Other",
]

ALL_CODE_COLUMNS = (
    REGION_COLUMNS
    + PLAN_TYPE_COLUMNS
    + INFRA_COLUMNS
    + CLIMATE_RISK_COLUMNS
    + DISASTER_COLUMNS
    + FINANCE_COLUMNS
    + CLIMATE_REPORT_COLUMNS
    + STAKEHOLDER_COLUMNS
)


CITY_REGION_MAP = {
    "lagos": "Reg_Africa",
    "cairo": "Reg_Africa",
    "johannesburg": "Reg_Africa",
    "kinshasa": "Reg_Africa",
    "nairobi": "Reg_Africa",
    "accra": "Reg_Africa",
    "addis ababa": "Reg_Africa",
    "tokyo": "Reg_East asia",
    "seoul": "Reg_East asia",
    "beijing": "Reg_East asia",
    "shanghai": "Reg_East asia",
    "hong kong": "Reg_East asia",
    "manila": "Reg_East asia",
    "london": "Reg_Europe",
    "paris": "Reg_Europe",
    "amsterdam": "Reg_Europe",
    "berlin": "Reg_Europe",
    "madrid": "Reg_Europe",
    "istanbul": "Reg_middle east",
    "riyadh": "Reg_middle east",
    "dubai": "Reg_middle east",
    "tehran": "Reg_middle east",
    "new york": "Reg_North America",
    "los angeles": "Reg_North America",
    "chicago": "Reg_North America",
    "toronto": "Reg_North America",
    "mexico city": "Reg_North America",
    "sao paulo": "Reg_South America",
    "buenos aires": "Reg_South America",
    "rio de janeiro": "Reg_South America",
    "bogota": "Reg_South America",
    "lima": "Reg_South America",
    "delhi": "Reg_South Asia",
    "mumbai": "Reg_South Asia",
    "dhaka": "Reg_South Asia",
    "karachi": "Reg_South Asia",
    "bangkok": "Reg_South Asia",
    "jakarta": "Reg_South Asia",
}


KEYWORDS: Dict[str, List[str]] = {
    "Infra_Elec_Grid": [
        "electric grid",
        "transmission",
        "solar",
        "wind",
        "microgrid",
        "distributed energy",
        "power grid",
    ],
    "Infra_DWT": ["drinking water treatment", "potable water", "water treatment plant"],
    "Infra_WWT": ["wastewater treatment", "sewage treatment", "waste water treatment"],
    "Infra_T_PT": ["public transport", "transit", "metro", "bus rapid transit", "rail"],
    "Infra_EV": ["ev charging", "electric vehicle charging", "charging station"],
    "Infra_C/H": ["highway", "roadway", "arterial road", "car traffic", "expressway"],
    "Infra_Green": ["green infrastructure", "rain garden", "bioswale", "wetland", "urban greening"],
    "Infra_WM": ["waste management", "landfill", "solid waste", "waste diversion"],
    "Infra_BU": ["building retrofit", "building upgrade", "energy efficiency", "rooftop", "heating"],
    "CR_SLR": ["sea level rise", "coastal inundation", "storm surge"],
    "CR_Dr": ["drought", "water scarcity", "dry spell"],
    "CR_PV": ["precipitation variability", "rainfall variability", "changing rainfall"],
    "CR_IFIH": ["extreme heat", "heatwave", "heat stress", "increased heat"],
    "CR_EPIF": ["inland flooding", "extreme precipitation", "flash flood", "flooding"],
    "CR_AirPol": ["air pollution", "pm2.5", "particulate matter", "ozone"],
    "CR_WaterPol": ["water pollution", "water quality"],
    "CR_Pol": ["soil pollution", "noise pollution", "marine pollution", "pollution"],
    "CR_UHI": ["urban heat island", "uhi"],
    "ND_EQ": ["earthquake", "seismic"],
    "ND_HC": ["hurricane", "cyclone", "typhoon"],
    "ND_Dr": ["drought"],
    "ND_F/ER": ["flood", "extreme rainfall", "heavy rain", "river overflow"],
    "Fin_NG": ["national government", "federal government", "national ministry"],
    "Fin_SNG": ["state government", "province", "provincial government", "regional government"],
    "Fin_LG": ["city budget", "local government", "municipal budget", "city government"],
    "Fin_PSC": ["private sector", "corporate", "public-private partnership", "ppp"],
    "Fin_C/N": ["ngo", "cso", "civil society", "non-governmental"],
    "Fin_I/P": ["citizen", "household", "individual", "public participation"],
    "Fin_In_N/G": ["united nations", "un ", "world bank", "multilateral", "development bank"],
    "SH_NG": ["national government", "federal government", "national ministry"],
    "SH_SNG": ["state government", "province", "regional authority"],
    "SH_LG": ["municipality", "city government", "local authority"],
    "SH_PSC": ["private sector", "business", "corporation", "industry"],
    "SH_C/N-I": ["international ngo", "international organization", "global ngo"],
    "SH_C/N-L/S": ["local ngo", "community organization", "grassroots"],
    "SH_I/C": ["citizens", "residents", "community members", "households"],
    "SH_I-N/G": ["un", "world bank", "international institution", "national institution"],
    "SH-A/S": ["university", "research institute", "academic", "scientific"],
}


def _normalize(text: str) -> str:
    text = text.lower()
    text = re.sub(r"\s+", " ", text)
    return text


def _detect_region(text_blob: str, city: str) -> str:
    city_key = (city or "").strip().lower()
    if city_key in CITY_REGION_MAP:
        return CITY_REGION_MAP[city_key]

    for known_city, region_col in CITY_REGION_MAP.items():
        if known_city in text_blob:
            return region_col

    if "africa" in text_blob:
        return "Reg_Africa"
    if "europe" in text_blob:
        return "Reg_Europe"
    if "north america" in text_blob:
        return "Reg_North America"
    if "south america" in text_blob:
        return "Reg_South America"
    if "south asia" in text_blob:
        return "Reg_South Asia"
    if "middle east" in text_blob:
        return "Reg_middle east"
    if "east asia" in text_blob:
        return "Reg_East asia"

    return ""


def _detect_plan_type(text_blob: str) -> str:
    has_adapt = any(x in text_blob for x in ["adaptation", "resilience", "climate risk"])
    has_mitig = any(x in text_blob for x in ["mitigation", "decarbon", "net zero", "emission reduction"])

    if has_adapt and has_mitig:
        return "Plan_A&M"
    if has_adapt:
        return "Plan_Adaptation"
    if has_mitig:
        return "Plan_Mitigation"
    return "Plan_Adaptation"


def _set_other_if_none(record: Dict[str, int], cols: List[str], other_col: str) -> None:
    if sum(record[c] for c in cols if c != other_col) == 0:
        record[other_col] = 1


def encode_chunk(passage: str, metadata: Dict, chunk_id: str) -> Dict:
    source = str(metadata.get("source", ""))
    city = str(metadata.get("city", "Unknown"))
    page = metadata.get("page", "")
    year = metadata.get("year", "")

    text_blob = _normalize(f"{source} {city} {passage}")

    row: Dict[str, object] = {
        "chunk_id": chunk_id,
        "city": city,
        "year": year,
        "page": page,
        "source": source,
        "passage": passage,
    }
    row.update({col: 0 for col in ALL_CODE_COLUMNS})

    # Pass 1: document-level inference
    region_col = _detect_region(text_blob, city)
    if region_col:
        row[region_col] = 1

    plan_col = _detect_plan_type(text_blob)
    row[plan_col] = 1

    report_yes = any(
        kw in text_blob
        for kw in ["climate", "adaptation", "resilience", "hazard", "mitigation", "action plan"]
    )
    row["Plan_Yes"] = 1 if report_yes else 0
    row["Plan_No"] = 0 if report_yes else 1

    # Pass 2: chunk-level coding via controlled vocab
    for col, kws in KEYWORDS.items():
        if any(kw in text_blob for kw in kws):
            row[col] = 1

    # Pass 3: normalize OTHER buckets
    _set_other_if_none(row, INFRA_COLUMNS, "Infra_other")
    _set_other_if_none(row, CLIMATE_RISK_COLUMNS, "CR_Other")
    _set_other_if_none(row, DISASTER_COLUMNS, "ND_Other Hazards")
    _set_other_if_none(row, FINANCE_COLUMNS, "Fin_Other")
    _set_other_if_none(row, STAKEHOLDER_COLUMNS, "SH_Other")

    return row


def get_collections_and_counts(db_dir: Path) -> List[Tuple[str, int]]:
    db_file = db_dir / "chroma.sqlite3"
    if not db_file.exists():
        return []

    conn = sqlite3.connect(str(db_file))
    cur = conn.cursor()
    rows = cur.execute(
        """
        SELECT c.name, COUNT(e.id) AS doc_count
        FROM collections c
        LEFT JOIN segments s ON c.id = s.collection
        LEFT JOIN embeddings e ON s.id = e.segment_id
        GROUP BY c.name
        ORDER BY doc_count DESC
        """
    ).fetchall()
    conn.close()
    return [(str(name), int(count or 0)) for name, count in rows]


def _extract_chunks_sqlite(db_dir: Path, collection_name: str, limit: Optional[int]) -> List[Dict]:
    db_file = db_dir / "chroma.sqlite3"
    conn = sqlite3.connect(str(db_file))
    cur = conn.cursor()

    base_query = """
        SELECT e.id, e.embedding_id, ef.c0
        FROM collections c
        JOIN segments s ON s.collection = c.id
        JOIN embeddings e ON e.segment_id = s.id
        JOIN embedding_fulltext_search_content ef ON ef.id = e.id
        WHERE c.name = ?
        ORDER BY e.id
    """
    if limit is not None:
        base_query += f" LIMIT {int(limit)}"

    doc_rows = cur.execute(base_query, (collection_name,)).fetchall()
    if not doc_rows:
        conn.close()
        return []

    row_ids = [int(r[0]) for r in doc_rows]
    placeholders = ",".join("?" for _ in row_ids)
    meta_query = f"""
        SELECT em.id, em.key,
               COALESCE(em.string_value, CAST(em.int_value AS TEXT), CAST(em.float_value AS TEXT), CAST(em.bool_value AS TEXT))
        FROM embedding_metadata em
        WHERE em.id IN ({placeholders})
    """
    meta_rows = cur.execute(meta_query, row_ids).fetchall()
    conn.close()

    metadata_by_id: Dict[int, Dict[str, str]] = {}
    for row_id, key, value in meta_rows:
        metadata_by_id.setdefault(int(row_id), {})[str(key)] = "" if value is None else str(value)

    chunks: List[Dict] = []
    for row_id, embedding_id, passage in doc_rows:
        chunks.append(
            {
                "chunk_id": str(embedding_id),
                "passage": "" if passage is None else str(passage),
                "metadata": metadata_by_id.get(int(row_id), {}),
            }
        )
    return chunks


def build_dataset(
    db_dir: Path,
    output_csv: Path,
    collection_name: Optional[str] = None,
    limit: Optional[int] = None,
) -> Dict[str, object]:
    collections = get_collections_and_counts(db_dir)
    if not collections:
        raise RuntimeError("No Chroma collections found in vectorstore")

    selected_collection = collection_name or collections[0][0]
    chunks = _extract_chunks_sqlite(db_dir=db_dir, collection_name=selected_collection, limit=limit)
    rows = [encode_chunk(chunk["passage"], chunk["metadata"], chunk["chunk_id"]) for chunk in chunks]

    output_csv.parent.mkdir(parents=True, exist_ok=True)
    columns = ["chunk_id", "city", "year", "page", "source", "passage"] + ALL_CODE_COLUMNS
    with output_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)

    return {
        "collection": selected_collection,
        "rows": int(len(rows)),
        "columns": columns,
        "output_csv": str(output_csv),
    }
