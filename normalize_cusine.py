# normalize_cuisine.py
# Run this once to add/normalize a cuisine_norm column in recipes.db
# Usage: python normalize_cuisine.py

import sqlite3
import re

DB = "recipes.db"

# mapping: keyword -> canonical category (prefer short canonical names)
MAPPING = {
    "indian": "Indian",
    "mexican": "Mexican",
    "mex": "Mexican",
    "italian": "Italian",
    "pizza": "Italian",
    "american": "American",
    "southern": "American",
    "usa": "American",
    "us": "American",
    "chinese": "Chinese",
    "szechuan": "Chinese",
    "sichuan": "Chinese",
    "french": "French",
    "thai": "Thai",
    "japanese": "Japanese",
    "japan": "Japanese",
    "korean": "Korean",
    "mediterranean": "Mediterranean",
    "greek": "Mediterranean",
    "middle east": "Middle Eastern",
    "middle-eastern": "Middle Eastern",
    "middle_east": "Middle Eastern",
    "spanish": "Spanish",
    "mexico": "Mexican",
    "british": "British",
    "brit": "British",
    "german": "German",
    "vietnamese": "Vietnamese",
    "filipino": "Filipino",
    "cajun": "Cajun",
    "caribbean": "Caribbean",
    "latin": "Latin American",
    "latin american": "Latin American",
    "americanized": "American",
    "bbq": "American",
    "barbecue": "American"
}

def canonicalize_token(tok):
    t = tok.lower().strip()
    t = re.sub(r'[^a-z0-9 ]+', ' ', t)  # remove punctuation
    t = t.strip()
    # try direct mapping by keywords
    for kw, canonical in MAPPING.items():
        if kw in t:
            return canonical
    # if token shorter than 20 chars, attempt Titlecase token as fallback
    if 0 < len(t) <= 30:
        return t.title()
    return None

def normalize_cuisine_text(text):
    if not text:
        return None
    # split on common separators
    parts = re.split(r'[,\|;/\\]+', text)
    found = []
    for p in parts:
        p = p.strip()
        if not p:
            continue
        c = canonicalize_token(p)
        if c:
            if c not in found:
                found.append(c)
    if found:
        # store as comma-separated canonical categories
        return ", ".join(found)
    # final fallback: return the trimmed original (shortened)
    s = text.strip()
    return s if len(s) <= 60 else s[:60]

def main():
    con = sqlite3.connect(DB)
    cur = con.cursor()

    # add cuisine_norm column if not exists
    cols = [r[1] for r in cur.execute("PRAGMA table_info(recipes)").fetchall()]
    if "cuisine_norm" not in cols:
        print("Adding cuisine_norm column...")
        cur.execute("ALTER TABLE recipes ADD COLUMN cuisine_norm TEXT")
        con.commit()
    else:
        print("cuisine_norm column already present.")

    # iterate rows and update cuisine_norm
    cur.execute("SELECT id, cuisine FROM recipes")
    rows = cur.fetchall()
    total = len(rows)
    print(f"Found {total} rows. Normalizing...")

    updates = 0
    for idx, (rid, cuisine) in enumerate(rows, start=1):
        norm = normalize_cuisine_text(cuisine or "")
        # write only if non-empty
        if norm:
            cur.execute("UPDATE recipes SET cuisine_norm = ? WHERE id = ?", (norm, rid))
            updates += 1
        if idx % 500 == 0:
            con.commit()
            print(f"Processed {idx}/{total} rows...")

    con.commit()
    print(f"Normalization complete. Updated {updates} rows.")
    con.close()

if __name__ == "__main__":
    main()
