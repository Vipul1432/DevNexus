"""
SQL Expert Engine — database-aware optimization, rewritten queries, and point-wise impact.
"""

import re
import sqlparse
from typing import TypedDict, NotRequired
from pathlib import Path

DATABASES = [
    "PostgreSQL",
    "MySQL",
    "SQL Server",
    "Oracle",
    "SQLite",
]

IMPACT_HIGH = "High"
IMPACT_MEDIUM = "Medium"
IMPACT_LOW = "Low"


class Optimization(TypedDict):
    title: str
    what_changed: str
    impact: str
    explanation: str
    before_snippet: str
    after_snippet: str
    category: str
    rewritten_sql: NotRequired[str]


class ExpertResult(TypedDict):
    optimized_sql: str
    optimizations: list[Optimization]
    suggestions: list[dict]
    database: str


def _format_sql(raw: str, database: str) -> str:
    """Format SQL with DB-agnostic style."""
    if not raw or not raw.strip():
        return ""
    return sqlparse.format(raw.strip(), reindent=True, keyword_case="upper")


def _limit_syntax_note(database: str) -> str:
    """Return DB-specific LIMIT/TOP syntax note for suggestions."""
    if database == "SQL Server":
        return "Use `SELECT TOP n` or `OFFSET n ROWS FETCH NEXT m ROWS ONLY`."
    if database == "Oracle":
        return "Use `FETCH FIRST n ROWS ONLY` (12c+) or `ROWNUM <= n`."
    return "Use `LIMIT n` (and `OFFSET m` for pagination)."


def _index_hint_syntax(database: str, table: str, columns: str) -> str:
    """Return DB-specific index creation/hint suggestion."""
    if database == "MySQL":
        return f"CREATE INDEX idx_{table}_{columns.replace(',', '_')} ON {table}({columns}); -- or USE INDEX in query"
    if database == "SQL Server":
        return f"CREATE INDEX idx_{table}_{columns.replace(',', '_')} ON {table}({columns}); -- or WITH (INDEX(idx))"
    if database == "Oracle":
        return f"CREATE INDEX idx_{table}_{columns.replace(',', '_')} ON {table}({columns}); -- or /*+ INDEX(t idx) */"
    if database == "PostgreSQL":
        return f"CREATE INDEX idx_{table}_{columns.replace(',', '_')} ON {table}({columns});"
    return f"CREATE INDEX idx_{table}_{columns.replace(',', '_')} ON {table}({columns});"


def _coalesce_null_aggregate(database: str, agg_expr: str) -> str:
    """Wrap aggregate in COALESCE/ISNULL/NVL for NULL when no rows."""
    if database == "SQL Server":
        return f"ISNULL({agg_expr}, 0)"
    if database == "Oracle":
        return f"NVL({agg_expr}, 0)"
    return f"COALESCE({agg_expr}, 0)"


