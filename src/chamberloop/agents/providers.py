"""Model adapters. External API calls run inside Temporal activities, never workflows."""

import json
import os
from typing import Any

from chamberloop.agents.schemas import RCAResult
from chamberloop.models.incident import Observation
from chamberloop.simulation.tools import diagnose as heuristic_diagnose


def _observations(payload: dict[str, Any], key: str) -> tuple[Observation, ...]:
    return tuple(Observation(**record) for record in payload[key])


def _validate_result(result: RCAResult, payload: dict[str, Any]) -> RCAResult:
    allowed_services = {
        item["service"] for key in ("metrics", "logs", "deployments") for item in payload[key]
    }
    if result.root_cause is not None and result.root_cause not in allowed_services:
        raise ValueError("Model predicted a service not present in incident evidence")
    allowed_evidence = {
        f"{key}:{index}"
        for key in ("metrics", "logs", "deployments")
        for index, _ in enumerate(payload[key])
    }
    if not set(result.evidence).issubset(allowed_evidence):
        raise ValueError("Model returned nonexistent evidence references")
    return result


async def investigate(payload: dict[str, Any]) -> RCAResult:
    """Return evidence-backed RCA. 'mock' is deterministic; 'openai' needs credentials."""
    provider = payload.get("provider", "mock")
    if provider == "mock":
        prediction = heuristic_diagnose(
            _observations(payload, "metrics"),
            _observations(payload, "logs"),
            _observations(payload, "deployments"),
        )
        indices = [
            f"logs:{index}"
            for index, record in enumerate(payload["logs"])
            if record["service"] == prediction
        ]
        result = RCAResult(
            root_cause=prediction,
            explanation=(
                "Deterministic baseline: selected the service with the highest-severity "
                "log, breaking ties by event time. This is a heuristic, not causal proof."
            ),
            evidence=indices[:5],
            confidence=0.5 if prediction else 0.0,
        )
        return _validate_result(result, payload)
    if provider != "openai":
        raise ValueError(f"Unsupported provider: {provider}")

    from openai import AsyncOpenAI

    if not os.getenv("OPENAI_API_KEY"):
        raise RuntimeError("OPENAI_API_KEY is required for the openai provider")
    model = payload.get("model") or os.getenv("CHAMBERLOOP_OPENAI_MODEL", "gpt-4.1-mini")
    # Limit context in this teaching project. Production should apply privacy and token policies.
    evidence = {key: payload[key] for key in ("metrics", "logs", "deployments")}
    messages = [
        {
            "role": "system",
            "content": (
                "You are an SRE investigator. Return only JSON with keys root_cause, "
                "explanation, evidence, confidence. root_cause must be a service in the "
                "observations or null. evidence entries must reference only provided "
                "array positions, such as logs:0. State uncertainty; do not invent facts."
            ),
        },
        {"role": "user", "content": json.dumps(evidence, sort_keys=True)},
    ]
    async with AsyncOpenAI(timeout=20.0, max_retries=0) as client:
        response = await client.chat.completions.create(
            model=model,
            messages=messages,
            response_format={"type": "json_object"},
            temperature=0,
        )
    content = response.choices[0].message.content
    if not content:
        raise ValueError("Model returned no diagnosis")
    result = RCAResult.model_validate_json(content)
    return _validate_result(result, payload)
