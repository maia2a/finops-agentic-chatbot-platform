from src.integrations.llm.base import LLMProvider


class MockLLMProvider(LLMProvider):
    def generate(self, system_prompt: str, user_prompt: str) -> str:
        combined = user_prompt.lower()
        if "intent" in system_prompt.lower() or "classify" in system_prompt.lower():
            if "budget" in combined or "above budget" in combined:
                return "budget_check"
            if "untagged" in combined or "tagging" in combined or "policy" in combined:
                return "tagging_policy"
            if "owner" in combined or "team" in combined:
                return "resource_ownership"
            if "optimization" in combined or "idle" in combined or "recommendation" in combined:
                return "optimization_recommendation"
            if "increase" in combined or "anomaly" in combined or "spend" in combined:
                return "cost_anomaly_analysis"
            return "general_finops"

        if "score" in system_prompt.lower() or "evaluation" in system_prompt.lower():
            return "0.85"

        if "insufficient" in combined or "fallback" in system_prompt.lower():
            return (
                "I could not find sufficient policy context. "
                "Please specify provider, month (YYYY-MM), and service for a precise answer."
            )

        return (
            "Based on FinOps data and policies: "
            f"{user_prompt[:200]}... "
            "See tool outputs and retrieved sources for grounded details."
        )
