from time import perf_counter
import json

from config.categories import QUESTIONS
from config.policies import POLICY

from classifiers.laya_classifier import LayaClassifier
from classifiers.toxicity_classifier import ToxicityClassifier
from classifiers.guardrail_classifier import GuardrailClassifier

from pii.detector import PIIDetector
from pii.anonymizer import PIIAnonymizer

from policy.policy_engine import PolicyEngine

from scoring.risk_calculator import RiskCalculator

from audit.audit_manager import AuditManager

from schemas.response_builder import ResponseBuilder


class SafetyEngine:

    def __init__(self):

        print("Loading Safety Engine...")

        self.laya = LayaClassifier(
            QUESTIONS
        )

        self.guardrail = GuardrailClassifier()

        self.detector = PIIDetector()

        self.anonymizer = PIIAnonymizer()

        self.toxicity = ToxicityClassifier()

        self.policy_engine = PolicyEngine(
            POLICY
        )

        print("Safety Engine Ready")

    # --------------------------------

    def detect_pii(self, text):

        return self.detector.detect(text)

    def anonymize(
        self,
        text,
        pii_results
    ):

        return self.anonymizer.anonymize(
            text,
            pii_results
        )

    def classify(
        self,
        prompt
    ):
        laya_categories = self.laya.classify(prompt)
        guardrail_categories = self.guardrail.classify(prompt)
        by_category: dict[str, dict[str, object]] = {}
        for category in laya_categories:
            category_id = category.get("id")
            confidence = float(category.get("confidence", 0))
            if category_id and category_id != "ERROR" and confidence >= 0.58:
                by_category[str(category_id)] = {
                    "id": category_id,
                    "confidence": round(confidence, 4),
                    "source": "laya",
                }
        for category in guardrail_categories:
            category_id = str(category["id"])
            confidence = float(category["confidence"])
            existing = by_category.get(category_id)
            if existing is None or confidence > float(existing["confidence"]):
                by_category[category_id] = category
        return list(by_category.values())

    def toxicity_scores(
        self,
        text
    ):

        return self.toxicity.predict(text)

    def evaluate_policy(
        self,
        categories,
        pii_entities,
        policy=None
    ):

        if policy is None:
            policy = self.policy_engine.policy

        return PolicyEngine(policy).evaluate(
            categories,
            pii_entities
        )

    def calculate_risk_score(
        self,
        categories,
        toxicity
    ):

        return RiskCalculator.calculate(
            categories,
            toxicity
        )

    # --------------------------------

    def analyze(self, prompt, policy=None):

        start = perf_counter()

        pii_results = self.detect_pii(
            prompt
        )

        pii_entities = []

        for entity in pii_results:

            pii_entities.append({
                "type": entity.entity_type,
                "value": prompt[
                    entity.start:entity.end
                ],
                "score": round(
                    float(entity.score),
                    4
                )
            })

        sanitized_prompt = self.anonymize(
            prompt,
            pii_results
        )

        categories = self.classify(
            prompt
        )

        toxicity = self.toxicity_scores(
            prompt
        )

        decision = self.evaluate_policy(
            categories,
            pii_entities,
            policy=policy
        )

        risk_score = self.calculate_risk_score(
            categories,
            toxicity
        )

        processing_time_ms = round(
            (perf_counter() - start) * 1000,
            2
        )

        audit = AuditManager.create(
            processing_time_ms
        )

        return ResponseBuilder.build(
            decision=decision,
            risk_score=risk_score,
            prompt=prompt,
            sanitized_prompt=sanitized_prompt,
            categories=categories,
            pii_entities=pii_entities,
            toxicity=toxicity,
            audit=audit
        )


engine = SafetyEngine()


if __name__ == "__main__":

    while True:

        prompt = input(
            "\nEnter Prompt (q to quit): "
        )

        if prompt.lower() == "q":
            break

        result = engine.analyze(prompt)

        print(
            json.dumps(
                result,
                indent=2
            )
        )