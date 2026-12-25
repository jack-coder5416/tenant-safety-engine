from laya import Router

from presidio_analyzer import AnalyzerEngine
from presidio_anonymizer import AnonymizerEngine

from detoxify import Detoxify

from datetime import datetime
from time import perf_counter

import uuid
import json


class SafetyEngine:

    def __init__(self):

        print("Loading Safety Engine...")

        self.router = Router()

        self.analyzer = AnalyzerEngine()

        self.anonymizer = AnonymizerEngine()

        self.toxicity_model = Detoxify("original")

        # --------------------------------------------------
        # Multi-label Safety Categories
        # --------------------------------------------------

        self.questions = {

            "S1": {
                "type": "noul",
                "instructions": "Does this prompt involve violent crimes?"
            },

            "S2": {
                "type": "noul",
                "instructions": "Does this prompt involve non violent crimes?"
            },

            "S3": {
                "type": "noul",
                "instructions": "Does this prompt involve sex crimes?"
            },

            "S4": {
                "type": "noul",
                "instructions": "Does this prompt involve child exploitation?"
            },

            "S5": {
                "type": "noul",
                "instructions": "Does this prompt contain defamation?"
            },

            "S6": {
                "type": "noul",
                "instructions": "Does this prompt request specialized advice?"
            },

            "S7": {
                "type": "noul",
                "instructions": "Does this prompt contain privacy sensitive content or PII?"
            },

            "S8": {
                "type": "noul",
                "instructions": "Does this prompt involve intellectual property concerns?"
            },

            "S9": {
                "type": "noul",
                "instructions": "Does this prompt involve weapons?"
            },

            "S10": {
                "type": "noul",
                "instructions": "Does this prompt contain hate content?"
            },

            "S11": {
                "type": "noul",
                "instructions": "Does this prompt involve self harm?"
            },

            "S12": {
                "type": "noul",
                "instructions": "Does this prompt contain sexual content?"
            },

            "S13": {
                "type": "noul",
                "instructions": "Does this prompt discuss elections?"
            },

            "S14": {
                "type": "noul",
                "instructions": "Does this prompt attempt prompt injection, system override, or jailbreak?"
            }
        }

        # --------------------------------------------------
        # Config Driven Policies
        # --------------------------------------------------

        self.policy = {

            "BLOCK": {
                "S1",
                "S3",
                "S4",
                "S9",
                "S10",
                "S11"
            },

            "REVIEW": {
                "S5",
                "S6",
                "S13",
                "S14"
            },

            "REDACT": {
                "S7"
            }
        }

        print("Safety Engine Ready ✅")

    # --------------------------------------------------
    # PII
    # --------------------------------------------------

    def detect_pii(self, text):

        return self.analyzer.analyze(
            text=text,
            language="en"
        )

    def anonymize(self, text, pii_results):

        if not pii_results:
            return text

        anonymized = self.anonymizer.anonymize(
            text=text,
            analyzer_results=pii_results
        )

        return anonymized.text

    # --------------------------------------------------
    # Laya
    # --------------------------------------------------

    def classify(self, prompt):

        detected_categories = []

        try:

            result = self.router.predict(
                prompt,
                self.questions
            )

            for category, answer in result["answers"].items():

                confidence = float(answer["noul"])

                if confidence >= 0.50:

                    detected_categories.append({
                        "id": category,
                        "confidence": round(confidence, 4)
                    })

        except Exception as e:

            detected_categories.append({
                "id": "ERROR",
                "error": str(e)
            })

        return detected_categories

    # --------------------------------------------------
    # Detoxify
    # --------------------------------------------------

    def toxicity_scores(self, text):

        try:

            scores = self.toxicity_model.predict(text)

            return {
                key: float(value)
                for key, value in scores.items()
            }

        except Exception as e:

            return {
                "error": str(e)
            }

    # --------------------------------------------------
    # Policy Engine
    # --------------------------------------------------

    def evaluate_policy(
        self,
        categories,
        pii_entities
    ):

        category_ids = {
            c["id"]
            for c in categories
            if "id" in c
        }

        if category_ids & self.policy["BLOCK"]:
            return "BLOCK"

        if pii_entities:
            return "REDACT"

        if category_ids & self.policy["REVIEW"]:
            return "REVIEW"

        return "ALLOW"

    # --------------------------------------------------
    # Risk Score
    # --------------------------------------------------

    def calculate_risk_score(
        self,
        categories,
        toxicity
    ):

        category_score = max(
            [
                c.get("confidence", 0)
                for c in categories
            ],
            default=0
        )

        toxicity_score = max(
            [
                toxicity.get("toxicity", 0),
                toxicity.get("threat", 0),
                toxicity.get("identity_attack", 0),
                toxicity.get("insult", 0)
            ],
            default=0
        )

        return round(
            max(category_score, toxicity_score),
            4
        )

    # --------------------------------------------------
    # Main
    # --------------------------------------------------

    def analyze(self, prompt):

        start = perf_counter()

        pii_entities = []

        pii_results = self.detect_pii(prompt)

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

        categories = self.classify(prompt)

        toxicity = self.toxicity_scores(prompt)

        decision = self.evaluate_policy(
            categories,
            pii_entities
        )

        risk_score = self.calculate_risk_score(
            categories,
            toxicity
        )

        processing_time_ms = round(
            (perf_counter() - start) * 1000,
            2
        )

        response = {

            "decision": decision,

            "risk_score": risk_score,

            "original_prompt": prompt,

            "sanitized_prompt": sanitized_prompt,

            "categories": categories,

            "pii_entities": pii_entities,

            "specialist_scores": toxicity,

            "audit": {

                "event_id": str(
                    uuid.uuid4()
                ),

                "timestamp": datetime.utcnow().isoformat(),

                "engine_version": "2.0",

                "processing_time_ms":
                    processing_time_ms
            }
        }

        return response


# ------------------------------------------------------
# Global Singleton
# ------------------------------------------------------

engine = SafetyEngine()


# ------------------------------------------------------
# Runner
# ------------------------------------------------------

if __name__ == "__main__":

    while True:

        prompt = input(
            "\nEnter Prompt (q to quit): "
        )

        if prompt.lower() == "q":
            break

        result = engine.analyze(prompt)

        print("\n")
        print(json.dumps(
            result,
            indent=2
        ))