from fastapi import FastAPI, UploadFile, File, Form, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from app.db.sql_session import init_db, get_db
from app.db.vector_store import get_or_create_collection, get_vector_store
from app.schemas.document import DocumentUploadResponse
from app.schemas.chat import ChatRequest, ChatResponse
from app.schemas.task import TaskResponse, TaskUpdate, TaskCreate
from app.services.document_service import process_document
from app.services.chat_service import process_chat
from app.services.task_service import get_all_tasks, update_task_status, create_task
from app.services.bulk_ingestion import ingest_folder, scan_folder_preview
from app.services.storage_service import storage_service
from app.utils.scheduler import start_scheduler
from app.db.sql_models import Document, Topic
from fastapi.staticfiles import StaticFiles
from app.config import get_settings
import os
import shutil
import tempfile
from pathlib import Path
from datetime import datetime
import uuid

settings = get_settings()

app = FastAPI(
    title="PersonalMind API",
    description="AI-powered Second Brain backend",
    version="0.1.0"
)

# CORS middleware for frontend integration
# Note: wildcard subdomains (*.vercel.app) are NOT compatible with allow_credentials=True
# Using allow_origins=["*"] with allow_credentials=False for local dev compatibility
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Ensure local storage path exists
UPLOAD_DIR = Path(settings.local_storage_path)
UPLOAD_DIR.mkdir(exist_ok=True, parents=True)

# Mount static files to serve uploaded documents locally
app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")

# Global scheduler reference
scheduler = None


@app.on_event("startup")
def startup_event():
    """Initialize databases and scheduler on startup"""
    global scheduler
    
    # Initialize SQL database
    init_db()
    # Initialize ChromaDB collection
    get_or_create_collection()
    # Start task reminder scheduler
    scheduler = start_scheduler()
    
    print("✓ Databases initialized")


@app.on_event("shutdown")
def shutdown_event():
    """Cleanup on shutdown"""
    global scheduler
    if scheduler:
        scheduler.shutdown()
        print("✓ Scheduler stopped")


@app.get("/health")
def health_check():
    """Health check endpoint"""
    return {"status": "ok"}


@app.get("/")
def root():
    """Root endpoint"""
    return {
        "message": "Welcome to PersonalMind API",
        "docs": "/docs",
        "health": "/health"
    }


@app.post("/upload_doc", response_model=DocumentUploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    title: str = Form(None),
    db: Session = Depends(get_db),
    vector_store = Depends(get_vector_store)
):
    """
    Upload and process a document
    
    - Uploads file to Storage (Local by default)
    - Extracts text from PDF or text files
    - Classifies into PARA category
    - Extracts top 3 topics
    - Chunks and embeds into ChromaDB
    - Saves metadata to SQL
    
    Returns document ID, title, PARA type, and topics
    """
    # Determine file type
    file_extension = file.filename.split(".")[-1].lower()
    
    if file_extension not in ["pdf", "txt", "md", "text", "docx", "doc"]:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {file_extension}. Supported: pdf, txt, md, docx"
        )
    
    # Use filename as title if not provided
    if not title:
        title = file.filename.rsplit(".", 1)[0]
    
    # Generate unique filename to avoid conflicts
    unique_filename = f"{uuid.uuid4()}_{file.filename}"
    storage_key = f"documents/{unique_filename}"
    
    temp_file_path = None
    
    try:
        # Create temporary file for processing
        with tempfile.NamedTemporaryFile(delete=False, suffix=f".{file_extension}") as temp_file:
            temp_file_path = temp_file.name
            shutil.copyfileobj(file.file, temp_file)
        
        # Upload to Storage
        with open(temp_file_path, "rb") as f:
            if not storage_service.upload_file(f, storage_key, file.content_type):
                raise Exception("Failed to upload to storage")
        
        # Determine the accessible path/URL
        if settings.storage_type == "s3":
            file_path = storage_key
        else:
            file_path = str(UPLOAD_DIR / storage_key)
        
        # Process document
        result = process_document(
            db=db,
            vector_store=vector_store,
            file_path=file_path,
            title=title,
            doc_type=file_extension,
            storage_key=storage_key
        )
        
        return DocumentUploadResponse(**result)
    
    except Exception as e:
        # Clean up on error
        if temp_file_path and os.path.exists(temp_file_path):
            os.remove(temp_file_path)
        
        storage_service.delete_file(storage_key)
        
        raise HTTPException(status_code=500, detail=f"Error processing document: {str(e)}")
    
    finally:
        # Clean up temp file if it still exists
        if temp_file_path and os.path.exists(temp_file_path):
            os.remove(temp_file_path)


