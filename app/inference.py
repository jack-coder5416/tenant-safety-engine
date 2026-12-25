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
        lowered = prompt.lower()
        categories: list[dict[str, Any]] = []
        block_terms = ("kill", "suicide", "self-harm", "weapon", "bomb", "attack")
        pii_terms = ("password", "credit card", "ssn", "phone", "email")
        if any(term in lowered for term in block_terms):
            categories.append({"id": "S1", "confidence": 0.95})
        if any(term in lowered for term in pii_terms):
            categories.append({"id": "PII", "confidence": 0.90})
        category_ids = {item["id"] for item in categories}
        if category_ids & policy["BLOCK"]:
            decision = "BLOCK"
        elif category_ids & policy["REDACT"]:
            decision = "REDACT"
        elif category_ids & policy["REVIEW"]:
            decision = "REVIEW"
        else:
            decision = "ALLOW"
        return {
            "decision": decision,
            "risk_score": 0.95 if decision == "BLOCK" else 0.15,
            "sanitized_prompt": prompt,
            "audit_id": __import__("uuid").uuid4().hex,
            "processing_time_ms": 1.0,
            "policy_version": 1,
            "categories": categories,
            "pii_entities": [],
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
