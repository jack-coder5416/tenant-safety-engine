from detoxify import Detoxify


class ToxicityClassifier:

    def __init__(self):

        self.model = Detoxify("original")

    def predict(self, text):

        try:

            scores = self.model.predict(text)

            return {
                key: float(value)
                for key, value in scores.items()
            }

        except Exception as e:

            return {
                "error": str(e)
            }