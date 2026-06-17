# agent-failgen
> Generate synthetic AI agent failure traces for testing monitoring tools

```
$ agent-failgen --scenario pii_leak --count 100
Generated 100 synthetic failure traces → ./out/pii_leak_100.jsonl

Trace shape: tool_name, input, output, error_code, latency_ms
Failure modes: pii_leak, infinite_loop, dangerous_call, hallucination
```

## Overview
A synthetic data generator for AI agent failure traces. Produces realistic JSONL traces covering common failure modes (PII leak, infinite loop, dangerous tool call, hallucination) so you can stress-test monitoring tools like agent-audit, LangSmith, or custom dashboards.

## Features
- 4 built-in failure scenarios (PII leak, infinite loop, dangerous call, hallucination)
- Configurable trace count and output path
- Realistic latency distributions and tool-call sequences
- Seedable for reproducible test datasets

## Tech Stack
![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white) ![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)

## Installation
```bash
git clone https://github.com/MeGaurav4/agent-failgen.git
cd agent-failgen
pip install -e .
```

## Usage
```bash
agent-failgen --scenario pii_leak --count 100 --out ./out/
agent-failgen --scenario all --count 1000 --seed 42
```

## License
MIT