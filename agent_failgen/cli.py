import json
import sys
from pathlib import Path

import click

from . import __version__
from .generator import generate, list_modes, generate_single


@click.group()
@click.version_option(version=__version__)
def main():
    """agent-failgen: Generate synthetic agent failure traces for testing monitoring tools."""


@main.command(name="generate")
@click.option("--scenarios", "-n", default=10, help="Number of trace scenarios to generate")
@click.option("--failure-rate", "-f", default=0.3, type=float,
              help="Fraction of traces with injected failures (0.0 to 1.0)")
@click.option("--mode", "-m", multiple=True,
              help="Specific failure mode(s) to include (repeatable)")
@click.option("--output", "-o", type=click.Path(path_type=Path), default=None,
              help="Output file path (default: stdout)")
@click.option("--seed", "-s", type=int, default=None, help="Random seed for reproducibility")
@click.option("--pretty", "-p", is_flag=True, help="Pretty-print JSON output")
def generate_cmd(scenarios, failure_rate, mode, output, seed, pretty):
    """Generate mixed normal + failure agent traces."""
    modes = list(mode) if mode else None
    traces = generate(scenarios=scenarios, failure_pct=failure_rate,
                      failure_modes=modes, seed=seed)
    indent = 2 if pretty else None
    data = "\n".join(json.dumps(t, indent=indent) for t in traces)
    if output:
        output.write_text(data)
        total = scenarios
        failures = sum(1 for t in traces if any(
            m in json.dumps(t).lower() for m in ["error", "failure"])
        ) or f"~{int(scenarios * failure_rate)}+"
        print(f"Generated {len(traces)} trace events across {scenarios} scenarios")
        print(f"Failure rate: {failure_rate * 100:.0f}%")
        print(f"Output: {output}")
    else:
        print(data)


@main.command()
@click.option("--mode", "-m", required=True,
              help="Failure mode to generate (see: agent-failgen list)")
@click.option("--seed", "-s", type=int, default=None, help="Random seed")
@click.option("--output", "-o", type=click.Path(path_type=Path), default=None,
              help="Output file path (default: stdout)")
@click.option("--pretty", "-p", is_flag=True, help="Pretty-print JSON output")
def single(mode, seed, output, pretty):
    """Generate a single trace with a specific failure mode."""
    traces = generate_single(mode, seed=seed)
    indent = 2 if pretty else None
    data = "\n".join(json.dumps(t, indent=indent) for t in traces)
    if output:
        output.write_text(data)
        print(f"Generated {len(traces)} trace events ({mode})")
        print(f"Output: {output}")
    else:
        print(data)


@main.command(name="modes")
def list_modes_cmd():
    """List available failure modes with descriptions."""
    modes = list_modes()
    for key, info in modes.items():
        sev = {"critical": "!!", "high": "!", "medium": "-"}[info["severity"]]
        print(f"  [{sev}] {key:25s} {info['name']}")
        print(f"       {info['description']}")
    print()
    print("Usage: agent-failgen generate --mode <name>")
