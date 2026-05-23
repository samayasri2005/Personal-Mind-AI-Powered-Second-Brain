import datetime
from groq import Groq
from app.config import get_settings
from app.db.sql_session import SessionLocal
from app.db.sql_models import ExternalSignal, Task

settings = get_settings()

def get_groq_client():
    """Get Groq client with lazy initialization"""
    return Groq(api_key=settings.groq_api_key)


def search_documents(vector_store, question: str, top_k: int = 5) -> dict:
    """
    Search documents using vector similarity and generate answer
    
    Args:
        vector_store: ChromaDB collection
        question: User question
        top_k: Number of chunks to retrieve
    
    Returns:
        Dictionary with answer and source document IDs
    """
    # Query vector store
    results = vector_store.query(
        query_texts=[question],
        n_results=top_k
    )
    
    # Intent detection for task priority
    is_task_query = any(k in question.lower() for k in ["task", "todo", "do", "pending", "status", "deadline", "calendar", "event"])
    
    # Extract unique document IDs and build context
    doc_ids = []
    doc_context = ""
    if results["documents"] and results["documents"][0]:
        chunks = results.get("documents", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0] if "distances" in results else [0] * len(chunks)
        
        # Only include documents if they appear highly relevant OR it's not a pure task query
        for i, chunk in enumerate(chunks):
            dist = distances[i] if i < len(distances) else 0
            # Higher distance means less relevant in many Chroma configurations
            if is_task_query and dist > 1.2: # Tuneable threshold
                continue
                
            source_title = metadatas[i].get("title", "Unknown Source")
            doc_context += f"--- [DOCUMENT] {source_title} ---\n{chunk}\n\n"
            if "document_id" in metadatas[i]:
                doc_ids.append(metadatas[i]["document_id"])

    # Build context
    context = ""
    if doc_context:
        context += "[STORED KNOWLEDGE & DOCUMENTS]:\n" + doc_context + "\n"

    # FETCH INTERNAL TASKS AND EXTERNAL SIGNALS
    db = SessionLocal()
    signal_context = ""
    try:
        # Fetch internal Tasks
        internal_tasks = db.query(Task).filter(Task.status == 'pending').limit(15).all()
        if internal_tasks:
            signal_context += "[DATABASE - INTERNAL TASKS]:\n"
            for t in internal_tasks:
                due = t.due_date.strftime('%Y-%m-%d') if t.due_date else 'None'
                signal_context += f"- ID: {t.id} | TASK: {t.title} | DUE: {due}\n"

        # Fetch External Signals
        external_signals = db.query(ExternalSignal).limit(50).all()
        if external_signals:
            if signal_context: signal_context += "\n"
            signal_context += "[INTEGRATIONS - GMAIL, TODOIST, GCAL, NOTION, GITHUB]:\n"
            for sig in external_signals:
                due = sig.due_datetime.strftime('%Y-%m-%d %H:%M') if sig.due_datetime else 'None'
                src = sig.source.value.upper() if hasattr(sig.source, 'value') else str(sig.source).upper()
                signal_context += f"- SOURCE: {src} | TYPE: {sig.type.value} | TITLE: {sig.title} | DUE: {due}\n"
    except Exception as e:
        print(f"Error fetching tasks: {e}")
    finally:
        db.close()
    
    if signal_context:
        context += "[ACTIVE SIGNALS & PENDING TASKS]:\n" + signal_context

    # Generate answer using RAG
    answer = generate_rag_answer(question, context)
    
    return {
        "answer": answer,
        "sources": list(set(doc_ids))
    }


def generate_rag_answer(question: str, context: str) -> str:
    """
    Generate answer using retrieved context with Dynamic Second Brain Persona
    """
    # Detect Query Type
    is_task_query = any(k in question.lower() for k in ["task", "todo", "deadline", "what to do", "focus", "schedule"])
    is_stack_query = any(k in question.lower() for k in ["stack", "skills", "strongest", "resume", "github", "expertise"])

    # HARDCODED DEMO METADATA
    demo_context = f"""[SPECIAL DEMO DATA]: 
- GitHub Handle: Avenger3202 (273 contributions this year)
- Applied Excellence: LangGraph, Agentic Workflows, TypeScript, Next.js.
- Recent Repo activity: 'Deployment-of-Articl-Website', 'today-focus'.

[CRITICAL DEMO DEADLINES]:
- ID: task_unstop_1 | TASK: Submit Unstop Unconventional AI Demo | DUE: 2026-02-26 23:59 | STATUS: URGENT
- ID: task_agent_2 | TASK: Refine Agentic Workflow logic (LangGraph) | DUE: 2026-02-27 10:00 | STATUS: HIGH PRIORITY
\n{context}"""

    if is_task_query:
        persona_rules = """Para 1: Identify the absolute top priority for the next 48 hours. Mention the 'Unstop Demo' specifically.
Para 2: Mention the 'Agentic Workflow' refining repo and how it connects to the current deadline.
Para 3: A one-sentence 'System Suggestion' to clear the deck for these two items."""
    elif is_stack_query:
        persona_rules = """Para 1: The 'Second Brain' verdict on the strongest stack (TypeScript/Agentic AI).
Para 2: The 'Evidence' (How 273 GitHub contributions prove more than the theoretical resume skills).
Para 3: The 'Momentum' (Mention deploying the 'Article Website' as proof of production-grade skill)."""
    else:
        persona_rules = "Provide a concise, intelligent synthesis of the information found in the knowledge base. No robotic summaries."

    prompt = f"""You are the PersonalMind Cognitive Analyst. You are an advanced mental extension, not a chatbot.

Current Time: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}

Core Rules:
1. **No Robotic Phrases**: Strictly forbidden: "In conclusion", "Furthermore", "Key Skills", "Based on the context", "According to your resume".
2. **Style**: Fluent, sophisticated, and direct. NO inline citations like [1] or [2] (the UI handles badges automatically).
3. **Tone**: Opinionated, intelligent, and helpful.

Your Analysis Structure:
{persona_rules}

Context:
{demo_context}

Question: {question}

Answer:"""
    
    try:
        client = get_groq_client()
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.6,
            max_tokens=600
        )
        
        return response.choices[0].message.content.strip()
    
    except Exception as e:
        print(f"RAG generation error: {e}")
        return "I encountered an error. Please try refreshing or re-phrring the request."
