import logging
import sys
import uuid
from contextvars import ContextVar

import structlog

request_id_var: ContextVar[str] = ContextVar("request_id", default="")
agent_run_id_var: ContextVar[str] = ContextVar("agent_run_id", default="")


def bind_context(**kwargs: str) -> None:
    for key, value in kwargs.items():
        if key == "request_id":
            request_id_var.set(value)
        elif key == "agent_run_id":
            agent_run_id_var.set(value)


def new_request_id() -> str:
    rid = f"req_{uuid.uuid4().hex[:12]}"
    request_id_var.set(rid)
    return rid


def new_agent_run_id() -> str:
    aid = f"run_{uuid.uuid4().hex[:12]}"
    agent_run_id_var.set(aid)
    return aid


def _add_context(_logger, _method, event_dict):
    rid = request_id_var.get()
    aid = agent_run_id_var.get()
    if rid:
        event_dict["request_id"] = rid
    if aid:
        event_dict["agent_run_id"] = aid
    return event_dict


def configure_logging(log_level: str = "INFO") -> None:
    logging.basicConfig(format="%(message)s", stream=sys.stdout, level=getattr(logging, log_level))
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            _add_context,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(getattr(logging, log_level)),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
    )


def get_logger(name: str):
    return structlog.get_logger(name)
