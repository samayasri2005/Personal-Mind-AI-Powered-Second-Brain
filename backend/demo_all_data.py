import os
import time
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv(".env")

from app.db.sql_session import SessionLocal, init_db
from app.services.external_ingestion import ExternalIngestionService
from app.db.sql_models import ExternalSignal, Document, Task

def print_header(text):
    print("\n" + "="*60)
    print(f" {text.center(58)} ")
    print("="*60)

def print_item(source, type, title, detail=""):
    source_colors = {
        "todoist": "\033[91m", # Red
        "github": "\033[94m",  # Blue
        "gmail": "\033[92m",   # Green
        "gcal": "\033[93m",    # Yellow
        "notion": "\033[36m",  # Cyan (changed from purple for better contrast)
        "slack": "\033[96m",   # Light Cyan
    }
    reset = "\033[0m"
    color = source_colors.get(source.lower(), "")
    
    print(f"{color}[{source.upper()}]{reset} {type.upper()}: {title}")
    if detail:
        print(f"    └─ {detail}")

def run_golden_demo():
    print_header("PersonalMind: AI Second Brain - Multi-Source Demo")
    
    init_db()
    db = SessionLocal()
    service = ExternalIngestionService(db)
    
    print("\n🚀 Starting Real-Time Sync via Composio...")
    print("Connecting to: Todoist, Google Calendar, Gmail, GitHub, Notion...")
    
    # Run sync
    try:
        service.sync_all()
        print("✅ Sync Complete!")
    except Exception as e:
        print(f"❌ Sync failed: {e}")

    # 1. Fetch External Data
    print_header("1. INTEGRATED EXTERNAL SIGNALS")
    signals = db.query(ExternalSignal).order_by(ExternalSignal.source).all()
    
    if not signals:
        print("No external signals found. Make sure you've authorized your accounts.")
    else:
        for sig in signals:
            due = sig.due_datetime.strftime('%Y-%m-%d') if sig.due_datetime else "No deadline"
            print_item(sig.source.value, sig.type.value, sig.title, f"Deadline: {due}")

    # 2. Fetch Personal Knowledge (Documents)
    print_header("2. PROCESSED KNOWLEDGE BASE (PARA)")
    docs = db.query(Document).all()
    for doc in docs:
        print_item("Local", doc.para_type or "Document", doc.title, f"Format: {doc.type}")

    # 3. Extracted Tasks
    print_header("3. AI-EXTRACTED ACTION ITEMS")
    tasks = db.query(Task).all()
    for t in tasks:
        status = "✅" if t.status == "completed" else "⏳"
        print(f"{status} {t.title}")

    print("\n" + "="*60)
    print(" DEMO READY: Open the Web UI to see the Knowledge Graph visualization! ")
    print("="*60 + "\n")
    
    db.close()

if __name__ == "__main__":
    run_golden_demo()
