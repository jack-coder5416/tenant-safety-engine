from presidio_anonymizer import AnonymizerEngine


class PIIAnonymizer:

    def __init__(self):

        self.anonymizer = AnonymizerEngine()

    def anonymize(
        self,
        text,
        pii_results
    ):

        if not pii_results:
            return text

        result = self.anonymizer.anonymize(
            text=text,
            analyzer_results=pii_results
        )

        return result.text