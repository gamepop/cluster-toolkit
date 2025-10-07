import spacy
from typing import List, Dict, Any, Optional

class Intent:
    def __init__(self, action: str, entities: Dict[str, Any], context: Dict[str, Any]):
        self.action = action
        self.entities = entities
        self.context = context

class NLPProcessor:
    def __init__(self):
        self.nlp = spacy.load("en_core_web_sm")

        self.context_manager = {} # Simple dict for context management for now

    async def analyze(self, message: str, user_id: int) -> Intent:
        # Get user context
        user_context = self.context_manager.get(user_id, {})

        # Simple rule-based intent classification
        if "list clusters" in message.lower():
            intent = "list_clusters"
        elif "create cluster" in message.lower() or "deploy cluster" in message.lower():
            intent = "create_cluster"
        elif "job status" in message.lower():
            intent = "show_job_status"
        elif "help" in message.lower():
            intent = "help"
        else:
            intent = "unknown"

        # Simple entity extraction (placeholder)
        entities = self._extract_entities(message)

        return Intent(action=intent, entities=entities, context=user_context)

    def _extract_entities(self, message: str) -> Dict[str, Any]:
        entities = {}
        # Simple regex for cluster name
        import re
        match = re.search(r"(?:named|called)\s+['\"]?(?P<name>[\w-]+)['\"]?", message)
        if match:
            entities["name"] = match.group("name")

        match = re.search(r"job\s+(?P<job_id>\d+)", message)
        if match:
            entities["job_id"] = int(match.group("job_id"))

        doc = self.nlp(message)
        for ent in doc.ents:
            if ent.label_ == "CARDINAL":
                entities["nodes"] = ent.text
        return entities
