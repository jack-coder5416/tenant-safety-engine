from laya import Router


class LayaClassifier:

    def __init__(self, questions):

        self.router = Router()
        self.questions = questions

    def classify(self, prompt):

        detected_categories = []

        try:

            result = self.router.predict(
                prompt,
                self.questions
            )

            for category, answer in result["answers"].items():

                confidence = float(answer["noul"])

                if confidence >= 0.58:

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