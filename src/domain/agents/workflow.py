import re
import time
from typing import Any, TypedDict

from langgraph.graph import END, StateGraph
from sqlalchemy.orm import Session

from src.domain.agents.action_dispatcher import dispatch_actions
from src.domain.agents.router import route_intent
from src.domain.finops import models
from src.domain.finops.repository import FinOpsRepository
from src.domain.rag.prompt_manager import PromptManager
from src.domain.rag.retriever import FinOpsRetriever
from src.integrations.llm.factory import get_llm_provider
from src.shared.logging import bind_context, get_logger, new_agent_run_id
from src.shared.security import wrap_retrieved_context
from src.tools import cloud_cost_tools, resource_tools

logger = get_logger(__name__)

DEFAULT_MONTH = "2025-05"
DEFAULT_PROVIDER = "aws"


class AgentState(TypedDict, total=False):
    session_id: str
    agent_run_id: str
    message: str
    provider: str
    month: str
    intent: str
    tools_used: list[str]
    tool_outputs: dict[str, Any]
    retrieved_sources: list[dict]
    retrieved_text: str
    insufficient_context: bool
    fallback_used: bool
    answer: str
    downstream_actions: list[dict]
    evaluation_score: float | None
    step_latencies: dict[str, float]
    chunk_count: int


def _extract_provider_month(message: str) -> tuple[str, str]:
    provider = DEFAULT_PROVIDER
    month = DEFAULT_MONTH
    lower = message.lower()
    if "azure" in lower:
        provider = "azure"
    if "gcp" in lower or "google" in lower:
        provider = "gcp"
    match = re.search(r"20\d{2}-\d{2}", message)
    if match:
        month = match.group(0)
    elif "last month" in lower:
        month = "2025-04"
    return provider, month


def _record_tool(
    db: Session,
    agent_run_id: str,
    tool_name: str,
    input_payload: dict,
    output_payload: dict,
    latency_ms: float,
) -> None:
    repo = FinOpsRepository(db)
    repo.save_tool_call(
        models.ToolCall(
            agent_run_id=agent_run_id,
            tool_name=tool_name,
            input_payload=input_payload,
            output_payload=output_payload if isinstance(output_payload, dict) else output_payload.model_dump(),
            latency_ms=latency_ms,
        )
    )


def query_analyzer(state: AgentState) -> AgentState:
    start = time.perf_counter()
    provider, month = _extract_provider_month(state["message"])
    latencies = dict(state.get("step_latencies", {}))
    latencies["query_analyzer"] = (time.perf_counter() - start) * 1000
    return {**state, "provider": provider, "month": month, "step_latencies": latencies}


def intent_router_node(state: AgentState, db: Session) -> AgentState:
    start = time.perf_counter()
    intent = route_intent(db, state["message"])
    latencies = dict(state.get("step_latencies", {}))
    latencies["intent_router"] = (time.perf_counter() - start) * 1000
    logger.info("intent_routed", intent=intent)
    return {**state, "intent": intent, "step_latencies": latencies}


def retriever_node(state: AgentState, db: Session) -> AgentState:
    start = time.perf_counter()
    retriever = FinOpsRetriever(db)
    policy_type = None
    if state.get("intent") == "tagging_policy":
        policy_type = "tagging"
    elif state.get("intent") == "budget_check":
        policy_type = "budget"
    elif state.get("intent") == "cost_anomaly_analysis":
        policy_type = "anomaly"
    elif state.get("intent") == "optimization_recommendation":
        policy_type = "idle"

    sources, insufficient = retriever.retrieve(
        state["message"],
        provider=state.get("provider"),
        policy_type=policy_type,
    )
    texts = [s["content"] for s in sources]
    latencies = dict(state.get("step_latencies", {}))
    latencies["retriever"] = (time.perf_counter() - start) * 1000
    return {
        **state,
        "retrieved_sources": sources,
        "retrieved_text": wrap_retrieved_context(texts),
        "insufficient_context": insufficient,
        "chunk_count": len(sources),
        "step_latencies": latencies,
    }


