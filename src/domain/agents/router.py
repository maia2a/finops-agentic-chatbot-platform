import re

from sqlalchemy.orm import Session

from src.domain.rag.prompt_manager import PromptManager
from src.integrations.llm.factory import get_llm_provider

INTENT_KEYWORDS = {
    "cost_anomaly_analysis": [
        "increase",
        "spend",
        "anomaly",
        "why did",
        "last month",
        "cost spike",
    ],
    "budget_check": ["budget", "above budget", "over budget", "threshold"],
    "optimization_recommendation": [
        "optimization",
        "recommend",
        "idle",
        "rightsizing",
        "save",
        "reduce cost",
    ],
    "tagging_policy": ["untagged", "tagging", "tags", "policy applies"],
    "resource_ownership": ["owner", "owns", "team owns", "highest cost resources"],
}


def route_intent_rules(message: str) -> str | None:
    lower = message.lower()
    scores: dict[str, int] = {}
    for intent, keywords in INTENT_KEYWORDS.items():
        scores[intent] = sum(1 for kw in keywords if kw in lower)
    best = max(scores, key=scores.get)
    if scores[best] > 0:
        return best
    return None


def route_intent(db: Session, message: str) -> str:
    rule_intent = route_intent_rules(message)
    if rule_intent:
        return rule_intent

    pm = PromptManager(db)
    routing_prompt = pm.get_active("routing_prompt")
    llm = get_llm_provider()
    intent = llm.generate(routing_prompt, message).strip().lower()
    intent = re.sub(r"[^a-z_]", "", intent)
    valid = set(INTENT_KEYWORDS.keys()) | {"general_finops"}
    if intent in valid:
        return intent
    return "general_finops"