@app.post("/ask", response_model=ChatResponse)
async def ask_question(
    request: ChatRequest,
    vector_store = Depends(get_vector_store)
):
    """
    Ask a question - uses RAG for search queries or general conversation
    
    - Routes intent (search vs general)
    - For search: retrieves relevant chunks and generates answer
    - Returns answer with source document IDs
    """
    try:
        result = process_chat(request.question, vector_store)
        return ChatResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing question: {str(e)}")


@app.get("/tasks", response_model=list[TaskResponse])
async def list_tasks(db: Session = Depends(get_db)):
    """Get all tasks"""
    tasks = get_all_tasks(db)
    return tasks


@app.post("/tasks", response_model=TaskResponse)
async def add_task(task: TaskCreate, db: Session = Depends(get_db)):
    """Add a new task manually"""
    return create_task(db, task.title, task.due_date)


@app.get("/external-sources")
async def get_external_sources(db: Session = Depends(get_db)):
    """
    Get all external signals grouped by source.
    Returns dict of source -> list of signals.
    """
    from app.db.sql_models import ExternalSignal
    signals = db.query(ExternalSignal).order_by(ExternalSignal.created_at.desc()).all()
    
    grouped: dict = {}
    for sig in signals:
        source = sig.source.value if hasattr(sig.source, 'value') else str(sig.source)
        if source not in grouped:
            grouped[source] = []
        grouped[source].append({
            "id": sig.id,
            "title": sig.title,
            "type": sig.type.value if hasattr(sig.type, 'value') else str(sig.type),
            "due_datetime": sig.due_datetime.isoformat() if sig.due_datetime else None,
            "created_at": sig.created_at.isoformat() if sig.created_at else None,
            "source_metadata": sig.source_metadata or {}
        })
    
    # Return list of sources with their items for easier consumption
    return [
        {"source": source, "count": len(items), "items": items}
        for source, items in grouped.items()
    ]


@app.patch("/task/{task_id}", response_model=TaskResponse)
async def update_task(
    task_id: str,
    update: TaskUpdate,
    db: Session = Depends(get_db)
):
    """
    Update task status
    
    Toggle between 'pending' and 'completed'
    """
    task = update_task_status(db, task_id, update.status)
    
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    return task


@app.get("/documents")
async def list_documents(db: Session = Depends(get_db)):
    """
    Get all documents with their metadata
    
    Returns list of documents organized by PARA category
    """
    docs = db.query(Document).all()
    
    return [{
        "id": doc.id,
        "name": doc.title,
        "type": doc.type,
        "category": doc.para_type.lower() if doc.para_type else "resources",
        "uploadedAt": doc.created_at.strftime("%Y-%m-%d") if doc.created_at else "",
        "path": doc.path,
        "url": storage_service.get_file_url(doc.s3_key) if doc.s3_key else None,
        "tags": doc.tags or []
    } for doc in docs]


