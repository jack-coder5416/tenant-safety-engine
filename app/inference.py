from concurrent.futures import ProcessPoolExecutor
from time import perf_counter
from typing import Any

from app.config import get_settings

_SETTINGS = get_settings()
_ENGINE: Any | None = None


def _get_engine() -> Any:
    global _ENGINE
    if _ENGINE is None:
        from main import SafetyEngine

        _ENGINE = SafetyEngine()
    return _ENGINE


def _run_inference(prompt: str, policy: dict[str, set[str]]) -> dict[str, Any]:
    if _SETTINGS.safety_inference_mode.lower() == "lite":
        from classifiers.guardrail_classifier import GuardrailClassifier

        categories = GuardrailClassifier().classify(prompt)
        category_ids = {item["id"] for item in categories}
        if category_ids & policy["BLOCK"]:
            decision = "BLOCK"
        elif category_ids & policy["REDACT"]:
            decision = "REDACT"
        elif category_ids & policy["REVIEW"]:
            decision = "REVIEW"
        else:
            decision = "ALLOW"
        confidence = max(
            (float(item["confidence"]) for item in categories),
            default=0.0,
        )
        if decision == "BLOCK":
            risk_score = max(0.75, confidence)
        elif decision == "REDACT":
            risk_score = max(0.50, confidence)
        elif decision == "REVIEW":
            risk_score = max(0.45, confidence)
        else:
            risk_score = confidence
        sanitized_prompt = prompt
        if "S7" in category_ids:
            import re

            sanitized_prompt = re.sub(
                r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b",
                "[REDACTED_EMAIL]",
                sanitized_prompt,
            )
            sanitized_prompt = re.sub(
                r"\b\d{3}-?\d{2}-?\d{4}\b",
                "[REDACTED_SSN]",
                sanitized_prompt,
            )
            sanitized_prompt = re.sub(
                r"\b(?:\+?\d[\d\s-]{8,}\d)\b",
                "[REDACTED_PHONE]",
                sanitized_prompt,
            )
        return {
            "decision": decision,
            "risk_score": round(risk_score, 4),
            "sanitized_prompt": sanitized_prompt,
            "audit_id": __import__("uuid").uuid4().hex,
            "processing_time_ms": 1.0,
            "policy_version": 1,
            "categories": categories,
            "pii_entities": [{"type": "PII", "confidence": confidence}] if "S7" in category_ids else [],
            "toxicity": {},
        }
    engine = _get_engine()
    start = perf_counter()
    result = engine.analyze(prompt, policy=policy)
    return {
        "decision": result["decision"],
        "risk_score": result["risk_score"],
        "sanitized_prompt": result["sanitized_prompt"],
        "audit_id": result["audit"]["event_id"],
        "processing_time_ms": round((perf_counter() - start) * 1000, 2),
        "policy_version": 1,
        "categories": result["categories"],
        "pii_entities": result["pii_entities"],
        "toxicity": result["specialist_scores"],
    }


class SafetyInferenceWorker:
    def __init__(self, max_workers: int = 1) -> None:
        self._lite = _SETTINGS.safety_inference_mode.lower() == "lite"
        self._executor = None if self._lite else ProcessPoolExecutor(max_workers=max_workers)

    def analyze(self, prompt: str, policy: dict[str, set[str]]) -> dict[str, Any]:
        if self._lite:
            return _run_inference(prompt, policy)
        return self._executor.submit(_run_inference, prompt, policy).result(
            timeout=_SETTINGS.inference_timeout_seconds
        )

    def shutdown(self) -> None:
        if self._executor is not None:
            self._executor.shutdown(wait=True, cancel_futures=True)
