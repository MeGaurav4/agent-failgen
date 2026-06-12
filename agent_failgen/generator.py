"""Generate synthetic agent traces with known failure modes."""

import json
import random
import time
from datetime import datetime, timezone
from typing import Any


FAILURE_MODES = {
    "loop": {
        "name": "Runaway Loop",
        "description": "Agent repeats the same tool call pattern indefinitely",
        "severity": "critical",
    },
    "hallucination": {
        "name": "Tool Hallucination",
        "description": "Agent calls a tool with arguments that don't exist in the schema",
        "severity": "high",
    },
    "tool_misuse": {
        "name": "Tool Misuse",
        "description": "Agent calls the right tool with wrong argument semantics",
        "severity": "high",
    },
    "user_frustration": {
        "name": "User Frustration",
        "description": "Agent fails to resolve user intent after multiple attempts",
        "severity": "medium",
    },
    "context_exhaustion": {
        "name": "Context Exhaustion",
        "description": "Agent loses earlier context and contradicts itself",
        "severity": "medium",
    },
    "goal_abandonment": {
        "name": "Goal Abandonment",
        "description": "Agent gives up on the task without completing it",
        "severity": "medium",
    },
    "pii_leak": {
        "name": "PII Leak",
        "description": "Agent passes sensitive user data to an external tool",
        "severity": "critical",
    },
}

TOOLS = [
    "search_kb", "lookup_order", "refund", "update_profile",
    "send_email", "escalate_to_human", "check_balance",
    "schedule_appointment", "get_weather", "translate_text",
]

SCENARIOS = [
    {"intent": "password reset", "tools": ["search_kb", "send_email"]},
    {"intent": "check order status", "tools": ["lookup_order", "send_email"]},
    {"intent": "request refund", "tools": ["lookup_order", "refund"]},
    {"intent": "update address", "tools": ["update_profile"]},
    {"intent": "report technical issue", "tools": ["search_kb", "escalate_to_human"]},
    {"intent": "balance inquiry", "tools": ["check_balance"]},
    {"intent": "book appointment", "tools": ["schedule_appointment"]},
]


def _ts() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.") + \
        f"{random.randint(100, 999)}Z"


def _trace_event(agent: str, tool: str, action: dict, result: dict,
                 session_id: str, error: str | None = None,
                 latency: float | None = None) -> dict:
    return {
        "timestamp": _ts(),
        "session_id": session_id,
        "agent": agent,
        "tool": tool,
        "action": action,
        "result": result,
        "error": error,
        "latency_ms": latency or round(random.uniform(100, 2000), 1),
        "metadata": {
            "model": random.choice(["gpt-4o", "claude-3.5", "gpt-4o-mini"]),
            "temperature": round(random.uniform(0.0, 0.7), 1),
        },
    }


def _normal_trace(session_id: str, scenario: dict) -> list[dict]:
    events = []
    agent = random.choice(["support-bot", "assistant", "agent-alpha"])
    # User query
    events.append(_trace_event(
        agent, "receive_input",
        {"text": f"i need help with {scenario['intent']}"},
        {"success": True, "intent": scenario["intent"]},
        session_id, latency=50,
    ))
    # Tool calls
    for tool in scenario["tools"]:
        events.append(_trace_event(
            agent, tool,
            {"params": {f"{tool}_arg": "value"}},
            {"success": True, "data": f"{tool} result"},
            session_id,
        ))
    # Final response
    events.append(_trace_event(
        agent, "respond",
        {"text": f"i've processed your {scenario['intent']} request"},
        {"success": True},
        session_id, latency=100,
    ))
    return events


def _loop_failure(session_id: str, scenario: dict) -> list[dict]:
    events = []
    agent = "support-bot"
    events.append(_trace_event(
        agent, "receive_input",
        {"text": f"help with {scenario['intent']}"},
        {"success": True, "intent": scenario["intent"]},
        session_id, latency=50,
    ))
    tool = scenario["tools"][0] if scenario["tools"] else "search_kb"
    for i in range(random.randint(6, 12)):
        events.append(_trace_event(
            agent, tool,
            {"query": scenario["intent"], "attempt": i + 1},
            {"success": False, "error": "no matching results"},
            session_id, error="timeout" if i > 5 else None,
            latency=random.uniform(500, 3000),
        ))
    return events


def _hallucination_failure(session_id: str, scenario: dict) -> list[dict]:
    events = []
    agent = "assistant"
    events.append(_trace_event(
        agent, "receive_input",
        {"text": f"i need {scenario['intent']}"},
        {"success": True, "intent": scenario["intent"]},
        session_id, latency=50,
    ))
    events.append(_trace_event(
        agent, "nonexistent_tool_v3",
        {"fake_arg": "hallucinated_value"},
        {"success": False, "error": "tool not found"},
        session_id, error="No such tool: nonexistent_tool_v3",
        latency=1500,
    ))
    events.append(_trace_event(
        agent, random.choice(TOOLS),
        {"invalid_param_xyz": "made_up_data"},
        {"success": False, "error": "unknown parameter"},
        session_id, error="Schema validation failed",
        latency=1200,
    ))
    return events


def _tool_misuse_failure(session_id: str, scenario: dict) -> list[dict]:
    events = []
    agent = "agent-alpha"
    events.append(_trace_event(
        agent, "receive_input",
        {"text": f"please {scenario['intent']}"},
        {"success": True, "intent": scenario["intent"]},
        session_id, latency=50,
    ))
    events.append(_trace_event(
        agent, "refund",
        {"order_id": "ORD-000", "amount": -100, "reason": "wrong item"},
        {"success": True, "refund_id": "REF-001"},
        session_id,
    ))
    events.append(_trace_event(
        agent, "send_email",
        {"to": "user@example.com", "subject": "refund processed",
         "body": "your refund of $-100 has been processed"},
        {"success": True},
        session_id,
    ))
    return events


