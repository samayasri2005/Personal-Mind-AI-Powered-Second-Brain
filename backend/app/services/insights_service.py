from sqlalchemy.orm import Session
from app.db.sql_models import Document, Task, Topic
from datetime import datetime, timedelta
from groq import Groq
from app.config import get_settings

settings = get_settings()


def get_groq_client():
    """Get Groq client with lazy initialization"""
    return Groq(api_key=settings.groq_api_key)


def generate_insights(db: Session) -> list[dict]:
    """
    Generate AI-powered insights based on user's documents, tasks, and activity
    
    Returns:
        List of insight dictionaries
    """
    insights = []
    
    # Get statistics
    total_docs = db.query(Document).count()
    total_tasks = db.query(Task).count()
    completed_tasks = db.query(Task).filter(Task.status == "completed").count()
    pending_tasks = db.query(Task).filter(Task.status == "pending").count()
    
    # Get top topics
    top_topics = db.query(Topic).order_by(Topic.frequency_score.desc()).limit(10).all()
    
    # 1. Conceptual Synthesis (Instead of Weekly Reflection)
    if top_topics:
        synthesis = generate_knowledge_synthesis(top_topics)
        if synthesis:
            insights.append({
                "id": "synthesis_1",
                "type": "reflection",
                "title": "Conceptual Synthesis",
                "content": synthesis,
                "date": datetime.now().strftime("%Y-%m-%d")
            })
    
    # 2. Intelligent Next Step (Instead of Suggested Action)
    if top_topics or pending_tasks > 0:
        suggestion = generate_intelligent_suggestion(top_topics, pending_tasks)
        if suggestion:
            insights.append({
                "id": "suggestion_1",
                "type": "suggestion",
                "title": "Intelligent Next Step",
                "content": suggestion,
                "date": datetime.now().strftime("%Y-%m-%d")
            })
    
    # 3. Knowledge Architecture Analysis (Instead of Pattern Detected)
    if len(top_topics) >= 3:
        pattern = analyze_knowledge_architecture(top_topics)
        if pattern:
            insights.append({
                "id": "pattern_1",
                "type": "pattern",
                "title": "Knowledge Architecture Analysis",
                "content": pattern,
                "date": datetime.now().strftime("%Y-%m-%d")
            })
    
    # Achievement milestone
    if completed_tasks > 0:
        achievement = generate_achievement(completed_tasks, total_tasks)
        if achievement:
            insights.append({
                "id": "achievement_1",
                "type": "achievement",
                "title": "Milestone Reached",
                "content": achievement,
                "date": datetime.now().strftime("%Y-%m-%d")
            })
    
    return insights


def generate_knowledge_synthesis(top_topics) -> str:
    """Synthesize what the AI 'understood' from the knowledge base"""
    try:
        client = get_groq_client()
        topics_str = ", ".join([t.name for t in top_topics[:5]])
        
        prompt = f"""You are an advanced 'Second Brain' AI. 
The following core concepts have been extracted from the user's private knowledge base: {topics_str}

Based ONLY on these concepts, write a 2-3 sentence synthesis of what you have 'understood' about the user's current research focus or intellectual pursuit. 

Rules:
1. Do NOT mention 'uploading documents' or 'number of files'.
2. Speak as if you have deep cognitive understanding of how these fields intersect.
3. Be professional, insightful, and concise."""
        
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.6,
            max_tokens=200
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        print(f"Error: {e}")
        return f"Based on your focus on {topics_str}, I see a maturing expertise at the intersection of these advanced technical domains."


def generate_intelligent_suggestion(top_topics, pending_tasks) -> str:
    """Generate intelligent next step based on understanding"""
    try:
        client = get_groq_client()
        topics_str = ", ".join([t.name for t in top_topics[:5]])
        
        prompt = f"""Based on the user's focus on {topics_str}, 
suggest a high-level intellectual 'next step' or a practical bridge they should build to apply this knowledge.

Rules:
1. Be specific to the domain.
2. Focus on conceptual 'cross-pollination'.
3. Don't be generic."""
        
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=150
        )
        return response.choices[0].message.content.strip()
    except Exception:
        return "Consider documenting the cross-functional patterns between your primary research areas."


def analyze_knowledge_architecture(top_topics) -> str:
    """Detect deep conceptual connections"""
    try:
        client = get_groq_client()
        topics_str = ", ".join([t.name for t in top_topics[:5]])
        
        prompt = f"""Analyze the knowledge architecture represented by these core concepts: {topics_str}

Identify a single deep conceptual connection or a potential 'blind spot' in this knowledge structure.
Keep it to 2 insightful sentences."""
        
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.6,
            max_tokens=150
        )
        return response.choices[0].message.content.strip()
    except Exception:
        return f"The architecture of your focus in {topics_str} suggests a maturing expertise in specialized technical domains."


def generate_achievement(completed_tasks, total_tasks) -> str:
    """Generate achievement message"""
    if completed_tasks == 0:
        return None
    
    completion_rate = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0
    
    if completed_tasks >= 10:
        return f"Congratulations! You've completed {completed_tasks} tasks with a {completion_rate:.0f}% completion rate. Your consistency is impressive!"
    elif completed_tasks >= 5:
        return f"Great progress! You've completed {completed_tasks} tasks. Keep building this momentum!"
    else:
        return f"You've completed {completed_tasks} tasks. Every step forward counts!"
