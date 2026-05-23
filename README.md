# PersonalMind: AI-Powered Second Brain
## Full-Stack Knowledge Management & Cognitive Cockpit

PersonalMind is an active-intelligence personal knowledge management (PKM) system that replaces passive note-taking directories with a connected cognitive network. It automates context building by pulling data from multiple external sources (GitHub, Notion, Slack, Jira, Gmail, Calendar) via Composio, running autonomous PARA classification on documents (PDFs, Markdown, Word, Text), extracting active deadlines and GTD tasks, and displaying a force-directed SVG knowledge network.

---

## 🏗️ SYSTEM ARCHITECTURE LAYER

PersonalMind uses a decoupled, full-stack architecture. The backend is built with FastAPI (Python 3.12) to handle document parsing, SQLAlchemy transactions, and vector search, while the frontend is a React + Vite + TypeScript single-page application.

### 1. Global Systems Ingestion Flow

```
                                  +-----------------------+
                                  |   Uploaded Document   |
                                  +-----------+-----------+
                                              |
                                              v
+------------------+              +-----------+-----------+              +---------------------+
|   S3 Bucket      |<============ |    StorageService     | ============>|   Local uploads/    |
| (STORAGE_TYPE=s3)|              +-----------+-----------+              | (STORAGE_TYPE=local)|
+------------------+                          |                          +---------------------+
                                              v
                                  +-----------+-----------+
                                  |    Parser Service     |
                                  | (PyPDF2 / python-docx)|
                                  +-----------+-----------+
                                              |
                       +----------------------+----------------------+
                       |                      |                      |
                       v                      v                      v
            +----------+----------+ +---------+---------+ +----------+----------+
            |  PARA Classifier    | |  Topic Extractor    | |   Text Chunker      |
            |  (classify_para)    | |  (extract_topics)   | |   (chunk_text)      |
            +----------+----------+ +---------+---------+ +----------+----------+
                       |                      |                      |
                       v                      v                      v
            +----------+----------+ +---------+---------+ +----------+----------+
            |  Saves category     | |  Maps topics to SQL | |  Embeds chunks to   |
            |  to SQL: Documents  | |  doc_topic_map      | |  ChromaDB           |
            +---------------------+ +---------------------+ +----------+----------+
                                                                     |
                                                                     v
                                                          +----------+----------+
                                                          |  Task Extract Agent |
                                                          |  (extract_tasks)    |
                                                          +----------+----------+
                                                                     |
                                                                     v
                                                          +----------+----------+
                                                          |  Saves tasks and    |
                                                          |  due dates to SQL   |
                                                          +---------------------+
```

### 2. External Signal Sync (Composio Integration)
```
[APScheduler Cron Job]
          |
          v
[ExternalIngestionService.sync_all()]
          |
          +-------> sync_todoist() -------> REST GET /tasks  ---------> Upserts tasks into database
          |
          +-------> sync_slack()   -------> search.messages (Stars) ---------> Extract tasks from Slack message via LLM
          |
          +-------> sync_notion()  -------> search POST (Pages)    ---------> Saves titles & links as knowledge signals
          |
          +-------> sync_google()  -------> fetch Calendar/Gmail   ---------> Injects calendar events & email actions
          |
          +-------> sync_jira()    -------> JQL queries (Active)   ---------> Syncs open issues assigned to user
```

---

## 🛠️ TECH STACK

*   **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, shadcn/ui components (Radix primitives), Framer Motion. Uses a custom force-directed SVG simulation engine.
*   **Backend:** FastAPI (Python 3.12), SQLAlchemy ORM, Uvicorn ASGI.
*   **Vector DB:** ChromaDB (local embedded vector database).
*   **Relational DB:** SQLite (upgradeable to PostgreSQL).
*   **AI Provider:** Groq Llama 3.1 8B Instant LLM engine.
*   **Integrations:** Composio SDK (GitHub, Notion, Gmail, Slack, Jira, Google Calendar).
*   **File Storage:** StorageService supporting both local filesystem and AWS S3.

---

## 📋 RELATIONAL SCHEMA (SQLAlchemy ORM)

```
       +-------------------+
       |   external_signals|
       +-------------------+
       | id (PK)           |
       | source (Enum)     |
       | type (Enum)       |
       | title             |
       | description       |
       | due_datetime      |
       | source_metadata   |
       | confidence        |
       | created_at        |
       +-------------------+

       +-------------------+                 +-------------------+
       |   documents       |                 |   doc_topic_map   |
       +-------------------+                 +-------------------+
       | id (PK)           |<--------------->| doc_id (FK)       |
       | title             |                 | topic_id (FK)     |<---------+
       | type              |                 +-------------------+          |
       | path              |                                                |
       | s3_key            |                                                |
       | storage_type      |                                                |
       | created_at        |                                                |
       | tags (JSON)       |                                                |
       | para_type         |                                                |
       +-------------------+                                                |
         |                                                                  |
         | 1                                                                |
         |                                                                  |
         | 0..*                                                             |
       +-------------------+                                                |
       |   tasks           |                                                |
       +-------------------+                                                |
       | id (PK)           |                                                |
       | title             |                                                |
       | due_date          |                                                |
       | status            |                                                |
       | document_id (FK)  |                                                |
       +-------------------+                                                |
                                                                            |
                                                     +-------------------+  |
                                                     |   topics          |  |
                                                     +-------------------+  |
                                                     | id (PK)           |--+
                                                     | name (Unique)     |
                                                     | frequency_score   |
                                                     +-------------------+
```

---

## 🚀 QUICK START

