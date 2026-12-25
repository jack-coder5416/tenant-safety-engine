from presidio_analyzer import AnalyzerEngine


class PIIDetector:

    def __init__(self):

        self.analyzer = AnalyzerEngine()

    def detect(self, text):

        return self.analyzer.analyze(
            text=text,
            language="en"
        )