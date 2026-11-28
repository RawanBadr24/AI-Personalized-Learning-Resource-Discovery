import json,re
def parse_json(raw,default):
    if not raw: return default
    raw=re.sub(r"^```(?:json)?|```$","",raw.strip(),flags=re.M).strip()
    try: return json.loads(raw)
    except Exception:
        m=re.search(r"\{.*\}|\[.*\]",raw,re.S)
        if m:
            try: return json.loads(m.group())
            except Exception: pass
    return default
