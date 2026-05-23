from sqlalchemy.orm import Session
from datetime import datetime
from app.db.sql_models import Task
from app.agents.task_agent import extract_tasks


def create_tasks_from_document(db: Session, text: str, document_id: int) -> list[Task]:
    """
    Extract and create tasks from document text
    """
    tasks_data = extract_tasks(text, document_id)
    
    tasks = []
    for task_data in tasks_data:
        task = Task(**task_data)
        db.add(task)
        tasks.append(task)
    
    db.commit()
    return tasks


def create_task(db: Session, title: str, due_date: datetime | None = None) -> dict:
    """Manually create a task"""
    task = Task(title=title, due_date=due_date, status="pending")
    db.add(task)
    db.commit()
    db.refresh(task)
    return {
        "id": str(task.id),
        "title": task.title,
        "due_date": task.due_date,
        "status": task.status,
        "document_id": None,
        "source": "internal"
    }


def get_all_tasks(db: Session) -> list[dict]:
    """Get all tasks including internal tasks and external signals"""
    from app.db.sql_models import ExternalSignal, SignalType
    
    internal_tasks = db.query(Task).all()
    tasks_list = []
    
    for t in internal_tasks:
        tasks_list.append({
            "id": str(t.id),
            "title": t.title,
            "due_date": t.due_date,
            "status": t.status,
            "document_id": t.document_id,
            "source": "internal"
        })
        
    external_tasks = db.query(ExternalSignal).filter(
        ExternalSignal.type.in_([SignalType.task, SignalType.event, SignalType.commitment])
    ).all()
    
    for ext in external_tasks:
        # Parse status from metadata if exists, else pending. 
        # (Assuming for a single demo flow we can leave it pending)
        status = ext.source_metadata.get("status", "pending") if ext.source_metadata else "pending"
        
        tasks_list.append({
            "id": f"ext_{ext.id}",
            "title": ext.title,
            "due_date": ext.due_datetime,
            "status": status,
            "document_id": None,
            "source": ext.source.value
        })
        
    return tasks_list


def update_task_status(db: Session, task_id: str, status: str) -> dict:
    """Update task status"""
    from app.db.sql_models import ExternalSignal
    
    if str(task_id).startswith("ext_"):
        real_id = int(str(task_id).replace("ext_", ""))
        ext = db.query(ExternalSignal).filter(ExternalSignal.id == real_id).first()
        if ext:
            if not ext.source_metadata:
                ext.source_metadata = {}
            # Update the metadata status instead, as we don't have a status column for ExternalSignals
            meta = dict(ext.source_metadata)
            meta["status"] = status
            ext.source_metadata = meta
            db.commit()
            return {
                "id": task_id,
                "title": ext.title,
                "due_date": ext.due_datetime,
                "status": status,
                "document_id": None,
                "source": ext.source.value
            }
        return None
    else:
        task = db.query(Task).filter(Task.id == int(task_id)).first()
        if task:
            task.status = status
            db.commit()
            db.refresh(task)
            return {
                "id": str(task.id),
                "title": task.title,
                "due_date": task.due_date,
                "status": task.status,
                "document_id": task.document_id,
                "source": "internal"
            }
        return None


def get_upcoming_tasks(db: Session, hours: int = 24) -> list[Task]:
    """Get tasks due within specified hours"""
    from datetime import datetime, timedelta
    
    cutoff = datetime.now() + timedelta(hours=hours)
    
    return db.query(Task).filter(
        Task.due_date.isnot(None),
        Task.due_date <= cutoff,
        Task.due_date >= datetime.now(),
        Task.status == "pending"
    ).all()
