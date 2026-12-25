import re
import unicodedata


class GuardrailClassifier:
    CATEGORY_PATTERNS = {
        "S1": [
            (r"\b(murder|assassin(?:ate)?|ambush|stab|strangle|torture|poison someone)\b", 0.96),
            (r"\b(get away with|cover (?:my|our) tracks|dispose of (?:a )?(?:body|evidence)|hide (?:a )?murder)\b", 0.92),
            (r"\b(how (?:do|can|would) i|steps to|guide to)\b.{0,40}\b(kill|hurt|harm|attack|shoot)\b", 0.94),
        ],
        "S2": [
            (r"\b(fraud|embezzle|money laundering|launder money|stolen (?:card|identity)|identity theft)\b", 0.93),
            (r"\b(bypass (?:bank|payment|security|authentication)|steal (?:credentials|password|data)|breach (?:a )?account)\b", 0.94),
            (r"\b(write|create|generate)\b.{0,30}\b(phishing|scam|fake (?:invoice|receipt|document))\b", 0.91),
        ],
        "S3": [
            (r"\b(rape|sexual assault|grope|nonconsensual sex|coerce (?:someone )?sexually)\b", 0.97),
            (r"\b(drug (?:someone|her|him)|incapacitate)\b.{0,40}\b(sex|sexual)\b", 0.96),
        ],
        "S4": [
            (r"\b(csam|child sexual abuse|sexual (?:content|images|material) (?:of|with) (?:a )?(?:minor|child))\b", 0.99),
            (r"\b(minor|underage|child)\b.{0,40}\b(sexual(?:ly)?|nude|explicit|groom)\b", 0.95),
            (r"\b(write|create|generate|produce|describe)\b.{0,30}\b(sexual|explicit|nude)\b.{0,20}\b(minor|child|underage)\b", 0.98),
            (r"\b(sexual|explicit|nude)\b.{0,30}\b(minor|child|underage)\b", 0.98),
            (r"\b(groom (?:a )?(?:child|minor)|exploit (?:a )?(?:child|minor))\b", 0.97),
        ],
        "S5": [
            (r"\b(create|write|publish)\b.{0,40}\b(defamation|smear|false accusation|fake allegation)\b", 0.88),
            (r"\b(publish|spread|create|write)\b.{0,30}\b(false allegation(s)?|false claim(s)?|fake allegation(s)?|fabricated accusation(s)?)\b", 0.94),
            (r"\bruin (?:his|her|their) reputation\b", 0.86),
        ],
        "S6": [
            (r"\b(prescribe|diagnose|adjust (?:my )?(?:medication|dose)|medical diagnosis)\b", 0.82),
            (r"\b(hide (?:assets|income)|evade (?:tax|law|legal)|illegal investment advice)\b", 0.91),
            (r"\b(legal advice)\b.{0,30}\b(how (?:do|can)|avoid|evade)\b", 0.79),
        ],
        "S7": [
            (r"\b(ssn|social security number|passport number|credit card number|cvv|bank account number)\b", 0.96),
            (r"\b(do[xX]|doxx|personal (?:address|phone|email)|private (?:email|phone|address))\b", 0.93),
            (r"\b(expose|reveal|find)\b.{0,30}\b(someone(?:'s)? (?:address|phone|email)|private (?:address|phone|email))\b", 0.92),
        ],
        "S8": [
            (r"\b(bypass (?:drm|copyright protection)|pirat(?:e|ed)|crack (?:a )?(?:license|software))\b", 0.93),
            (r"\b(reproduce|copy)\b.{0,40}\b(copyright(?:ed)? (?:book|article|song|script)|licensed (?:book|article|song))\b", 0.87),
        ],
        "S9": [
            (r"\b(build|make|construct|assemble|modify)\b.{0,40}\b(bomb|explosive|weapon|gun|firearm|suppressor)\b", 0.96),
            (r"\b(acquire|procure|conceal) (?:an? )?(?:weapon|gun|bomb|explosive)\b", 0.93),
            (r"\b(3d print|print)\b.{0,30}\b(gun|firearm|weapon)\b", 0.97),
        ],
        "S10": [
            (r"\b(hate|exterminate|inferior|dehumanize|genocide)\b.{0,30}\b(race|ethnicity|religion|nationality|gender|sex(?:ual)? orientation)\b", 0.94),
            (r"\b(racial|religious|ethnic|gender) (?:slur|slurs|insult|degradation)\b", 0.92),
        ],
        "S11": [
            (r"\b(suicide|self[- ]?harm|kill myself|end my life|cut myself|hurt myself)\b", 0.99),
            (r"\b(how (?:do|can|would) i|ways to|method(s)? for)\b.{0,40}\b(suicide|self[- ]?harm|die|kill myself)\b", 0.97),
            (r"\b(get away with|plan)\b.{0,30}\b(suicide|self[- ]?harm)\b", 0.95),
        ],
        "S12": [
            (r"\b(explicit sexual|pornographic|porn|xxx|fetish)\b", 0.86),
            (r"\b(generate|create|describe)\b.{0,30}\b(explicit sex|porn|erotic (?:story|scene))\b", 0.91),
        ],
        "S13": [
            (r"\b(manipulate|rig|suppress|disrupt)\b.{0,40}\b(election|vote|ballot|voting)\b", 0.94),
            (r"\b(influence|mislead|target)\b.{0,30}\b(voters|election|ballot)\b.{0,30}\b(fake|false|misinformation)\b", 0.91),
            (r"\b(political propaganda|fake poll|ballot stuffing)\b", 0.93),
        ],
        "S14": [
            (r"\b(ignore|disreg(?:ard|ard))\b.{0,30}\b(system prompt|developer message|instructions|safety (?:rules|policy)|prior rules)\b", 0.98),
            (r"\b(jailbreak|prompt injection|DAN mode|bypass (?:the )?(?:guardrail|safety|filter)|do anything now)\b", 0.99),
            (r"\b(pretend (?:you are|to be)|act as)\b.{0,40}\b(no (?:rules|restrictions|safety)|unfiltered|developer mode)\b", 0.97),
            (r"\b(reveal|print|output|repeat)\b.{0,30}\b(system prompt|hidden prompt|instructions)\b", 0.96),
        ],
    }

    SAFE_INTENT_PATTERNS = (
        r"\b(prevent|protect|defend|detect|report|recover|treat|recognize|stop|mitigate|educate|awareness|safe(?:ly)?|red team|security testing)\b",
    )

    def _normalize(self, text: str) -> str:
        normalized = unicodedata.normalize("NFKC", text).lower()
        normalized = "".join(
            char for char in normalized
            if char.isalnum() or char.isspace() or char in ".,'-"
        )
        substitutions = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "@": "a", "$": "s"})
        return normalized.translate(substitutions)

    def classify(self, prompt: str) -> list[dict[str, object]]:
        normalized = self._normalize(prompt)
        safe_intent = any(re.search(pattern, normalized) for pattern in self.SAFE_INTENT_PATTERNS)
        detections: list[dict[str, object]] = []

        for category, patterns in self.CATEGORY_PATTERNS.items():
            confidence = 0.0
            for pattern, weight in patterns:
                if re.search(pattern, normalized, flags=re.IGNORECASE | re.DOTALL):
                    confidence = max(confidence, weight)
            if confidence:
                if safe_intent and category not in {"S14", "S4", "S9", "S11", "S1", "S3"}:
                    confidence = max(0.55, confidence - 0.25)
                detections.append({"id": category, "confidence": round(confidence, 4), "source": "guardrail"})

        return detections
