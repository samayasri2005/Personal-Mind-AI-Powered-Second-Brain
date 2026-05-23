from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy.orm import Session
from app.db.sql_session import SessionLocal
from app.services.task_service import get_upcoming_tasks
from app.services.external_ingestion import ExternalIngestionService
import logging

logger = logging.getLogger(__name__)

def check_task_reminders():
    """Check for upcoming tasks and print reminders"""
    db = SessionLocal()
    try:
        tasks = get_upcoming_tasks(db, hours=24)
        
        if tasks:
            print("\n" + "="*50)
            print("📋 TASK REMINDERS")
            print("="*50)
            for task in tasks:
                print(f"⏰ {task.title}")
                if task.due_date:
                    print(f"   Due: {task.due_date.strftime('%Y-%m-%d %H:%M')}")
                print()
            print("="*50 + "\n")
        
    finally:
        db.close()

def sync_frequent_sources():
    db = SessionLocal()
    try:
        service = ExternalIngestionService(db)
        logger.info("Starting frequent sync (Todoist, GCal)...")
        service.sync_todoist()
        # Google handles GCal natively, here it would call GCal sync
        service.sync_google() 
    except Exception as e:
        logger.error(f"Sync error: {e}")
    finally:
        db.close()

def sync_moderate_sources():
    db = SessionLocal()
    try:
        service = ExternalIngestionService(db)
        logger.info("Starting moderate sync (Slack, Gmail, Jira)...")
        service.sync_slack()
        service.sync_jira()
        # Google function also includes Gmail right now. We could split them.
    except Exception as e:
        logger.error(f"Sync error: {e}")
    finally:
        db.close()

def sync_low_frequency_sources():
    db = SessionLocal()
    try:
        service = ExternalIngestionService(db)
        logger.info("Starting low-frequency sync (Notion)...")
        # Need vector store, omitted for simplicity in scheduler unless we instantiate it
        service.sync_notion(vector_store=None)
    except Exception as e:
        logger.error(f"Sync error: {e}")
    finally:
        db.close()


def start_scheduler():
    """Start background scheduler for task reminders"""
    scheduler = BackgroundScheduler()
    
    # Check every hour
    scheduler.add_job(
        check_task_reminders,
        'interval',
        hours=1,
        id='task_reminder_check'
    )
    
    # Sync frequent sources (e.g. 15 minutes)
    scheduler.add_job(
        sync_frequent_sources,
        'interval',
        minutes=15,
        id='sync_frequent_check'
    )
    
    # Sync moderate sources (e.g. 1 hour)
    scheduler.add_job(
        sync_moderate_sources,
        'interval',
        hours=1,
        id='sync_moderate_check'
    )
    
    # Sync low frequency sources (e.g. once a day)
    scheduler.add_job(
        sync_low_frequency_sources,
        'interval',
        hours=24,
        id='sync_low_freq_check'
    )
    
    scheduler.start()
    print("✓ Task reminder scheduler and API integrations started")
    
    return scheduler