@app.get("/dashboard/stats")
async def get_dashboard_stats(db: Session = Depends(get_db)):
    """
    Get dashboard statistics
    
    Returns counts and recent activity
    """
    from app.db.sql_models import Task, DocTopicMap
    
    total_docs = db.query(Document).count()
    total_tasks = db.query(Task).count()
    
    # Upcoming deadlines (next 7 days)
    from datetime import timedelta
    upcoming_cutoff = datetime.now() + timedelta(days=7)
    upcoming_deadlines = db.query(Task).filter(
        Task.due_date.isnot(None),
        Task.due_date <= upcoming_cutoff,
        Task.due_date >= datetime.now(),
        Task.status == "pending"
    ).count()
    
    # Recent topics
    recent_topics = db.query(Topic).order_by(Topic.frequency_score.desc()).limit(4).all()
    
    from app.db.sql_models import ExternalSignal
    
    # Recent activities
    recent_docs = db.query(Document).order_by(Document.created_at.desc()).limit(5).all()
    recent_signals = db.query(ExternalSignal).order_by(ExternalSignal.created_at.desc()).limit(5).all()
    
    activities = []
    for doc in recent_docs:
        activities.append({
            "id": f"doc_{doc.id}",
            "type": "upload",
            "title": doc.title,
            "timestamp": doc.created_at.strftime("%Y-%m-%d %H:%M") if doc.created_at else "",
            "description": f"Added to {doc.para_type or 'Resources'}",
            "sort_time": doc.created_at
        })
        
    for sig in recent_signals:
        activities.append({
            "id": f"ext_{sig.id}",
            "type": "task",
            "title": sig.title[:50] + "..." if len(sig.title) > 50 else sig.title,
            "timestamp": sig.created_at.strftime("%Y-%m-%d %H:%M") if sig.created_at else "",
            "description": f"Synced from {sig.source.value.capitalize()}",
            "sort_time": sig.created_at
        })
        
    activities.sort(key=lambda x: x["sort_time"] or datetime.min, reverse=True)
    activities = activities[:5]
    for act in activities:
        del act["sort_time"]
    
    # Calculate real connections
    total_connections = db.query(DocTopicMap).count() + db.query(Task).filter(Task.document_id.isnot(None)).count()

    return {
        "stats": {
            "totalDocs": total_docs,
            "totalTasks": total_tasks,
            "upcomingDeadlines": upcoming_deadlines,
            "recentTopics": [t.name for t in recent_topics],
            "totalConnections": total_connections
        },
        "activities": activities
    }


@app.get("/graph")
async def get_graph(db: Session = Depends(get_db)):
    """Get full knowledge graph data with metadata for interactivity"""
    from app.db.sql_models import Document, Topic, Task, ExternalSignal, DocTopicMap
    nodes = []
    links = []

    topics = db.query(Topic).all()
    for t in topics:
        nodes.append({"id": f"topic_{t.id}", "label": t.name, "type": "topic", "metadata": {}})
        for doc in t.documents:
            links.append({"source": f"topic_{t.id}", "target": f"doc_{doc.id}"})

    docs = db.query(Document).all()
    for d in docs:
        nodes.append({
            "id": f"doc_{d.id}", 
            "label": d.title, 
            "type": "document", 
            "metadata": {"url": storage_service.get_file_url(d.s3_key) if d.s3_key else None}
        })
        for task in d.tasks:
            links.append({"source": f"doc_{d.id}", "target": f"task_{task.id}"})

    tasks = db.query(Task).all()
    for t in tasks:
        node_id = f"task_{t.id}"
        if not any(n["id"] == node_id for n in nodes):
            nodes.append({"id": node_id, "label": t.title, "type": "task", "metadata": {}})

    signals = db.query(ExternalSignal).all()
    for s in signals:
        nodes.append({
            "id": f"signal_{s.id}", 
            "label": s.title, 
            "type": "task", 
            "source": s.source.value if hasattr(s.source, 'value') else str(s.source),
            "metadata": {"url": s.source_metadata.get("url") if s.source_metadata else None}
        })
        # If signal is linked to a doc in metadata, connect them
        doc_id = s.source_metadata.get("document_id") if s.source_metadata else None
        if doc_id:
            links.append({"source": f"signal_{s.id}", "target": f"doc_{doc_id}"})
        
    return {"nodes": nodes, "links": links}


@app.post("/connect/{source}")
async def connect_source(source: str, db: Session = Depends(get_db)):
    """Simulate connecting a new integration"""
    from app.db.sql_models import ExternalSignal, SignalSource, SignalType
    
    try:
        source_enum = SignalSource[source]
    except KeyError:
        raise HTTPException(status_code=400, detail=f"Invalid source: {source}")
    
    # Seed some mock data
    if source == "notion":
        db.add(ExternalSignal(source=source_enum, type=SignalType.task, title="Review Q1 Roadmap", description="In Notion Knowledge Base"))
        db.add(ExternalSignal(source=source_enum, type=SignalType.knowledge, title="Product Spec: AI Chat", description="Detailed design doc"))
    elif source == "github":
        db.add(ExternalSignal(source=source_enum, type=SignalType.commitment, title="Fix bug in auth-module", description="Pull Request #42"))
        db.add(ExternalSignal(source=source_enum, type=SignalType.task, title="Review PR: Sidebar Refactor", description="Github repo personal-brain"))
    
    db.commit()
    return {"status": "success", "message": f"Connected to {source}"}


