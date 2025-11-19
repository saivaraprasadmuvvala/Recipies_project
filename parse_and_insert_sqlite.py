import json, re, sqlite3, os
from datetime import datetime

JSON_PATH = "US_recipes_null.Pdf.json"
DB_PATH = "recipes.db"

def parse_int(x):
    try:
        if x is None: return None
        if isinstance(x, (int, float)): return int(x)
        s = str(x).strip()
        if s.lower() in ('nan','none','null',''): return None
        m = re.search(r'(\d+)', s)
        return int(m.group(1)) if m else None
    except:
        return None

def parse_float(x):
    try:
        if x is None: return None
        if isinstance(x, (int, float)): return float(x)
        s = str(x).strip()
        if s.lower() in ('nan','none','null',''): return None
        m = re.findall(r'[-+]?\d*\.?\d+', s)
        return float(m[0]) if m else None
    except:
        return None

def extract_calories(nutrients):
    if not nutrients: return None
    if isinstance(nutrients, dict):
        cal = nutrients.get('calories')
    else:

        try:
            dd = json.loads(nutrients)
            cal = dd.get('calories')
        except:
            cal = None
    if cal is None: return None
    return parse_int(cal)

def load_json():
    with open(JSON_PATH, 'r', encoding='utf-8') as f:
        data = json.load(f)
    if isinstance(data, dict):
        recs = list(data.values())
    elif isinstance(data, list):
        recs = data
    else:
        recs = []
    return recs

def ensure_db():
    if not os.path.exists(DB_PATH):
        # create DB and table
        with sqlite3.connect(DB_PATH) as conn:
            cur = conn.cursor()
            cur.executescript(open('create_tables_sqlite.sql','r',encoding='utf-8').read())
            conn.commit()

def insert_records(prepared):
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        sql = """
        INSERT INTO recipes
        (cuisine,title,rating,prep_time,cook_time,total_time,description,nutrients,calories_int,serves,url,ingredients,instructions,created_at)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """
        rows = []
        for p in prepared:
            rows.append((
                p['cuisine'], p['title'], p['rating'],
                p['prep_time'], p['cook_time'], p['total_time'],
                p['description'], json.dumps(p['nutrients']) if p['nutrients'] is not None else None,
                p['calories_int'], p['serves'], p['url'],
                json.dumps(p['ingredients']) if p['ingredients'] is not None else None,
                json.dumps(p['instructions']) if p['instructions'] is not None else None,
                datetime.utcnow().isoformat()
            ))
        cur.executemany(sql, rows)
        conn.commit()
        print(f"Inserted {len(rows)} records into {DB_PATH}")

def prepare_records(recs):
    out = []
    for r in recs:
        cuisine = r.get('cuisine')
        title = r.get('title')
        rating = parse_float(r.get('rating'))
        prep_time = parse_int(r.get('prep_time') or r.get('prepTime'))
        cook_time = parse_int(r.get('cook_time') or r.get('cookTime'))
        total_time = parse_int(r.get('total_time') or r.get('totalTime'))
        description = r.get('description')
        nutrients = r.get('nutrients')
        serves = r.get('serves')
        url = r.get('URL') or r.get('Url') or r.get('url')
        ingredients = r.get('ingredients') or []
        instructions = r.get('instructions') or []
        calories_int = extract_calories(nutrients)

        out.append({
            'cuisine': cuisine, 'title': title, 'rating': rating,
            'prep_time': prep_time, 'cook_time': cook_time, 'total_time': total_time,
            'description': description, 'nutrients': nutrients, 'serves': serves,
            'url': url, 'ingredients': ingredients, 'instructions': instructions,
            'calories_int': calories_int
        })
    return out

if __name__ == "__main__":
    print("Preparing DB (SQLite)...")
    ensure_db()
    print("Loading JSON...")
    recs = load_json()
    print(f"Loaded {len(recs)} records from JSON")
    prepared = prepare_records(recs)
    print("Inserting records...")
    insert_records(prepared)
    print("All done.")
