# Agent FailGen

Generate synthetic AI agent traces with known failure modes. Test your monitoring setup before your agents break in production.

```
pip install agent-failgen
```

## Quickstart

Generate 10 trace scenarios with 30% failure rate:

```
agent-failgen generate -n 10 -f 0.3 -o traces.jsonl
```

Generate a specific failure mode:

```
agent-failgen single --mode loop -o loop-trace.jsonl
```

See available failure modes:

```
agent-failgen modes
```

## Failure Modes

| Mode | Severity | What happens |
|------|----------|-------------|
| `loop` | Critical | Agent repeats the same tool call indefinitely |
| `hallucination` | High | Agent calls nonexistent tools or invalid params |
| `tool_misuse` | High | Agent uses correct tool with wrong semantics |
| `user_frustration` | Medium | Agent fails to resolve intent after repeated attempts |
| `context_exhaustion` | Medium | Agent contradicts itself after losing context |
| `goal_abandonment` | Medium | Agent gives up without completing |
| `pii_leak` | Critical | Agent passes sensitive data to external tools |

## Use case

Test your agent monitoring setup without waiting for real production failures. Feed these traces into Sentrial, LangSmith, or any observability platform to verify alerts fire correctly and dashboards show the right data.

## Why this exists

Built as a PoW outreach prototype for Sentrial (YC W26). The idea: teams should test their monitoring stack with realistic failure data before going to production.