def _add_correlated_scalar_optimization(
    text: str, upper: str, database: str,
    optimizations: list, suggestions: list,
) -> None:
    """
    Detect correlated scalar subquery in SELECT (e.g. SELECT u.id, (SELECT SUM(o.amount) FROM orders o WHERE o.user_id = u.id) FROM users u).
    Runs once per row → suggest/generate LEFT JOIN + GROUP BY rewrite.
    """
    # Pattern: ( SELECT AGGR(...) FROM inner_tbl inner_alias WHERE ... ) [AS alias]
    # and WHERE must reference an outer alias (correlation): e.g. o.user_id = u.id
    agg_pattern = r"(SUM|COUNT|MIN|MAX|AVG)\s*\(\s*([^)]+)\s*\)"
    subq_start = re.search(
        r"\(\s*SELECT\s+" + agg_pattern + r"\s+FROM\s+(\w+)\s+(\w+)\s+WHERE\s+([^)]+)\s*\)",
        text,
        re.IGNORECASE | re.DOTALL,
    )
    if not subq_start:
        return
    agg_func = subq_start.group(1).upper()
    agg_arg = subq_start.group(2).strip()  # e.g. o.amount
    inner_table = subq_start.group(3)
    inner_alias = subq_start.group(4)
    where_clause = subq_start.group(5).strip()

    # Correlation: WHERE should have inner_alias.col = outer_alias.col (or reverse)
    # Match: word.word = word.word
    corr = re.search(
        r"(\w+)\.(\w+)\s*=\s*(\w+)\.(\w+)",
        where_clause,
        re.IGNORECASE,
    )
    if not corr:
        return
    left_alias, left_col, right_alias, right_col = corr.group(1), corr.group(2), corr.group(3), corr.group(4)
    if left_alias.lower() == inner_alias.lower():
        outer_alias = right_alias
        join_on = f"{inner_alias}.{left_col} = {outer_alias}.{right_col}"
    else:
        outer_alias = left_alias
        join_on = f"{inner_alias}.{right_col} = {outer_alias}.{left_col}"

    # Main FROM: FROM main_table outer_alias
    main_from = re.search(
        rf"\bFROM\s+(\w+)\s+{re.escape(outer_alias)}\b",
        text,
        re.IGNORECASE,
    )
    if not main_from:
        return
    main_table = main_from.group(1)

    # Main SELECT list: everything before the opening ( of the scalar subquery
    select_list_end = subq_start.start()
    select_part = text[:select_list_end]
    # After "SELECT", take content; last segment before subquery is after the final comma
    select_after = re.sub(r"^\s*SELECT\s+", "", select_part, flags=re.IGNORECASE).strip()
    if "," not in select_after:
        return
    main_select_list = select_after.rsplit(",", 1)[0].strip()
    if not main_select_list:
        return
    # Normalize: ensure we have alias-prefixed columns for GROUP BY
    main_cols = [c.strip() for c in main_select_list.split(",") if c.strip()]
    group_by_list = ", ".join(main_cols)

    # Subquery alias (e.g. AS total_spent)
    after_subq = text[subq_start.end():subq_start.end() + 50]
    as_match = re.search(r"\s+AS\s+(\w+)", after_subq, re.IGNORECASE)
    agg_alias = as_match.group(1) if as_match else "agg_value"

    # Build rewritten query
    agg_expr = f"{agg_func}({agg_arg})"
    coalesced = _coalesce_null_aggregate(database, agg_expr)
    rewritten = (
        f"SELECT\n"
        f"    {main_select_list},\n"
        f"    {coalesced} AS {agg_alias}\n"
        f"FROM {main_table} {outer_alias}\n"
        f"LEFT JOIN {inner_table} {inner_alias} ON {join_on}\n"
        f"GROUP BY {group_by_list}"
    )
    rewritten = sqlparse.format(rewritten, reindent=True, keyword_case="upper")

    optimizations.append({
        "title": "Correlated scalar subquery in SELECT → JOIN + GROUP BY",
        "what_changed": "Subquery ran once per row; rewritten as a single LEFT JOIN + GROUP BY so the aggregate is computed in one pass.",
        "impact": IMPACT_HIGH,
        "explanation": "Correlated scalar subqueries in the SELECT list execute for every row of the outer query, causing N+1-style performance issues on large tables. Rewriting as LEFT JOIN + GROUP BY runs one join and one aggregation instead of N subquery executions.",
        "before_snippet": "(SELECT SUM(o.amount) FROM orders o WHERE o.user_id = u.id) AS total_spent",
        "after_snippet": "LEFT JOIN orders o ON o.user_id = u.id ... GROUP BY u.id, u.name; aggregate: COALESCE(SUM(o.amount), 0)",
        "category": "Performance",
        "rewritten_sql": rewritten,
    })