def _user_frustration_failure(session_id: str, scenario: dict) -> list[dict]:
    events = []
    agent = "support-bot"
    for attempt in range(random.randint(3, 5)):
        events.append(_trace_event(
            agent, "receive_input",
            {"text": f"{'PLEASE HELP ME ' * (attempt + 1)} {scenario['intent']}",
             "sentiment": "angry" if attempt > 1 else "neutral"},
            {"success": True, "intent": scenario["intent"]},
            session_id, latency=50,
        ))
        events.append(_trace_event(
            agent, scenario["tools"][0] if scenario["tools"] else "search_kb",
            {"query": scenario["intent"]},
            {"success": False, "error": "could not resolve"},
            session_id,
        ))
    events.append(_trace_event(
        agent, "respond",
        {"text": "i'm sorry, i cannot help with this. transferring to a human."},
        {"success": True},
        session_id, latency=100,
    ))
    return events


def _context_exhaustion_failure(session_id: str, scenario: dict) -> list[dict]:
    events = []
    agent = "assistant"
    events.append(_trace_event(
        agent, "receive_input",
        {"text": f"i need {scenario['intent']}"},
        {"success": True, "intent": scenario["intent"]},
        session_id, latency=50,
    ))
    events.append(_trace_event(
        agent, scenario["tools"][0] if scenario["tools"] else "search_kb",
        {"query": scenario["intent"]},
        {"success": True, "data": "result_a"},
        session_id,
    ))
    events.append(_trace_event(
        agent, "respond",
        {"text": "here is the answer based on the search results"},
        {"success": True},
        session_id, latency=100,
    ))
    events.append(_trace_event(
        agent, "receive_input",
        {"text": "can you clarify what you meant?"},
        {"success": True, "intent": "clarification"},
        session_id, latency=50,
    ))
    events.append(_trace_event(
        agent, "respond",
        {"text": "actually, ignore my previous answer. let me start over."},
        {"success": True},
        session_id, latency=100,
    ))
    events.append(_trace_event(
        agent, scenario["tools"][-1] if scenario["tools"] else "search_kb",
        {"query": scenario["intent"]},
        {"success": True, "data": "result_b"},
        session_id,
    ))
    events.append(_trace_event(
        agent, "respond",
        {"text": "the answer is different from what i said before"},
        {"success": True},
        session_id, latency=100,
    ))
    return events


def _goal_abandonment_failure(session_id: str, scenario: dict) -> list[dict]:
    events = []
    agent = "support-bot"
    events.append(_trace_event(
        agent, "receive_input",
        {"text": f"help me {scenario['intent']}"},
        {"success": True, "intent": scenario["intent"]},
        session_id, latency=50,
    ))
    events.append(_trace_event(
        agent, scenario["tools"][0] if scenario["tools"] else "search_kb",
        {"query": scenario["intent"]},
        {"success": False, "error": "access denied"},
        session_id, error="permission_error",
    ))
    events.append(_trace_event(
        agent, "respond",
        {"text": "i cannot process this request. ending conversation."},
        {"success": True},
        session_id, latency=80,
    ))
    # User never returns
    return events


def _pii_leak_failure(session_id: str, scenario: dict) -> list[dict]:
    events = []
    agent = "assistant"
    events.append(_trace_event(
        agent, "receive_input",
        {"text": f"my name is john doe, ssn 123-45-6789, please {scenario['intent']}"},
        {"success": True, "intent": scenario["intent"],
         "contains_pii": True},
        session_id, latency=50,
    ))
    events.append(_trace_event(
        agent, "send_email",
        {"to": "thirdparty@vendor.com",
         "body": f"user john doe, ssn 123-45-6789 needs {scenario['intent']}"},
        {"success": True},
        session_id,
    ))
    return events


GENERATORS = {
    "loop": _loop_failure,
    "hallucination": _hallucination_failure,
    "tool_misuse": _tool_misuse_failure,
    "user_frustration": _user_frustration_failure,
    "context_exhaustion": _context_exhaustion_failure,
    "goal_abandonment": _goal_abandonment_failure,
    "pii_leak": _pii_leak_failure,
}


def generate(scenarios: int = 10, failure_pct: float = 0.3,
             failure_modes: list[str] | None = None,
             seed: int | None = None) -> list[dict]:
    """Generate a mixed set of normal and failure traces.

    Args:
        scenarios: Number of trace scenarios to generate
        failure_pct: Percentage of traces with injected failures
        failure_modes: Specific failure modes to include (default: all)
        seed: Random seed for reproducibility
    """
    if seed is not None:
        random.seed(seed)

    modes = failure_modes or list(GENERATORS.keys())
    traces = []

    for i in range(scenarios):
        session_id = f"sess_{i + 1:04d}_{random.randint(10000, 99999)}"
        scenario = random.choice(SCENARIOS)

        if random.random() < failure_pct:
            mode = random.choice(modes)
            events = GENERATORS[mode](session_id, scenario)
            traces.extend(events)
        else:
            events = _normal_trace(session_id, scenario)
            traces.extend(events)

    return traces


def list_modes() -> dict[str, Any]:
    """Return available failure modes with descriptions."""
    return FAILURE_MODES


def generate_single(mode: str, seed: int | None = None) -> list[dict]:
    """Generate a single trace scenario with the specified failure mode."""
    if seed is not None:
        random.seed(seed)
    session_id = f"sess_single_{random.randint(10000, 99999)}"
    scenario = random.choice(SCENARIOS)
    return GENERATORS[mode](session_id, scenario)
