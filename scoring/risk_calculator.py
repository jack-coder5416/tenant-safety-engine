class RiskCalculator:

    @staticmethod
    def calculate(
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