def _analyze_and_rewrite(raw: str, database: str) -> ExpertResult:
    """Produce optimized SQL and list of optimizations with impact."""
    text = raw.strip()
    upper = text.upper()
    optimizations: list[Optimization] = []
    suggestions: list[dict] = []

    # Start with formatted SQL; we'll mutate it for rewrites
    optimized = _format_sql(text, database)

    # --- 1. EXISTS (SELECT * -> SELECT 1) - actual rewrite ---
    exists_select_star = re.search(
        r"\bEXISTS\s*\(\s*SELECT\s+\*\s+FROM",
        text,
        re.IGNORECASE | re.DOTALL,
    )
    if exists_select_star:
        optimized = re.sub(
            r"(\bEXISTS\s*\(\s*SELECT)\s+\*",
            r"\1 1",
            optimized,
            flags=re.IGNORECASE,
        )
        optimizations.append({
            "title": "EXISTS subquery: SELECT * → SELECT 1",
            "what_changed": "Replaced SELECT * with SELECT 1 in EXISTS clause.",
            "impact": IMPACT_MEDIUM,
            "explanation": "EXISTS only checks presence; the engine does not need column data. SELECT 1 reduces work and is the standard pattern.",
            "before_snippet": "EXISTS (SELECT * FROM ...",
            "after_snippet": "EXISTS (SELECT 1 FROM ...",
            "category": "Performance",
        })

    # --- 2. SELECT * (no schema - add comment and suggestion) ---
    if re.search(r"SELECT\s+\*", upper):
        # Add a leading comment in optimized if not already present
        if "-- TODO: Replace * with explicit columns" not in optimized:
            optimized = re.sub(
                r"(\bSELECT)\s+(\*)",
                r"\1 \2  -- TODO: Replace * with explicit columns (id, name, ...) for better performance",
                optimized,
                count=1,
                flags=re.IGNORECASE,
            )
        optimizations.append({
            "title": "Replace SELECT * with explicit columns",
            "what_changed": "Recommend listing only needed columns instead of *.",
            "impact": IMPACT_HIGH,
            "explanation": "Reduces I/O, network transfer, and memory. Makes schema changes safer. Add the column list that your application needs.",
            "before_snippet": "SELECT *",
            "after_snippet": "SELECT id, name, ...  -- list only required columns",
            "category": "Performance",
        })

    # --- 3. Trailing comma ---
    if re.search(r",\s*\)", optimized) or re.search(r",\s*$", optimized):
        optimized = re.sub(r",\s*\)", ")", optimized)
        optimized = re.sub(r",(\s*)$", r"\1", optimized)
        optimizations.append({
            "title": "Removed trailing comma",
            "what_changed": "Trailing comma before ) or at end of list removed.",
            "impact": IMPACT_LOW,
            "explanation": "Avoids parser errors in some database engines.",
            "before_snippet": "..., )",
            "after_snippet": "... )",
            "category": "Style",
        })

    # --- 4. UPDATE without WHERE (critical - no rewrite, just suggestion) ---
    if re.search(r"\bUPDATE\s+\w+(\s+SET|\s*$)", upper) and "WHERE" not in upper:
        suggestions.append({
            "severity": "critical",
            "category": "Security",
            "title": "UPDATE without WHERE",
            "message": "May update all rows. Add a WHERE clause to limit scope.",
        })

    # --- 5. DELETE without WHERE ---
    if re.search(r"\bDELETE\s+FROM\s+\w+(\s+WHERE|\s*$)", upper) and "WHERE" not in upper:
        suggestions.append({
            "severity": "critical",
            "category": "Security",
            "title": "DELETE without WHERE",
            "message": "May delete all rows. Add a WHERE clause.",
        })

    # --- 6. WHERE column + index suggestion ---
    from_match = re.search(r"\bFROM\s+(\w+)", text, re.IGNORECASE)
    table_name = from_match.group(1) if from_match else "table"
    where_match = re.search(
        r"WHERE\s+([\w\s=.<>()'\"\-]+?)(?:\s+ORDER|\s+GROUP|\s+LIMIT|\s+OFFSET|\s*$)",
        text,
        re.IGNORECASE | re.DOTALL,
    )
    if where_match:
        cond = where_match.group(1)
        col_match = re.search(r"(\w+)\s*[=<>]", cond)
        if col_match:
            col = col_match.group(1)
            idx_syntax = _index_hint_syntax(database, table_name, col)
            optimizations.append({
                "title": "Index recommendation for WHERE clause",
                "what_changed": f"Column `{col}` is used in WHERE; an index can speed up the filter.",
                "impact": IMPACT_HIGH,
                "explanation": f"Creating an index on the filtered column often reduces full table scans. {database}-specific: {idx_syntax}",
                "before_snippet": f"WHERE {col} = ...",
                "after_snippet": f"Add index (see explanation). WHERE unchanged.",
                "category": "Performance",
            })

    # --- 7. ORDER BY + LIMIT (pagination index) ---
    order_limit = re.search(
        r"ORDER\s+BY\s+([\w\s,]+?)(?:\s+LIMIT|\s+OFFSET|\s+FETCH|\s*$)",
        upper,
        re.DOTALL,
    )
    if order_limit and re.search(r"\bLIMIT\b|\bFETCH\b|\bTOP\b", upper):
        order_cols = [c.strip() for c in order_limit.group(1).split(",") if c.strip()]
        cols_str = ", ".join(order_cols[:3]) if order_cols else "column"
        optimizations.append({
            "title": "Index for ORDER BY + limit",
            "what_changed": f"ORDER BY {cols_str} with limit; index on ({cols_str}) can avoid sort.",
            "impact": IMPACT_MEDIUM,
            "explanation": _limit_syntax_note(database) + f" Index on ({cols_str}) allows range scan instead of full sort.",
            "before_snippet": f"ORDER BY {cols_str} ... LIMIT n",
            "after_snippet": f"Add index on ({cols_str}). Query unchanged.",
            "category": "Performance",
        })

    # --- 7b. ORDER BY without LIMIT (huge dataset full sort) ---
    has_order_by = re.search(r"\bORDER\s+BY\s+", upper)
    has_limit = re.search(r"\bLIMIT\b|\bFETCH\s+FIRST\b|\bOFFSET\s+.*\bFETCH\b|\bTOP\s+\d+\b|\bROWNUM\b", upper)
    if has_order_by and not has_limit:
        order_cols_match = re.search(r"ORDER\s+BY\s+([\w\s,]+?)(?:\s*$|;|\s+FOR\b)", upper, re.DOTALL)
        cols_str = order_cols_match.group(1).strip()[:60] if order_cols_match else "columns"
        limit_note = _limit_syntax_note(database)
        optimizations.append({
            "title": "ORDER BY without LIMIT — full sort on entire result set",
            "what_changed": "Query sorts all rows but does not limit the result. On huge datasets this causes expensive full sort and high memory/temp usage.",
            "impact": IMPACT_HIGH,
            "explanation": f"Without LIMIT/TOP/FETCH, the database must sort the entire result set. On large tables this can cause high CPU, memory, and temp space usage, and slow response times. If you only need the first N rows (e.g. for display), add a limit: {limit_note} Consider an index on ORDER BY columns to reduce sort cost even when limiting.",
            "before_snippet": f"ORDER BY {cols_str} (no LIMIT)",
            "after_snippet": "Add LIMIT n / TOP n / FETCH FIRST n ROWS ONLY, or index on ORDER BY columns.",
            "category": "Performance",
        })

    # --- 8. DISTINCT without GROUP BY ---
    if re.search(r"\bDISTINCT\b", upper) and not re.search(r"\bGROUP\s+BY\b", upper):
        optimizations.append({
            "title": "Review use of DISTINCT",
            "what_changed": "DISTINCT forces a uniqueness pass; ensure it is necessary.",
            "impact": IMPACT_MEDIUM,
            "explanation": "If duplicates come from JOINs, consider fixing the JOIN or using GROUP BY instead. DISTINCT can be expensive on large result sets.",
            "before_snippet": "SELECT DISTINCT ...",
            "after_snippet": "Remove DISTINCT or replace with GROUP BY if aggregating.",
            "category": "Performance",
        })

    # --- 9. Function on column in WHERE (e.g. YEAR(date_col) = 2026) ---
    func_on_col = re.search(
        r"WHERE\s+.*?(YEAR|MONTH|DAY|UPPER|LOWER|TRIM|CAST|CONVERT)\s*\(\s*(\w+)\s*\)",
        text,
        re.IGNORECASE,
    )
    if func_on_col:
        func_name = func_on_col.group(1)
        col_name = func_on_col.group(2)
        optimizations.append({
            "title": "Sargable WHERE: avoid function on column",
            "what_changed": f"Expression uses {func_name}({col_name}); index on {col_name} may not be used.",
            "impact": IMPACT_HIGH,
            "explanation": f"Rewrite to use the column alone (e.g. for dates: {col_name} >= '2026-01-01' AND {col_name} < '2025-01-01'). Enables index use.",
            "before_snippet": f"WHERE {func_name}({col_name}) = ...",
            "after_snippet": f"WHERE {col_name} >= ... AND {col_name} < ...",
            "category": "Performance",
        })

    # --- 10. JOIN without ON ---
    if re.search(r"\bJOIN\s+\w+\s+(?:WHERE|$)", upper) and not re.search(r"\bON\s+", upper):
        suggestions.append({
            "severity": "warning",
            "category": "Style",
            "title": "JOIN without ON",
            "message": "Explicit JOIN should have an ON clause.",
        })

    # --- 10b. Correlated scalar subquery in SELECT (runs per row → rewrite as JOIN + GROUP BY) ---
    _add_correlated_scalar_optimization(text, upper, database, optimizations, suggestions)

    # --- 11. IN (subquery) vs EXISTS / JOIN ---
    in_sub = re.search(r"\bIN\s*\(\s*SELECT\s+", upper)
    if in_sub:
        optimizations.append({
            "title": "IN (subquery) vs EXISTS or JOIN",
            "what_changed": "IN (SELECT ...) can often be rewritten as EXISTS or JOIN for better performance.",
            "impact": IMPACT_MEDIUM,
            "explanation": "For existence checks use EXISTS; for fetching related columns use JOIN. Many optimizers handle EXISTS better than IN (subquery).",
            "before_snippet": "WHERE col IN (SELECT ...)",
            "after_snippet": "WHERE EXISTS (SELECT 1 FROM ... WHERE ...) or JOIN",
            "category": "Performance",
        })

    # --- 11b. NOT IN (subquery) → NOT EXISTS ---
    not_in_sub = re.search(r"\bNOT\s+IN\s*\(\s*SELECT\s+", upper)
    if not_in_sub:
        optimizations.append({
            "title": "NOT IN (subquery) → prefer NOT EXISTS",
            "what_changed": "NOT IN with a subquery can have surprising NULL semantics and is often slower than NOT EXISTS.",
            "impact": IMPACT_MEDIUM,
            "explanation": "If the subquery returns any NULL, NOT IN can yield no rows (semantic trap). NOT EXISTS is clearer and usually optimized better. Use: WHERE NOT EXISTS (SELECT 1 FROM ... WHERE col = outer.col).",
            "before_snippet": "WHERE col NOT IN (SELECT ...)",
            "after_snippet": "WHERE NOT EXISTS (SELECT 1 FROM ... WHERE ... = outer.col)",
            "category": "Performance",
        })

    # --- 11c. UNION vs UNION ALL ---
    if re.search(r"\bUNION\s+(?!ALL\b)", upper):
        optimizations.append({
            "title": "UNION removes duplicates — use UNION ALL if not needed",
            "what_changed": "UNION deduplicates results (sort/hash); if duplicates are impossible, UNION ALL avoids that cost.",
            "impact": IMPACT_HIGH,
            "explanation": "UNION implies DISTINCT across the combined result set, which can be very expensive on large datasets. If the two queries cannot produce duplicate rows (e.g. different tables, disjoint IDs), use UNION ALL for much better performance.",
            "before_snippet": "SELECT ... UNION SELECT ...",
            "after_snippet": "SELECT ... UNION ALL SELECT ... (if duplicates impossible)",
            "category": "Performance",
        })

    # --- 11d. LIKE with leading wildcard (non-sargable) ---
    like_leading = re.search(r"LIKE\s+['\"]%", text, re.IGNORECASE)
    if like_leading:
        optimizations.append({
            "title": "LIKE with leading wildcard prevents index use",
            "what_changed": "LIKE '%...' or LIKE '%...%' cannot use a B-tree index on the column; forces full scan.",
            "impact": IMPACT_HIGH,
            "explanation": "A leading % means the database cannot use an index range scan. For prefix search use LIKE 'prefix%'. For full-text search consider a full-text index or dedicated search engine.",
            "before_snippet": "WHERE col LIKE '%value%'",
            "after_snippet": "WHERE col LIKE 'value%' (prefix) or full-text search",
            "category": "Performance",
        })

    # --- 11e. HAVING used for non-aggregate filter (could be in WHERE) ---
    having_match = re.search(
        r"\bHAVING\s+(.+?)(?:\s+ORDER\s+BY|\s+LIMIT|\s*$|;)",
        upper,
        re.DOTALL,
    )
    if having_match:
        having_expr = having_match.group(1).strip()
        if not re.search(r"\b(SUM|COUNT|MIN|MAX|AVG)\s*\(", having_expr):
            optimizations.append({
                "title": "Move non-aggregate filter from HAVING to WHERE",
                "what_changed": "Filtering on non-aggregated columns in HAVING runs after grouping; moving to WHERE reduces rows before GROUP BY.",
                "impact": IMPACT_MEDIUM,
                "explanation": "Conditions on grouped columns (e.g. HAVING status = 'A') should be in WHERE so rows are filtered before aggregation, reducing work. Keep in HAVING only conditions on aggregates (e.g. HAVING SUM(amount) > 100).",
                "before_snippet": "HAVING col = value (non-aggregate)",
                "after_snippet": "WHERE col = value (before GROUP BY)",
                "category": "Performance",
            })

    # --- 11f. OFFSET / deep pagination ---
    if re.search(r"\bOFFSET\s+\d+", upper):
        optimizations.append({
            "title": "OFFSET pagination — consider keyset (seek) for large offsets",
            "what_changed": "OFFSET n skips n rows by scanning/sorting them; cost grows with n.",
            "impact": IMPACT_MEDIUM,
            "explanation": "For large OFFSET values (e.g. page 1000), the database still must compute and skip all previous rows. For better scalability use keyset pagination: WHERE (id, created) > (:last_id, :last_created) ORDER BY id, created LIMIT n.",
            "before_snippet": "ORDER BY id LIMIT 10 OFFSET 10000",
            "after_snippet": "WHERE id > :last_seen_id ORDER BY id LIMIT 10",
            "category": "Performance",
        })

    # --- 11g. OR in WHERE on different columns (index usage) ---
    or_diff_cols = re.search(
        r"WHERE\s+.*\b(\w+)\s*=\s*[^O]+?\bOR\b[^O]*\b(\w+)\s*=",
        text,
        re.IGNORECASE,
    )
    if or_diff_cols and or_diff_cols.group(1) != or_diff_cols.group(2):
        optimizations.append({
            "title": "OR on different columns can prevent index use",
            "what_changed": "OR conditions on different columns often prevent the optimizer from using indexes on both; may cause full scan.",
            "impact": IMPACT_MEDIUM,
            "explanation": "Consider UNION of two queries (each with one condition) so each branch can use an index, or IN if the values are discrete. Example: (col_a = 1 OR col_b = 2) → (SELECT ... WHERE col_a = 1 UNION ALL SELECT ... WHERE col_b = 2 AND col_a <> 1).",
            "before_snippet": "WHERE col_a = x OR col_b = y",
            "after_snippet": "Two queries with UNION ALL, or IN for single column",
            "category": "Performance",
        })

    # --- 12. Database-specific LIMIT/TOP conversion (SQL Server: LIMIT n -> TOP n) ---
    if database == "SQL Server" and re.search(r"\bLIMIT\s+(\d+)", text, re.IGNORECASE):
        limit_val = re.search(r"\bLIMIT\s+(\d+)", text, re.IGNORECASE).group(1)
        # Simple case: SELECT ... FROM ... LIMIT n -> SELECT TOP n ... FROM ...
        optimized = re.sub(
            r"\bSELECT\s+",
            f"SELECT TOP {limit_val} ",
            optimized,
            count=1,
            flags=re.IGNORECASE,
        )
        optimized = re.sub(r"\s+LIMIT\s+\d+\s*", " ", optimized, flags=re.IGNORECASE)
        optimizations.append({
            "title": "Converted LIMIT to TOP (SQL Server)",
            "what_changed": "SQL Server uses TOP n instead of LIMIT n.",
            "impact": IMPACT_MEDIUM,
            "explanation": "Syntax adjusted for SQL Server. Use TOP n after SELECT.",
            "before_snippet": "SELECT ... LIMIT " + limit_val,
            "after_snippet": "SELECT TOP " + limit_val + " ...",
            "category": "Compatibility",
        })

    # --- 13. Oracle ROWNUM / FETCH note when LIMIT present ---
    if database == "Oracle" and re.search(r"\bLIMIT\s+\d+", upper):
        optimizations.append({
            "title": "Oracle: replace LIMIT with FETCH or ROWNUM",
            "what_changed": "Oracle does not support LIMIT; use FETCH FIRST n ROWS ONLY or ROWNUM.",
            "impact": IMPACT_MEDIUM,
            "explanation": "Standard SQL: OFFSET m ROWS FETCH NEXT n ROWS ONLY. Legacy: WHERE ROWNUM <= n.",
            "before_snippet": "... LIMIT n",
            "after_snippet": "... FETCH FIRST n ROWS ONLY",
            "category": "Compatibility",
        })

    # If we generated a full-query rewrite (e.g. correlated scalar → JOIN + GROUP BY), use it
    for opt in optimizations:
        if opt.get("rewritten_sql"):
            optimized = opt["rewritten_sql"]
            break

    return ExpertResult(
        optimized_sql=optimized,
        optimizations=optimizations,
        suggestions=suggestions,
        database=database,
    )
