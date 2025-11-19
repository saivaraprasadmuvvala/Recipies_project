# app_sqlite.py
import os
import json
import sqlite3
import traceback
from typing import Optional
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

DB_PATH = "recipes.db"
app = FastAPI(title="Recipes API (SQLite)")

# Allow local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# serve static files
if not os.path.exists("static"):
    os.makedirs("static")
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/", include_in_schema=False)
def serve_index():
    return FileResponse("static/index.html")

def get_conn():
    if not os.path.exists(DB_PATH):
        raise RuntimeError("Database not found. Run parse_and_insert_sqlite.py first.")
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# helper: get columns present in the recipes table
def get_recipe_columns():
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute("PRAGMA table_info(recipes)")
        cols = [r[1] for r in cur.fetchall()]
    finally:
        conn.close()
    return cols

# helper: safe JSON parsing
def safe_json_load(s):
    try:
        return json.loads(s) if s else None
    except:
        return s

# small parser for legacy operator-based inputs (kept for compatibility)
def parse_op(value: str):
    if not value or not isinstance(value, str):
        return "=", value
    ops = ["<=", ">=", "<", ">", "==", "="]
    for op in ops:
        if value.startswith(op):
            v = value[len(op):].strip()
            if op == "==":
                op = "="
            return op, v
    return "=", value

# wrapper to log exceptions and return JSON error
@app.exception_handler(Exception)
async def all_exception_handler(request: Request, exc: Exception):
    tb = traceback.format_exc()
    print("==== Exception occurred ====")
    print(tb)
    print("==== End exception ====")
    return JSONResponse(status_code=500, content={"detail": "Internal Server Error", "error": str(exc)})

@app.get("/api/recipes")
def list_recipes(page: int = 1, limit: int = 10):
    if page < 1 or limit < 1:
        raise HTTPException(status_code=400, detail="page and limit must be >= 1")
    offset = (page - 1) * limit

    cols = get_recipe_columns()
    want = [
        "id", "title", "cuisine", "rating", "prep_time", "cook_time",
        "total_time", "serves", "calories_int", "description", "nutrients"
    ]
    selected = [c for c in want if c in cols]
    if not selected:
        selected = cols[:6] if cols else ["rowid"]

    sel_sql = ", ".join(selected)
    sql_count = "SELECT COUNT(*) FROM recipes"

    conn = get_conn()
    cur = conn.cursor()
    cur.execute(sql_count)
    total = cur.fetchone()[0]

    sql = f"SELECT {sel_sql} FROM recipes ORDER BY rating DESC LIMIT ? OFFSET ?"
    cur.execute(sql, (limit, offset))
    rows = [dict(r) for r in cur.fetchall()]

    for r in rows:
        if "nutrients" in r and r["nutrients"]:
            r["nutrients"] = safe_json_load(r["nutrients"])

    conn.close()
    return {"page": page, "limit": limit, "total": total, "data": rows}



