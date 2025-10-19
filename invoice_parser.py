
import re, io, pdfplumber, pandas as pd

UNIT_MAP = {"ud":"unit","uds":"unit","unidad":"unit","unidades":"unit","u":"unit","unit":"unit",
            "kg":"kg","kgr":"kg","kgs":"kg","g":"g","gr":"g","grs":"g","l":"L","lt":"L","lts":"L","ml":"ml"}

def _to_float(x: str):
    x = str(x).strip().replace("€","").replace("EUR","")
    x = x.replace(".","").replace(",",".") if x.count(",")==1 and x.count(".")>1 else x.replace(",",".")
    try: return float(x)
    except: return None

def _norm_unit(u: str):
    u = u.strip().lower().replace(".","")
    return UNIT_MAP.get(u, u)

def _to_base_qty(qty: float, unit: str):
    if unit == "g":  return qty/1000.0, "kg"
    if unit == "ml": return qty/1000.0, "L"
    return qty, unit

def extract_lines(text: str):
    rows = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or len(line)<5: continue
        m = re.search(r"(?P<desc>[^0-9]{3,}?)\s+(?P<qty>\d+(?:[.,]\d+)?)\s*(?P<unit>(?:kg|kgr|kgs|g|gr|grs|l|lt|lts|ml|ud|uds|u|unidad|unidades|unit))\b.*?(?P<total>\d+(?:[.,]\d+)?)\s*€?", line, re.IGNORECASE)
        if not m:
            m = re.search(r"(?P<desc>[^0-9]{3,}?)\s+(?P<total>\d+(?:[.,]\d+)?)\s*€?\s+.*?(?P<qty>\d+(?:[.,]\d+)?)\s*(?P<unit>(?:kg|kgr|kgs|g|gr|grs|l|lt|lts|ml|ud|uds|u|unidad|unidades|unit))\b", line, re.IGNORECASE)
        if not m: continue
        desc = re.sub(r"\s+"," ", m.group("desc")).strip(" .:-")
        qty = _to_float(m.group("qty")); unit = _norm_unit(m.group("unit")); total = _to_float(m.group("total"))
        if qty is None or total is None: continue
        qty, unit = _to_base_qty(qty, unit)
        rows.append({"ingredient": desc, "qty": qty, "unit": unit, "total_cost_gross": total})
    df = pd.DataFrame(rows)
    if df.empty: return []
    df = df.groupby(["ingredient","unit"], as_index=False).agg({"qty":"sum","total_cost_gross":"sum"})
    return df.to_dict(orient="records")

def parse_invoice_bytes(pdf_bytes: bytes) -> pd.DataFrame:
    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        text = "\n".join(page.extract_text() or "" for page in pdf.pages)
    rows = extract_lines(text)
    return pd.DataFrame(rows, columns=["ingredient","qty","unit","total_cost_gross"])
