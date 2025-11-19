# get_db.py
# downloads recipes.db from a shareable Google Drive "uc?export=download&id=..." link
# Safe, no external dependencies.

from urllib.request import urlopen, Request
from urllib.error import URLError, HTTPError
import sys
import os

# Put your direct download link here (Google Drive direct download format)
URL = "https://drive.google.com/uc?export=download&id=1bjFEUlSvHYo54euj1hmMqlL5F8q9St38"
OUTFILE = "recipes.db"
CHUNK = 8192

def download(url, outpath):
    req = Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urlopen(req, timeout=60) as resp:
            # If server returns non-200, raise
            if resp.status != 200:
                raise HTTPError(url, resp.status, resp.reason, resp.headers, None)
            total = resp.length or 0
            print(f"Downloading {outpath} ({total or '?'} bytes)...")
            with open(outpath + ".tmp", "wb") as f:
                while True:
                    chunk = resp.read(CHUNK)
                    if not chunk:
                        break
                    f.write(chunk)
            os.replace(outpath + ".tmp", outpath)
            print("Saved", outpath)
            return True
    except HTTPError as e:
        print("HTTP Error:", e.code, e.reason)
    except URLError as e:
        print("URL Error:", e.reason)
    except Exception as e:
        print("Failed to download:", e)
    return False

if __name__ == "__main__":
    ok = download(URL, OUTFILE)
    if not ok:
        print("Download failed", file=sys.stderr)
        sys.exit(1)
    print("Download finished")
