# app/utils/ai_sql.py
def generate_sql_from_text(nl_query: str, tables: list = None) -> str:
    """
    Very small rule-based fallback. Replace with LLM integration.
    `tables` is a list of table names (strings).
    """
    t = (tables[0] if tables else "your_table")
    q = nl_query.lower()
    if "total" in q and "sales" in q:
        return f"SELECT SUM(amount) AS total_sales FROM {t};"
    if "count" in q or "number of" in q:
        return f"SELECT COUNT(*) AS cnt FROM {t};"
    if "top" in q and "by" in q:
        # naive parse: "top 10 by revenue" -> order by revenue desc limit 10
        parts = q.split()
        try:
            n = next((int(p) for p in parts if p.isdigit()), 10)
        except StopIteration:
            n = 10
        # fallback: use first numeric or 10
        return f"SELECT * FROM {t} LIMIT {n};"
    return f"-- Could not auto-generate SQL for: {nl_query}\nSELECT * FROM {t} LIMIT 50;"
