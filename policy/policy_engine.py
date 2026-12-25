class PolicyEngine:

    def __init__(self, policy):

        self.policy = policy

    def evaluate(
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