# =====================================================================
# 🔍 NEW DEFENSIVE LOGGED SEARCH ENDPOINT (REPLACEMENT VERSION)
# =====================================================================
@app.get("/api/recipes/search")
def search(
    title: Optional[str] = None,
    cuisine: Optional[str] = None,
    calories_max: Optional[int] = None,
    rating_min: Optional[float] = None,
    total_time: Optional[str] = None,
    # legacy / alternate param names we accept
    calories: Optional[str] = None,
    rating: Optional[str] = None,
    servings: Optional[str] = None,
):
    """
    Flexible search with logs:
    - title: substring match
    - cuisine: permissive substring match; supports comma-separated lists (e.g. "Italian, Mexican")
    - calories_max / calories (operator supported)
    - rating_min / rating
    - total_time with operators
    - servings / serves
    """
    cols = get_recipe_columns()

    want = [
        "id", "title", "cuisine", "rating", "prep_time", "cook_time", "total_time",
        "serves", "servings", "calories_int", "description", "nutrients",
        "ingredients", "instructions"
    ]
    selected = [c for c in want if c in cols]
    if not selected:
        selected = cols[:8] if cols else ["rowid"]
    sel_sql = ", ".join(selected)

    where = []
    params = []

    if title:
        where.append("lower(title) LIKE lower(?)")
        params.append(f"%{title}%")

    # cuisine: be permissive — support substring match and comma-separated lists
    if cuisine and "cuisine" in cols:
        # allow multiple comma-separated cuisines (e.g. "Italian, Mexican")
        parts = [p.strip() for p in cuisine.split(',') if p.strip()]
        if len(parts) == 1:
            # substring match (case-insensitive)
            where.append("lower(cuisine) LIKE lower(?)")
            params.append(f"%{parts[0]}%")
        else:
            # build a disjunction for multiple cuisines
            sub_clauses = []
            for p in parts:
                sub_clauses.append("lower(cuisine) LIKE lower(?)")
                params.append(f"%{p}%")
            where.append("(" + " OR ".join(sub_clauses) + ")")

    if calories_max is not None and "calories_int" in cols:
        where.append("coalesce(calories_int,0) <= ?")
        params.append(int(calories_max))
    elif calories and "calories_int" in cols:
        op, val = parse_op(calories)
        try:
            iv = int(val)
            where.append(f"coalesce(calories_int,0) {op} ?")
            params.append(iv)
        except:
            pass

    if rating_min is not None and "rating" in cols:
        where.append("coalesce(rating,0) >= ?")
        params.append(float(rating_min))
    elif rating and "rating" in cols:
        op, val = parse_op(rating)
        try:
            fv = float(val)
            where.append(f"coalesce(rating,0) {op} ?")
            params.append(fv)
        except:
            pass

    if total_time:
        op, val = parse_op(total_time)
        try:
            iv = int(val)
            if "total_time" in cols:
                where.append(f"coalesce(total_time,0) {op} ?")
                params.append(iv)
        except:
            if "total_time" in cols:
                where.append("total_time LIKE ?")
                params.append(f"%{total_time}%")

    if servings and ("serves" in cols or "servings" in cols):
        key = "serves" if "serves" in cols else "servings"
        where.append(f"lower({key}) LIKE lower(?)")
        params.append(f"%{servings}%")

    sql = f"SELECT {sel_sql} FROM recipes"
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY rating DESC LIMIT 2000"

    print("SEARCH SQL:", sql)
    print("SEARCH PARAMS:", params)

    conn = get_conn()
    cur = conn.cursor()
    cur.execute(sql, tuple(params))
    rows = [dict(r) for r in cur.fetchall()]

    for r in rows:
        if "nutrients" in r and r["nutrients"]:
            try:
                r["nutrients"] = json.loads(r["nutrients"])
            except:
                r["nutrients"] = safe_json_load(r["nutrients"])

        if "serves" in r and r.get("serves"):
            r["serves"] = r["serves"]
        elif "servings" in r and r.get("servings"):
            r["serves"] = r["servings"]
        else:
            r["serves"] = None

    conn.close()
    return {"data": rows}
# =====================================================================



@app.get("/api/recipes/{recipe_id}")
def get_recipe(recipe_id: int):
    conn = get_conn()
    cur = conn.cursor()
    cols = get_recipe_columns()
    want = [
        "id", "title", "cuisine", "rating", "prep_time",
        "cook_time", "total_time", "description", "nutrients",
        "ingredients", "instructions", "serves", "calories_int"
    ]
    selected = [c for c in want if c in cols]
    sel_sql = ", ".join(selected) if selected else "*"
    sql = f"SELECT {sel_sql} FROM recipes WHERE id = ?"
    cur.execute(sql, (recipe_id,))
    row = cur.fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Recipe not found")
    r = dict(row)
    if "nutrients" in r and r["nutrients"]:
        r["nutrients"] = safe_json_load(r["nutrients"])
    return r