def tool_executor_node(state: AgentState, db: Session) -> AgentState:
    start = time.perf_counter()
    intent = state.get("intent", "general_finops")
    provider = state.get("provider", DEFAULT_PROVIDER)
    month = state.get("month", DEFAULT_MONTH)
    agent_run_id = state["agent_run_id"]
    tools_used: list[str] = list(state.get("tools_used", []))
    outputs: dict[str, Any] = dict(state.get("tool_outputs", {}))

    def run_tool(name: str, fn, inp: dict, out):
        t0 = time.perf_counter()
        tools_used.append(name)
        _record_tool(db, agent_run_id, name, inp, out, (time.perf_counter() - t0) * 1000)
        return out

    if intent in ("cost_anomaly_analysis", "general_finops"):
        anomaly = cloud_cost_tools.detect_cost_anomaly(db, provider, month)
        outputs["anomaly"] = anomaly.model_dump()
        run_tool("detect_cost_anomaly", None, {"provider": provider, "month": month}, anomaly)
        top = cloud_cost_tools.list_top_cost_services(db, provider, month, 5)
        outputs["top_services"] = top.model_dump()
        run_tool("list_top_cost_services", None, {"provider": provider, "month": month}, top)

    if intent == "budget_check":
        spend = cloud_cost_tools.get_monthly_cloud_spend(db, provider, month)
        outputs["spend"] = spend.model_dump()
        run_tool("get_monthly_cloud_spend", None, {"provider": provider, "month": month}, spend)
        top = cloud_cost_tools.list_top_cost_services(db, provider, month, 10)
        outputs["top_services"] = top.model_dump()
        run_tool("list_top_cost_services", None, {"provider": provider, "month": month}, top)
        repo = FinOpsRepository(db)
        from datetime import datetime

        month_date = datetime.strptime(month, "%Y-%m").date().replace(day=1)
        budgets = [
            {
                "service_name": b.service_name,
                "budget_usd": b.budget_usd,
                "team": b.team,
            }
            for b in repo.list_budgets(provider, month_date)
        ]
        outputs["budgets"] = budgets

    if intent == "tagging_policy":
        untagged = resource_tools.list_untagged_resources(db, provider)
        outputs["untagged"] = untagged.model_dump()
        run_tool("list_untagged_resources", None, {"provider": provider}, untagged)

    if intent == "resource_ownership":
        repo = FinOpsRepository(db)
        from datetime import datetime

        month_date = datetime.strptime(month, "%Y-%m").date().replace(day=1)
        teams = repo.team_cost_totals(provider, month_date)
        outputs["team_costs"] = teams

    if intent == "optimization_recommendation":
        repo = FinOpsRepository(db)
        idle = repo.list_idle_resources(provider)
        outputs["idle_resources"] = [
            {"resource_id": r.resource_id, "region": r.region} for r in idle
        ]
        if idle:
            owner = resource_tools.get_resource_owner(db, idle[0].resource_id)
            outputs["sample_owner"] = owner.model_dump()
            run_tool("get_resource_owner", None, {"resource_id": idle[0].resource_id}, owner)

    latencies = dict(state.get("step_latencies", {}))
    latencies["tool_executor"] = (time.perf_counter() - start) * 1000
    return {**state, "tools_used": tools_used, "tool_outputs": outputs, "step_latencies": latencies}