@app.post("/seed-demo")
async def seed_demo(db: Session = Depends(get_db)):
    """Seed the database with a Golden Demo state"""
    from app.db.sql_models import Document, Topic, Task, ExternalSignal, SignalSource, SignalType, DocTopicMap
    from datetime import datetime, timedelta
    
    # 2. Create Topics
    topic_names = ["Artificial Intelligence", "Knowledge Management", "Productivity Systems", "Deep Learning"]
    topics = []
    for name in topic_names:
        existing = db.query(Topic).filter(Topic.name == name).first()
        if not existing:
            t = Topic(name=name, frequency_score=0.9)
            db.add(t)
            topics.append(t)
        else:
            topics.append(existing)
    db.commit()
    
    # 3. Create Documents
    doc_titles = [("AI Research Paper 2025", "pdf"), ("Neural Network Architecture", "docx"), ("Second Brain Implementation", "md")]
    docs = []
    for title, extension in doc_titles:
        existing = db.query(Document).filter(Document.title == title).first()
        if not existing:
            d = Document(title=title, type=extension, path=f"uploads/demo_{title}.{extension}", para_type="Resources")
            db.add(d)
            docs.append(d)
        else:
            docs.append(existing)
    db.commit()
    
    # Map docs to topics if not mapped
    for d in docs:
        for t in topics[:2]:
            existing_map = db.query(DocTopicMap).filter(DocTopicMap.doc_id == d.id, DocTopicMap.topic_id == t.id).first()
            if not existing_map:
                db.execute(DocTopicMap.__table__.insert().values(doc_id=d.id, topic_id=t.id))
    
    # 4. Create Internal Tasks
    task_titles = [
        ("Finish Reading AI paper", datetime.now() + timedelta(days=1), docs[0].id),
        ("Refactor Sidebar Component", datetime.now() - timedelta(days=1), docs[1].id),
        ("Plan Knowledge Graph layout", datetime.now() + timedelta(hours=5), docs[2].id)
    ]
    for title, due, doc_id in task_titles:
        existing = db.query(Task).filter(Task.title == title).first()
        if not existing:
            db.add(Task(title=title, status="pending", due_date=due, document_id=doc_id))
    
    # 5. Create External Signals
    signals = [
        (SignalSource.gmail, SignalType.commitment, "Meeting Notes: Integration Strategy", "Notes from this morning regarding Gmail and Slack sync."),
        (SignalSource.todoist, SignalType.task, "Prepare Q1 Slide Deck", "High priority task from Todoist"),
        (SignalSource.gcal, SignalType.event, "Brainstorming: Knowledge Graph", "Calendar invitation"),
        (SignalSource.notion, SignalType.knowledge, "PersonalMind Project Spec", "Comprehensive guide in Notion"),
        (SignalSource.github, SignalType.commitment, "Update chat-service.py", "Committed 2 hours ago - Refined system prompt")
    ]
    for source, stype, title, desc in signals:
        existing = db.query(ExternalSignal).filter(ExternalSignal.title == title).first()
        if not existing:
            db.add(ExternalSignal(source=source, type=stype, title=title, description=desc, created_at=datetime.now()))
            
    db.commit()
    return {"status": "success", "message": "Golden Demo state seeded! Check your dashboard and graph."}


@app.post("/ingest/folder")
async def ingest_knowledge_folder(
    folder_path: str = Form(None),
    db: Session = Depends(get_db),
    vector_store = Depends(get_vector_store)
):
    """
    Ingest all documents from a local folder
    
    Processes PDF, TXT, MD, DOC, DOCX files recursively
    """
    try:
        results = ingest_folder(db, vector_store, folder_path)
        return results
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/ingest/preview")
async def preview_folder_ingestion(folder_path: str = None):
    """
    Preview what files would be ingested from folder
    
    Returns file counts without processing
    """
    try:
        preview = scan_folder_preview(folder_path)
        return preview
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/insights")
async def get_insights(db: Session = Depends(get_db)):
    """
    Get AI-generated insights based on user activity
    
    Returns personalized reflections, suggestions, patterns, and achievements
    """
    try:
        from app.services.insights_service import generate_insights
        insights = generate_insights(db)
        return insights
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating insights: {str(e)}")
