# server.py
# -----------------------------
# سيرفر Flask بسيط يفك Egypt.7z مرة واحدة ويبحث داخل ملفات .txt
# -----------------------------

from flask import Flask, request, jsonify
import py7zr
import os
import io
import requests
import tempfile
import logging

# إعداد اللوجز
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# رابط تحميل الأرشيف من Google Drive
DRIVE_URL = "https://drive.usercontent.google.com/download?id=1lUfEUNB2rA7LLgKu_QKS70gvrmql2hVv&export=download&authuser=0"

# مجلد مؤقت لحفظ الملفات المفكوكة
EXTRACT_DIR = "egypt_data"
os.makedirs(EXTRACT_DIR, exist_ok=True)

# تحميل الملف من Google Drive إلى BytesIO
def download_7z_from_drive(url):
    logger.info("📥 جاري تحميل Egypt.7z من Google Drive ...")
    r = requests.get(url, stream=True)
    r.raise_for_status()
    data = io.BytesIO()
    for chunk in r.iter_content(chunk_size=1024 * 1024):
        if chunk:
            data.write(chunk)
    data.seek(0)
    logger.info("✅ تم تحميل الملف بالكامل في الذاكرة.")
    return data

# فك الضغط مرة واحدة فقط عند التشغيل
def extract_once():
    if any(fname.endswith(".txt") for fname in os.listdir(EXTRACT_DIR)):
        logger.info("📦 الملفات المفكوكة موجودة بالفعل.")
        return
    logger.info("📦 جاري فك ضغط Egypt.7z ...")
    data = download_7z_from_drive(DRIVE_URL)
    with py7zr.SevenZipFile(data, mode="r") as archive:
        archive.extractall(path=EXTRACT_DIR)
    logger.info("✅ تم فك ضغط الملفات داخل egypt_data/")

# البحث داخل ملفات txt
def search_in_txt_files(query, max_results=10):
    results = []
    encodings = ['utf-8', 'utf-8-sig', 'cp1256', 'windows-1256', 'latin-1']
    query_clean = query.strip().replace(" ", "").replace("-", "")
    for root, dirs, files in os.walk(EXTRACT_DIR):
        for fname in files:
            if not fname.endswith(".txt"):
                continue
            path = os.path.join(root, fname)
            for enc in encodings:
                try:
                    with open(path, 'r', encoding=enc) as f:
                        lines = f.readlines()
                    break
                except Exception:
                    continue
            for i, line in enumerate(lines):
                line_clean = line.replace(" ", "").replace("-", "")
                if query_clean in line_clean:
                    results.append({
                        "file": fname,
                        "line_number": i + 1,
                        "text": line.strip()
                    })
                    if len(results) >= max_results:
                        return results
    return results

# إنشاء السيرفر
app = Flask(__name__)

@app.route("/")
def home():
    return jsonify({"status": "ok", "message": "Egypt search server running"})

@app.route("/search")
def search():
    query = request.args.get("query", "")
    if not query:
        return jsonify({"error": "no query provided"}), 400
    logger.info(f"🔍 طلب بحث عن: {query}")
    results = search_in_txt_files(query)
    return jsonify({"query": query, "results": results})

if __name__ == "__main__":
    extract_once()
    app.run(host="0.0.0.0", port=8080)