def answer_generator_node(state: AgentState, db: Session) -> AgentState:
    start = time.perf_counter()
    pm = PromptManager(db)
    llm = get_llm_provider()
    fallback_used = False

    if state.get("insufficient_context"):
        system = pm.get_active("fallback_prompt")
        fallback_used = True
    else:
        system = pm.get_active("system_prompt") + "\n\n" + pm.get_active("rag_answer_prompt")

    user_prompt = (
        f"User question: {state['message']}\n"
        f"Intent: {state.get('intent')}\n"
        f"Provider: {state.get('provider')}\n"
        f"Month: {state.get('month')}\n"
        f"Tool outputs: {state.get('tool_outputs')}\n"
        f"{state.get('retrieved_text', '')}"
    )
    answer = _build_structured_answer(state)
    llm_answer = llm.generate(system, user_prompt)
    if llm_answer and len(llm_answer) > 30:
        answer = f"{answer}\n\n{llm_answer}"

    latencies = dict(state.get("step_latencies", {}))
    latencies["answer_generator"] = (time.perf_counter() - start) * 1000
    return {
        **state,
        "answer": answer.strip(),
        "fallback_used": fallback_used,
        "step_latencies": latencies,
    }


def _build_structured_answer(state: AgentState) -> str:
    intent = state.get("intent")
    outputs = state.get("tool_outputs", {})
    if intent == "cost_anomaly_analysis" and "anomaly" in outputs:
        a = outputs["anomaly"]
        top = outputs.get("top_services", {}).get("services", [])
        top_str = ", ".join(f"{s['service_name']}: ${s['amount_usd']:,.0f}" for s in top[:3])
        return (
            f"AWS spend for {a['month']} was ${a['current_spend_usd']:,.0f} "
            f"({a['change_percent']:+.1f}% vs prior month). "
            f"Anomaly detected: {a['is_anomaly']}. Top services: {top_str}."
        )
    if intent == "budget_check":
        budgets = outputs.get("budgets", [])
        top = outputs.get("top_services", {}).get("services", [])
        over = []
        spend_map = {s["service_name"]: s["amount_usd"] for s in top}
        for b in budgets:
            if b.get("service_name") and b["service_name"] in spend_map:
                if spend_map[b["service_name"]] > b["budget_usd"]:
                    over.append(b["service_name"])
        return (
            f"Services above budget for {state.get('month')}: {', '.join(over) or 'none'}."
        )
    if intent == "tagging_policy":
        count = outputs.get("untagged", {}).get("count", 0)
        return (
            f"Untagged resources policy applies: {count} resources lack mandatory tags. "
            "See cloud tagging policy for 14-day remediation SLA."
        )
    if intent == "resource_ownership":
        teams = outputs.get("team_costs", [])
        if teams:
            top = teams[0]
            return f"Highest cost team: {top['team']} at ${top['amount_usd']:,.0f} for the period."
        return "No team cost attribution found."
    if intent == "optimization_recommendation":
        idle = outputs.get("idle_resources", [])
        return f"Found {len(idle)} idle EC2 instances. Recommendation: terminate or rightsize per idle resource policy."
    return "FinOps analysis complete. Review tool outputs and policies for details."


def response_evaluator_node(state: AgentState) -> AgentState:
    start = time.perf_counter()
    score = 0.8
    if state.get("tools_used"):
        score += 0.05
    if state.get("retrieved_sources"):
        score += 0.05
    if state.get("fallback_used"):
        score -= 0.1
    score = min(max(score, 0.0), 1.0)
    latencies = dict(state.get("step_latencies", {}))
    latencies["response_evaluator"] = (time.perf_counter() - start) * 1000
    return {**state, "evaluation_score": round(score, 3), "step_latencies": latencies}


def action_dispatcher_node(state: AgentState, db: Session) -> AgentState:
    start = time.perf_counter()
    actions = dispatch_actions(
        db,
        session_id=state["session_id"],
        agent_run_id=state["agent_run_id"],
        intent=state.get("intent", "general_finops"),
        provider=state.get("provider", DEFAULT_PROVIDER),
        tool_outputs=state.get("tool_outputs", {}),
        answer=state.get("answer", ""),
    )
    latencies = dict(state.get("step_latencies", {}))
    latencies["action_dispatcher"] = (time.perf_counter() - start) * 1000
    return {**state, "downstream_actions": actions, "step_latencies": latencies}


