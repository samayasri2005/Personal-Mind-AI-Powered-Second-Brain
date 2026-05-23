import os
from dotenv import load_dotenv

# Load environment variables first
load_dotenv(".env")

from app.db.sql_session import SessionLocal, init_db
from app.services.external_ingestion import ExternalIngestionService
from app.db.sql_models import ExternalSignal

def test_composio_sync():
    print("Initializing Database...")
    init_db()
    db = SessionLocal()
    
    try:
        print("\n--- Testing Composio Integration ---")
        service = ExternalIngestionService(db)
        
        if not service.toolset:
            print("❌ Composio ToolSet failed to initialize. Check COMPOSIO_API_KEY in .env")
            return
            
        print("✅ Composio ToolSet initialized successfully!")
        

        print("\n--- Syncing Todoist ---")
        try:
            service.sync_todoist()
            print("✅ Todoist sync function executed without throwing exceptions.")
        except Exception as e:
            print(f"❌ Todoist sync failed: {e}")
            
        print("\n--- Syncing Slack ---")
        try:
            service.sync_slack()
            print("✅ Slack sync function executed without throwing exceptions.")
        except Exception as e:
            print(f"❌ Slack sync failed: {e}")
        
        print("\n--- Syncing Google (Calendar & Gmail) ---")
        try:
            service.sync_google()
            print("✅ Google sync function executed without throwing exceptions.")
        except Exception as e:
            print(f"❌ Google sync failed: {e}")


        print("\n--- Checking Saved Signals in Database ---")
        signals = db.query(ExternalSignal).all()
        
        if not signals:
            print("⚠️ No signals found in database. Make sure you have authorized accounts via the Composio Dashboard and there is actual data (e.g., active Jira issues or Todoist tasks).")
        else:
            print(f"✅ Found {len(signals)} signals saved in the database!\n")
            for sig in signals:
                due = sig.due_datetime.strftime('%Y-%m-%d %H:%M') if sig.due_datetime else 'No Due Date'
                print(f"[{sig.source.upper()}] ({sig.type.upper()}) {sig.title}")
                print(f"    Due: {due} | Confidence: {sig.confidence}")
                print(f"    Meta: {sig.source_metadata}")
                print("-" * 40)
                
    finally:
        db.close()

if __name__ == "__main__":
    test_composio_sync()
