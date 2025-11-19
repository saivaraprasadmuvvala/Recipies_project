# get_db.py
# Downloads the SQLite database from Google Drive if it does not exist already

import os
import requests

DB_FILENAME = "recipes.db"
DIRECT_URL = "https://drive.google.com/uc?export=download&id=1bjFEUlSvHYo54euj1hmMqlL5F8q9St38"

def download_db():
    # Skip download if file already exists
    if os.path.exists(DB_FILENAME):
        print(f"{DB_FILENAME} already exists — skipping download")
        return
    
    print(f"Downloading {DB_FILENAME} from Google Drive...")
    
    response = requests.get(DIRECT_URL, stream=True)
    response.raise_for_status()

    with open(DB_FILENAME, "wb") as f:
        for chunk in response.iter_content(chunk_size=8192):
            if chunk:
                f.write(chunk)

    print(f"Downloaded {DB_FILENAME} successfully.")

if __name__ == "__main__":
    download_db()