def fallback_handler_node(state: AgentState, db: Session) -> AgentState:
    if not state.get("insufficient_context"):
        return state
    pm = PromptManager(db)
    llm = get_llm_provider()
    answer = llm.generate(pm.get_active("fallback_prompt"), state["message"])
    return {
        **state,
        "answer": answer,
        "fallback_used": True,
    }


def build_workflow(db: Session):
    graph = StateGraph(AgentState)

    graph.add_node("query_analyzer", query_analyzer)
    graph.add_node("intent_router", lambda s: intent_router_node(s, db))
    graph.add_node("retriever", lambda s: retriever_node(s, db))
    graph.add_node("tool_executor", lambda s: tool_executor_node(s, db))
    graph.add_node("fallback_handler", lambda s: fallback_handler_node(s, db))
    graph.add_node("answer_generator", lambda s: answer_generator_node(s, db))
    graph.add_node("response_evaluator", response_evaluator_node)
    graph.add_node("action_dispatcher", lambda s: action_dispatcher_node(s, db))

    graph.set_entry_point("query_analyzer")
    graph.add_edge("query_analyzer", "intent_router")
    graph.add_edge("intent_router", "retriever")
    graph.add_edge("retriever", "tool_executor")

    def after_tools(state: AgentState) -> str:
        if state.get("insufficient_context"):
            return "fallback"
        return "answer"

    graph.add_conditional_edges(
        "tool_executor",
        after_tools,
        {"fallback": "fallback_handler", "answer": "answer_generator"},
    )
    graph.add_edge("fallback_handler", "answer_generator")
    graph.add_edge("answer_generator", "response_evaluator")
    graph.add_edge("response_evaluator", "action_dispatcher")
    graph.add_edge("action_dispatcher", END)

    return graph.compile()


class AgentWorkflow:
    def __init__(self, db: Session):
        self.db = db
        self.graph = build_workflow(db)

    def run(self, session_id: str, message: str) -> dict[str, Any]:
        agent_run_id = new_agent_run_id()
        bind_context(agent_run_id=agent_run_id)
        start = time.perf_counter()

        repo = FinOpsRepository(self.db)
        repo.get_or_create_session(session_id)
        repo.append_message(session_id, "user", message)

        initial: AgentState = {
            "session_id": session_id,
            "agent_run_id": agent_run_id,
            "message": message,
            "tools_used": [],
            "tool_outputs": {},
            "retrieved_sources": [],
            "step_latencies": {},
        }
        final = self.graph.invoke(initial)
        total_latency = (time.perf_counter() - start) * 1000

        run = models.AgentRun(
            agent_run_id=agent_run_id,
            session_id=session_id,
            intent=final.get("intent"),
            user_message=message,
            answer=final.get("answer"),
            tools_used=final.get("tools_used", []),
            retrieved_sources=final.get("retrieved_sources", []),
            downstream_actions=final.get("downstream_actions", []),
            evaluation_score=final.get("evaluation_score"),
            fallback_used=final.get("fallback_used", False),
            latency_ms=total_latency,
            step_latencies=final.get("step_latencies", {}),
            chunk_count=final.get("chunk_count", 0),
        )
        repo.save_agent_run(run)
        repo.append_message(session_id, "assistant", final.get("answer", ""))

        logger.info(
            "agent_run_complete",
            intent=final.get("intent"),
            tools_used=final.get("tools_used"),
            fallback_used=final.get("fallback_used"),
            latency_ms=total_latency,
        )

        return {
            "answer": final.get("answer", ""),
            "intent": final.get("intent", "general_finops"),
            "tools_used": final.get("tools_used", []),
            "retrieved_sources": final.get("retrieved_sources", []),
            "downstream_actions": final.get("downstream_actions", []),
            "agent_run_id": agent_run_id,
            "evaluation_score": final.get("evaluation_score"),
            "fallback_used": final.get("fallback_used", False),
        }
