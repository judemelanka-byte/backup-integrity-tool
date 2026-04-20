import schedule
import time
import threading
import hashlib

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import os, zipfile, shutil
from datetime import datetime

app = FastAPI()


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BACKUP_FOLDER = "Backups"
RESTORE_FOLDER = "Restored"
LOG_FILE = "Logs/backup_log.txt"


def clean_restore():
    if os.path.exists(RESTORE_FOLDER):
        shutil.rmtree(RESTORE_FOLDER, ignore_errors=True)
    os.makedirs(RESTORE_FOLDER, exist_ok=True)


def generate_hash(file_path):
    sha256 = hashlib.sha256()

    with open(file_path, "rb") as f:
        while chunk := f.read(4096):
            sha256.update(chunk)

    return sha256.hexdigest()


# database validation
def validate_database_file(file_path):
    try:
        if file_path.endswith(".sql"):
            with open(file_path, "r", errors="ignore") as f:
                content = f.read(100)

                if "CREATE TABLE" in content or "INSERT INTO" in content:
                    return True

        elif file_path.endswith(".db"):
            import sqlite3
            conn = sqlite3.connect(file_path)
            conn.execute("SELECT name FROM sqlite_master LIMIT 1;")
            conn.close()
            return True

    except:
        return False

    return False



def latest_backup():
    files = [f for f in os.listdir(BACKUP_FOLDER) if f.endswith(".zip")]
    if not files:
        return None
    return sorted(files)[-1]


def restore(file):
    with zipfile.ZipFile(os.path.join(BACKUP_FOLDER, file), 'r') as zip_ref:
        zip_ref.extractall(RESTORE_FOLDER)


def verify():
    files = os.listdir(RESTORE_FOLDER)

    if not files:
        return False, []

    file_results = []

    for f in files:
        path = os.path.join(RESTORE_FOLDER, f)

        if os.path.isdir(path):
            continue

        if os.path.getsize(path) == 0:
            return False, []

        # hashing
        file_hash = generate_hash(path)

        file_results.append({
            "name": f,
            "hash": file_hash
        })

        # DB validation
        if f.endswith(".sql") or f.endswith(".db"):
            if not validate_database_file(path):
                return False, []

    return True, file_results


# FIXED LOG FUNCTION
def log(message):
    with open(LOG_FILE, "a") as f:
        f.write(f"[{datetime.now()}] {message}\n")


# Endpoint 1
@app.get("/")
def home():
    return {"message": "Backup Integrity Server Running"}


# Endpoint 2
@app.get("/test-backup")
def test_backup():
    try:
        clean_restore()
        backup = latest_backup()

        if not backup:
            log("FAIL - No backup found")
            return {"status": "FAIL"}

        restore(backup)

        is_valid, files = verify()

        if is_valid:
            log("PASS")
            return {
                "status": "PASS",
                "files": files
            }
        else:
            log("FAIL")
            return {"status": "FAIL"}

    except Exception as e:
        log(f"ERROR: {str(e)}")
        return {"status": "ERROR"}


#  VIEW LOGS API
@app.get("/logs")
def get_logs():
    if not os.path.exists(LOG_FILE):
        return {"logs": []}

    with open(LOG_FILE, "r") as f:
        return {"logs": f.readlines()}


# AUTOMATION SECTION
def scheduled_job():
    print("⏰ Running automatic backup test...")
    test_backup()


schedule.every(1).minutes.do(scheduled_job)


def run_scheduler():
    while True:
        schedule.run_pending()
        time.sleep(1)


threading.Thread(target=run_scheduler, daemon=True).start()