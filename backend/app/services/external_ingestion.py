import logging
import json
from datetime import datetime
from sqlalchemy.orm import Session
from app.db.sql_models import ExternalSignal, SignalSource, SignalType
from app.config import get_settings
from app.utils.groq_client import query_groq

try:
    from composio import ComposioToolSet, Action, App
except ImportError:
    ComposioToolSet = None

logger = logging.getLogger(__name__)
settings = get_settings()

class ExternalIngestionService:
    def __init__(self, db: Session):
        self.db = db
        self.toolset = None
        if settings.composio_api_key and ComposioToolSet:
            self.toolset = ComposioToolSet(api_key=settings.composio_api_key)

    def _execute_composio_action(self, action, params=None):
        if not self.toolset:
            logger.warning("Composio ToolSet not initialized. Check your COMPOSIO_API_KEY.")
            return None
        try:
            return self.toolset.execute_action(action=action, params=params or {})
        except Exception as e:
            logger.error(f"Failed to execute Composio action {action}: {e}")
            return None

    def sync_todoist(self):
        """Fetch tasks from Todoist using Composio."""
        response = self._execute_composio_action("TODOIST_GET_ALL_TASKS")
        
        tasks = []
        if isinstance(response, dict) and "data" in response and "tasks" in response["data"]:
            tasks = response["data"]["tasks"]
        elif isinstance(response, list):
            tasks = response

        if not tasks:
            return
            
        for task in tasks:
            self._upsert_signal(
                source=SignalSource.todoist,
                type=SignalType.task,
                title=task.get("content", "Untitled Task"),
                description=task.get("description", ""),
                due_datetime=task.get("due", {}).get("datetime") or task.get("due", {}).get("date") if task.get("due") else None,
                source_metadata={"id": str(task.get("id")), "url": task.get("url", "")},
                confidence=1.0
            )
        self.db.commit()
        logger.info(f"Synced tasks from Todoist via Composio.")

    def sync_slack(self):
        """Fetch Slack messages using Composio."""
        response = self._execute_composio_action("SLACK_SEARCH_MESSAGES", {"query": "is:unread OR has:star"})
        
        matches = []
        if isinstance(response, dict):
            if "data" in response and isinstance(response["data"], dict) and "messages" in response["data"]:
                matches = response["data"]["messages"].get("matches", [])
            elif "messages" in response:
                matches = response["messages"].get("matches", [])
        elif isinstance(response, list):
            matches = response

        if not matches:
            return
            
        for msg in matches:
            text = msg.get("text", "")
            if len(text) < 10:
                continue
                
            prompt = f"Extract any commitment, task or deadline from the following slack message. If none, reply 'NONE'. Message: {text}"
            extraction = query_groq([{"role": "user", "content": prompt}])
            
            if "NONE" not in extraction.upper():
                self._upsert_signal(
                    source=SignalSource.slack,
                    type=SignalType.commitment,
                    title=extraction[:100],
                    description=text,
                    due_datetime=None,
                    source_metadata={"ts": msg.get("ts"), "channel": msg.get("channel", {}).get("id", "")},
                    confidence=0.8
                )
        self.db.commit()
        logger.info("Synced Slack messages via Composio.")

    def sync_google(self):
        """Fetch Google Calendar & Gmail using Composio."""
        # Calendar - try to find events
        cal_resp = self._execute_composio_action("GOOGLECALENDAR_FIND_EVENT", {"query": ""})
        
        cal_items = []
        if isinstance(cal_resp, dict):
            if "data" in cal_resp and isinstance(cal_resp["data"], dict) and "items" in cal_resp["data"]:
                cal_items = cal_resp["data"]["items"]
            elif "items" in cal_resp:
                cal_items = cal_resp["items"]
        elif isinstance(cal_resp, list):
            cal_items = cal_resp
            
        for event in cal_items:
            start_info = event.get("start", {})
            start_time = start_info.get("dateTime") or start_info.get("date")
            self._upsert_signal(
                source=SignalSource.gcal,
                type=SignalType.event,
                title=event.get("summary", "Calendar Event"),
                description=event.get("description", ""),
                due_datetime=start_time,
                source_metadata={"id": event.get("id"), "htmlLink": event.get("htmlLink")},
                confidence=1.0
            )
        
        # Gmail - Fetch unread primary emails
        gmail_resp = self._execute_composio_action("GMAIL_FETCH_EMAILS", {"query": "is:unread category:primary"})
        
        emails = []
        if isinstance(gmail_resp, dict):
            if "data" in gmail_resp and isinstance(gmail_resp["data"], dict) and "messages" in gmail_resp["data"]:
                emails = gmail_resp["data"]["messages"]
            elif "messages" in gmail_resp:
                emails = gmail_resp["messages"]
        elif isinstance(gmail_resp, list):
            emails = gmail_resp

        for email in emails:
            # Gmail response usually contains snippets and headers
            snippet = email.get("snippet", "")
            headers = email.get("payload", {}).get("headers", [])
            subject = "No Subject"
            for h in headers:
                if h.get("name") == "Subject":
                    subject = h.get("value")
                    break
            
            msg_id = email.get("messageId") or email.get("id")
            self._upsert_signal(
                source=SignalSource.gmail,
                type=SignalType.knowledge,
                title=f"Email: {subject}",
                description=snippet,
                due_datetime=None,
                source_metadata={"id": msg_id, "threadId": email.get("threadId")},
                confidence=0.9
            )
            
        self.db.commit()
        logger.info("Synced Google services (Calendar & Gmail) via Composio.")
            
    def sync_github(self):
        """Fetch repositories and issues from GitHub using Composio."""
        response = self._execute_composio_action("GITHUB_LIST_REPOSITORIES_FOR_THE_AUTHENTICATED_USER", {"per_page": 10})
        
        repos = []
        if isinstance(response, dict) and "data" in response and "repositories" in response["data"]:
            repos = response["data"]["repositories"]
        elif isinstance(response, list):
            repos = response

        for repo in repos:
            if not isinstance(repo, dict): continue
            self._upsert_signal(
                source=SignalSource.github,
                type=SignalType.knowledge,
                title=f"Repo: {repo.get('full_name')}",
                description=repo.get("description") or "GitHub Repository",
                due_datetime=None,
                source_metadata={"id": str(repo.get("id")), "url": repo.get("html_url")},
                confidence=1.0
            )

        # Also fetch issues
        issues_resp = self._execute_composio_action("GITHUB_LIST_ISSUES_ASSIGNED_TO_THE_AUTHENTICATED_USER", {"filter": "all", "state": "open"})
        issues = []
        if isinstance(issues_resp, dict) and "data" in issues_resp and "issues" in issues_resp["data"]:
            issues = issues_resp["data"]["issues"]
        elif isinstance(issues_resp, list):
            issues = issues_resp

        for issue in issues:
            if not isinstance(issue, dict): continue
            self._upsert_signal(
                source=SignalSource.github,
                type=SignalType.task,
                title=f"Issue: {issue.get('title')}",
                description=issue.get("body") or "",
                due_datetime=None,
                source_metadata={"id": str(issue.get("id")), "url": issue.get("html_url")},
                confidence=1.0
            )
        
        self.db.commit()
        logger.info("Synced GitHub repositories and issues via Composio.")

    def sync_notion(self):
        """Fetch pages from Notion using Composio."""
        response = self._execute_composio_action("NOTION_SEARCH_NOTION_PAGE", {"query": ""})
        
        pages = []
        if isinstance(response, dict) and "data" in response and "results" in response["data"]:
            pages = response["data"]["results"]
        elif isinstance(response, list):
            pages = response

        for page in pages:
            if not isinstance(page, dict): continue
            title = "Untitled Notion Page"
            properties = page.get("properties", {})
            # Notion titles can be in different fields depending on the database/page type
            for prop in properties.values():
                if prop.get("type") == "title":
                    title_content = prop.get("title", [])
                    if title_content:
                        title = title_content[0].get("plain_text", title)
                    break
            
            self._upsert_signal(
                source=SignalSource.notion,
                type=SignalType.knowledge,
                title=f"Notion: {title}",
                description="",
                due_datetime=None,
                source_metadata={"id": page.get("id"), "url": page.get("url")},
                confidence=1.0
            )
            
        self.db.commit()
        logger.info("Synced Notion pages via Composio.")

    def sync_all(self, vector_store=None):
        if not self.toolset:
            logger.warning("Cannot sync: Composio not configured.")
            return
            
        self.sync_todoist()
        self.sync_slack()
        self.sync_google()
        self.sync_github()
        self.sync_notion()

    def _upsert_signal(self, source: SignalSource, type: SignalType, title: str, description: str, 
                       due_datetime: str, source_metadata: dict, confidence: float):
        
        meta_id = str(source_metadata.get("id"))
        existing = None
        if meta_id and meta_id != "None":
            for sig in self.db.query(ExternalSignal).filter(ExternalSignal.source == source).all():
                if str(sig.source_metadata.get("id")) == meta_id:
                    existing = sig
                    break
                    
        import dateutil.parser
        parsed_date = None
        if due_datetime:
            try:
                parsed_date = dateutil.parser.parse(due_datetime).replace(tzinfo=None)
            except:
                pass
                
        if existing:
            existing.title = title
            existing.description = description
            existing.due_datetime = parsed_date
            existing.confidence = confidence
            existing.source_metadata = source_metadata
        else:
            new_sig = ExternalSignal(
                source=source,
                type=type,
                title=title,
                description=description,
                due_datetime=parsed_date,
                source_metadata=source_metadata,
                confidence=confidence
            )
            self.db.add(new_sig)