### Prerequisites
*   Python 3.11+
*   Node.js 18+
*   Groq API Key ([Get one here](https://console.groq.com))
*   Composio API Key (Optional, [Get one here](https://composio.dev))

---

### 1. Backend Setup

1.  Navigate to the backend directory:
    ```bash
    cd backend
    ```

2.  Create and activate a virtual environment:
    ```bash
    python3 -m venv venv
    source venv/bin/activate  # On Windows: venv\Scripts\activate
    ```

3.  Install dependencies:
    ```bash
    pip install -r requirements.txt
    ```

4.  Configure environment variables:
    ```bash
    cp .env.example .env
    ```
    Edit `.env` and configure your API keys:
    ```env
    GROQ_API_KEY=your_groq_api_key
    COMPOSIO_API_KEY=your_composio_api_key_here
    
    # Optional - Switch STORAGE_TYPE to 's3' for AWS Cloud Storage
    STORAGE_TYPE=local
    LOCAL_STORAGE_PATH=./uploads
    ```

5.  Start the FastAPI server:
    ```bash
    python3 -m uvicorn app.main:app --port 8000
    ```

The API will be live at `http://localhost:8000` with interactive docs available at `http://localhost:8000/docs`.

---

### 2. Frontend Setup

1.  Navigate to the frontend directory:
    ```bash
    cd ../frontend
    ```

2.  Install dependencies:
    ```bash
    npm install
    ```

3.  Configure the local environment URL:
    ```bash
    cp .env.example .env
    ```
    Ensure `.env` matches your API URL:
    ```env
    VITE_API_URL=http://localhost:8000
    ```

4.  Start the development server:
    ```bash
    npm run dev
    ```

Open `http://localhost:5173` in your browser.

---

### 3. Seeding Demo Data (Optional)

To quickly view the dashboard and graph capabilities without uploading documents:
1.  Run the sync pipeline from the backend directory:
    ```bash
    python3 demo_all_data.py
    ```
2.  Alternatively, hit the seed endpoint directly from the frontend dashboard or using curl:
    ```bash
    curl -X POST http://localhost:8000/seed-demo
    ```

This will populate local documents, topics, tasks, and mock integrations to demonstrate the Knowledge Graph and dashboard analytics.

---

## ⚡ ENGINEERING DECISIONS & TRADEOFFS

*   **SQLite for Relational Storage:** Selected SQLite as the relational storage engine for local setups. Since PersonalMind is designed as a single-user system, selecting SQLite eliminates the need to run separate database servers. The database configuration is managed using SQLAlchemy, making it easy to migrate to PostgreSQL if needed.
*   **ChromaDB Embedded Deployment:** Used ChromaDB's embedded database configuration. This keeps all components local, simplifying deployment. S3 synchronization backup (`storage_service.py`) acts as the persistence database layer by storing source documents in S3, preventing context loss on ephemeral container host resets.
*   **Groq Llama 3.1 8B Instant LLM Engine:** Routed inference to Groq’s Llama 3.1 8B. Groq's high throughput (over 250 tokens per second) makes features like chat and real-time document analysis feel responsive. To mitigate parsing errors, system prompts are optimized to return raw JSON arrays, and we added backend cleanup scripts to strip markdown wrappers.

---

## 💡 AI WORKFLOW LAYER

### 1. PARA Classification Prompt
Used to organize documents into PARA categories:
```
Classify this document into ONE of these PARA categories:
- Projects: Active assignments, personal projects, things with deadlines
- Areas: Ongoing responsibilities (academics, career, health, finance)
- Resources: Learning materials, references, guides, documentation
- Archives: Completed or old documents

Title: {title}
Text: {text[:1500]}

Return ONLY the category name (Projects, Areas, Resources, or Archives), nothing else.
```

### 2. Task Extraction Prompt
Parses action items from text:
```
Extract all tasks, action items, TODOs, and assignments from this text.
For each task, identify:
1. Task title/description
2. Due date (if mentioned)

Return a JSON array of tasks. If no tasks found, return empty array [].

Text: {text[:3000]}

Example output:
[
  {"title": "Complete assignment", "due_date_text": "December 10"},
  {"title": "Review chapter 5", "due_date_text": null}
]

Return ONLY the JSON array, nothing else.
```

### 3. RAG Retrieval & Context Building
When a user asks a question, the system runs the following RAG query pipeline:
1.  **Vector Search:** ChromaDB queries the collection, returning the top 5 relevant document chunks.
2.  **SQL Query:** The system pulls recent pending tasks and external signals (emails, commits, Slack messages).
3.  **Prompt Assembly:** Combines the vector chunks and SQL database data into a unified prompt context.

---

## 🎨 FRONTEND & WEB ENGINEERING LAYER

### 1. SVG Force-Directed Simulation Engine
The `KnowledgeGraph.tsx` page uses a custom force simulation running on React state. A periodic function (`setInterval` running every 100ms) updates node velocities and positions based on simple physics models:
*   *Repulsion Force:* Node-to-node distance is evaluated. Overlapping nodes push away using a simple formula:
  $$\text{Force} = \frac{\text{Repulsion Coefficient}}{\text{Distance}^2 + 1}$$
*   *Attraction Force:* Linked nodes pull closer together using an attraction multiplier.
*   *Dampening:* Node velocities are multiplied by a friction coefficient (0.9) to prevent excessive movement.

### 2. Navigation & Shortcuts
*   `Ctrl + F`: Toggle Focus Mode Pomodoro overlay.
*   `Ctrl + K`: Open PARA Knowledge Base page.
*   `Ctrl + T`: Open Focus Center (Task Manager & AI Insights).
*   `Ctrl + Shift + C`: Start BrainChat.
*   `Shift + ?`: Show help shortcut dialog.
