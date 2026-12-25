class ResponseBuilder:

    @staticmethod
    def build(
        decision,
        risk_score,
        prompt,
        sanitized_prompt,
        categories,
        pii_entities,
        toxicity,
        audit
    ):

        return {

            "decision": decision,

            "risk_score": risk_score,

            "original_prompt": prompt,

            "sanitized_prompt": sanitized_prompt,

            "categories": categories,

            "pii_entities": pii_entities,

            "specialist_scores": toxicity,

            "audit": audit
        }