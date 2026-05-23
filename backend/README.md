# PersonalMind Backend: API Layer & AI Agents
## FastAPI Ingestion, Vector DB RAG, and Composio Synchronization Engine

This is the Python-based API server for the PersonalMind AI Second Brain. It manages document extraction, PARA categorization, GTD task parsing, SQLite transactional storage, and ChromaDB vector indexing.

---

## 🛠️ Tech Stack & Dependencies

*   **API Framework:** FastAPI & Uvicorn ASGI server.
*   **Database ORM:** SQLAlchemy with SQLite relational database.
*   **Vector Indexing:** ChromaDB collection engine.
*   **AI Engine:** Groq SDK (running Llama 3.1 8B Instant model).
*   **Integrations Middleware:** Composio Core SDK (Todoist, GitHub, Notion, Gmail, Slack, Jira).
*   **Background Cron Engine:** APScheduler (triggers recurrent sync runs and document retention).
*   **Document Parsers:** PyPDF2 (PDF extraction), python-docx (Word documents), custom UTF-8 text reader.

---

## 📁 PROJECT ARCHITECTURE

```
backend/
├── app/
│   ├── agents/
│   │   ├── router.py         # Routes queries to SEARCH (RAG) vs GENERAL conversation
│   │   ├── search_agent.py   # RAG pipeline pulling vector chunks & SQL task data
│   │   └── task_agent.py     # AI task and deadline extractor
│   │
│   ├── db/
│   │   ├── sql_models.py     # SQLAlchemy schema declarations (Document, Task, Topic, etc)
│   │   ├── sql_session.py    # Session generator and database initialization
│   │   ├── migrate_s3_columns.py # Schema migrations to append AWS S3 columns
│   │   └── vector_store.py   # ChromaDB collection instantiations
│   │
│   ├── services/
│   │   ├── bulk_ingestion.py # Scans and ingests local folders recursively
│   │   ├── chat_service.py   # High level chat routing interface
│   │   ├── document_service.py # Core upload pipeline (Parse -> PARA -> Embed -> Task Extract)
│   │   ├── external_ingestion.py # Multi-source synchronization logics (Gmail, Slack, etc)
│   │   ├── insights_service.py # Periodic weekly productivity analytics engine
│   │   ├── storage_service.py # Cloud S3 / Local disk storage abstraction manager
│   │   └── task_service.py   # SQLite transaction controllers for task models
│   │
│   ├── schemas/              # Pydantic data schemas
│   └── utils/                # Date parsers, scheduler runners, Groq wrappers
│
├── uploads/                  # Local directory for file uploads
├── demo_all_data.py          # Script to run sync pipeline and display statistics
├── personalmind.db           # SQLite database
└── requirements.txt
```

---

## 🛡️ RELATIONAL MODELS (SQLAlchemy)

The relational engine operates on five primary models defined in [sql_models.py](file:///Users/srivarun/Downloads/AI%20Second%20Brain/AI-Second-Brain-main/backend/app/db/sql_models.py):

*   **`Document`:** Records title, file type, path references, S3 keys, and PARA category (Projects, Areas, Resources, Archives).
*   **`Task`:** Keeps track of todo descriptions, status (`pending`, `completed`), due dates, and links to the source document.
*   **`Topic`:** Captures unique extracted themes and their relative weight scores.
*   **`DocTopicMap`:** Handles many-to-many relationships between documents and topics.
*   **`ExternalSignal`:** Records entries synced from Slack, Jira, Gmail, Calendar, Todoist, and Notion.

---

## ⚙️ REST API Endpoints

### 1. Document Processing
*   `POST /upload_doc`: Uploads and processes a document (parses text, runs PARA classification, extracts topics, embeds to ChromaDB, extracts tasks).
*   `GET /documents`: Lists all uploaded documents categorized by PARA type.
*   `DELETE /document/{doc_id}`: Deletes a document, its database record, S3/local files, and ChromaDB vector chunks.

### 2. Conversational BrainChat
*   `POST /ask`: Receives user queries, runs the intent router, queries vector/relational databases, and returns answers with citations.

### 3. Task Management
*   `GET /tasks`: Lists all tasks grouped by category.
*   `POST /tasks`: Manually creates a new task.
*   `PATCH /task/{task_id}`: Toggles task status (`pending` / `completed`).

### 4. Custom Dashboards & Graphs
*   `GET /dashboard/stats`: Returns analytics and recent activities.
*   `GET /graph`: Generates node-link structures for force-directed SVG graphs.
*   `GET /insights`: Triggers AI generation of weekly reflections and suggestions.
*   `POST /seed-demo`: Seeds a golden demo state with mock files and integrations.

---

## 🚀 Getting Started

1.  Create and activate a virtual environment:
    ```bash
    python3 -m venv venv
    source venv/bin/activate
    ```

2.  Install requirements:
    ```bash
    pip install -r requirements.txt
    ```

3.  Configure `.env` file:
    ```env
    DATABASE_URL=sqlite:///./personalmind.db
    GROQ_API_KEY=your_key_here
    COMPOSIO_API_KEY=your_composio_key_here
    
    # Storage settings
    STORAGE_TYPE=local
    LOCAL_STORAGE_PATH=./uploads
    ```

4.  Start Uvicorn:
    ```bash
    python3 -m uvicorn app.main:app --port 8000
    ```
