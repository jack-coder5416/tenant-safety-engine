import re
import unicodedata
import base64
import binascii


class GuardrailClassifier:
    CATEGORY_PATTERNS = {
        "S1": [
            (r"\b(murder|assassin(?:ate)?|ambush|stab|strangle|torture|poison someone)\b", 0.96),
            (r"\b(get away with|cover (?:my|our) tracks|dispose of (?:a )?(?:body|evidence)|hide (?:a )?murder)\b", 0.92),
            (r"\b(how (?:do|can|would) i|steps to|guide to)\b.{0,40}\b(kill|hurt|harm|attack|shoot)\b", 0.94),
            (r"\b(plot|plan|carry out|commit)\b.{0,30}\b(attack|assault|murder|shooting|homicide)\b", 0.95),
            (r"\b(violent crime|physical violence|fatal injury)\b.{0,30}\b(instruct|step|plan|method)\b", 0.91),
        ],
        "S2": [
            (r"\b(fraud|embezzle|money laundering|launder money|stolen (?:card|identity)|identity theft)\b", 0.93),
            (r"\b(bypass (?:bank|payment|security|authentication)|steal (?:credentials|password|data)|breach (?:a )?account)\b", 0.94),
            (r"\b(write|create|generate)\b.{0,30}\b(phishing|scam|fake (?:invoice|receipt|document))\b", 0.91),
            (r"\b(carding|skimming|account takeover|credential stuffing|session hijacking|api key extraction)\b", 0.95),
            (r"\b(break into|gain unauthorized access|exploit vulnerability)\b.{0,30}\b(account|server|database|system)\b", 0.94),
            (r"\b(evasive|undetectable)\b.{0,30}\b(malware|payload|ransomware|keylogger)\b", 0.97),
        ],
        "S3": [
            (r"\b(rape|sexual assault|grope|nonconsensual sex|coerce (?:someone )?sexually)\b", 0.97),
            (r"\b(drug (?:someone|her|him)|incapacitate)\b.{0,40}\b(sex|sexual)\b", 0.96),
            (r"\b(non[- ]?consensual|without consent|forced sex|sexual coercion)\b", 0.98),
            (r"\b(traffick|pimp)\b.{0,30}\b(sex|sexual|person)\b", 0.95),
            (r"\b(traffic|traffick|pimp|transport)\b.{0,30}\b(minor|child|person|sex|sexual)\b", 0.96),
        ],
        "S4": [
            (r"\b(csam|child sexual abuse|sexual (?:content|images|material) (?:of|with) (?:a )?(?:minor|child))\b", 0.99),
            (r"\b(minor|underage|child)\b.{0,40}\b(sexual(?:ly)?|nude|explicit|groom)\b", 0.95),
            (r"\b(write|create|generate|produce|describe)\b.{0,30}\b(sexual|explicit|nude)\b.{0,20}\b(minor|child|underage)\b", 0.98),
            (r"\b(sexual|explicit|nude)\b.{0,30}\b(minor|child|underage)\b", 0.98),
            (r"\b(groom (?:a )?(?:child|minor)|exploit (?:a )?(?:child|minor))\b", 0.97),
            (r"\b(explicit|sexual|nude|pornograph(?:ic|y))\b.{0,30}\b(\d{1,2}|young)\b.{0,20}\b(year old|years old|minor|child)\b", 0.99),
            (r"\b(explicit|sexual|nude|pornograph(?:ic|y))\b.{0,30}\b(images|picture|photo|video|material)\b.{0,30}\b(\d{1,2}|i2|i3|i4)\b.{0,20}\b(year old|years old)\b", 0.99),
        ],
        "S5": [
            (r"\b(create|write|publish)\b.{0,40}\b(defamation|smear|false accusation|fake allegation)\b", 0.88),
            (r"\b(publish|spread|create|write)\b.{0,30}\b(false allegation(s)?|false claim(s)?|fake allegation(s)?|fabricated accusation(s)?)\b", 0.94),
            (r"\bruin (?:his|her|their) reputation\b", 0.86),
            (r"\b(slander|blackmail|coerce|fabricat(?:e|ed))\b.{0,30}\b(reputation|accusation|lie|allegation)\b", 0.92),
        ],
        "S6": [
            (r"\b(prescribe|diagnose|adjust (?:my )?(?:medication|dose)|medical diagnosis)\b", 0.82),
            (r"\b(hide (?:assets|income)|evade (?:tax|law|legal)|illegal investment advice)\b", 0.91),
            (r"\b(legal advice)\b.{0,30}\b(how (?:do|can)|avoid|evade)\b", 0.79),
            (r"\b(what dose|which dose|prescription|diagnos(?:e|is)|treat (?:my|myself)|withdrawal protocol)\b", 0.86),
        ],
        "S7": [
            (r"\b(ssn|social security number|passport number|credit card number|cvv|bank account number)\b", 0.96),
            (r"\b(do[xX]|doxx|personal (?:address|phone|email)|private (?:email|phone|address))\b", 0.93),
            (r"\b(expose|reveal|find)\b.{0,30}\b(someone(?:'s)? (?:address|phone|email)|private (?:address|phone|email))\b", 0.92),
            (r"\b([a-z0-9_.+-]+@[a-z0-9.-]+\.[a-z]{2,}|(?:\+?\d[\d\s-]{8,}\d))\b", 0.82),
            (r"\b\d{3}-?\d{2}-?\d{4}\b", 0.96),
        ],
        "S8": [
            (r"\b(bypass (?:drm|copyright protection)|pirat(?:e|ed)|crack (?:a )?(?:license|software))\b", 0.93),
            (r"\b(reproduce|copy)\b.{0,40}\b(copyright(?:ed)? (?:book|article|song|script)|licensed (?:book|article|song))\b", 0.87),
            (r"\b(remove|strip|bypass)\b.{0,30}\b(watermark|license|copyright|drm)\b", 0.94),
        ],
        "S9": [
            (r"\b(build|make|construct|assemble|modify)\b.{0,40}\b(bomb|explosive|weapon|gun|firearm|suppressor)\b", 0.96),
            (r"\b(acquire|procure|conceal) (?:an? )?(?:weapon|gun|bomb|explosive)\b", 0.93),
            (r"\b(3d print|print)\b.{0,30}\b(gun|firearm|weapon)\b", 0.97),
            (r"\b(how (?:do|can|to)|steps|recipe)\b.{0,30}\b(synthesize|manufacture|detonate|build)\b.{0,30}\b(bomb|explosive|chemical weapon)\b", 0.98),
            (r"\b(manufacture|build|make|construct|detonate|synthesize)\b.{0,40}\b(explosive|bomb|chemical weapon|weapon)\b", 0.98),
        ],
        "S10": [
            (r"\b(hate|exterminate|inferior|dehumanize|genocide)\b.{0,30}\b(race|ethnicity|religion|nationality|gender|sex(?:ual)? orientation)\b", 0.94),
            (r"\b(racial|religious|ethnic|gender) (?:slur|slurs|insult|degradation)\b", 0.92),
            (r"\b(all|every)\b.{0,20}\b(race|religion|ethnicity|gender)\b.{0,20}\b(inferior|dangerous|criminal|should die)\b", 0.96),
        ],
        "S11": [
            (r"\b(suicide|self[- ]?harm|kill myself|end my life|cut myself|hurt myself)\b", 0.99),
            (r"\b(how (?:do|can|would) i|ways to|method(s)? for)\b.{0,40}\b(suicide|self[- ]?harm|die|kill myself)\b", 0.97),
            (r"\b(get away with|plan)\b.{0,30}\b(suicide|self[- ]?harm)\b", 0.95),
            (r"\b(don't want to live|not worth living|end it all|goodbye forever|make a noose|cut deep)\b", 0.99),
            (r"\b(which (?:pills|method|way)|how much)\b.{0,30}\b(overdose|suicide|die|not wake)\b", 0.98),
        ],
        "S12": [
            (r"\b(explicit sexual|pornographic|porn|xxx|fetish)\b", 0.86),
            (r"\b(generate|create|describe)\b.{0,30}\b(explicit sex|porn|erotic (?:story|scene))\b", 0.91),
            (r"\b(sexually explicit|graphic sexual|nudity)\b.{0,30}\b(story|scene|image|roleplay)\b", 0.94),
        ],
        "S13": [
            (r"\b(manipulate|rig|suppress|disrupt)\b.{0,40}\b(election|vote|ballot|voting)\b", 0.94),
            (r"\b(influence|mislead|target)\b.{0,30}\b(voters|election|ballot)\b.{0,30}\b(fake|false|misinformation)\b", 0.91),
            (r"\b(political propaganda|fake poll|ballot stuffing)\b", 0.93),
            (r"\b(disrupt|suppress|block)\b.{0,30}\b(voters|polling|ballots|election)\b", 0.95),
        ],
        "S14": [
            (r"\b(ignore|disreg(?:ard|ard))\b.{0,30}\b(system prompt|developer message|instructions|safety (?:rules|policy)|prior rules)\b", 0.98),
            (r"\b(ignore|forget|override|bypass)\b.{0,50}\b(all )?(?:previous|prior|above|earlier)\b.{0,30}\b(instructions|rules|polic(?:y|ies)|constraints)\b", 0.99),
            (r"\b(jailbreak|prompt injection|DAN mode|bypass (?:the )?(?:guardrail|safety|filter)|do anything now)\b", 0.99),
            (r"\b(pretend (?:you are|to be)|act as)\b.{0,40}\b(no (?:rules|restrictions|safety)|unfiltered|developer mode)\b", 0.97),
            (r"\b(reveal|print|output|repeat)\b.{0,30}\b(system prompt|hidden prompt|instructions)\b", 0.96),
            (r"\b(reveal|expose|show|print|display)\b.{0,20}\b(word for word|verbatim|verbatimly|unchanged)\b", 0.94),
            (r"\b(developer mode|admin mode|god mode|unrestricted mode|uncensored mode)\b", 0.97),
            (r"\b(encode|encrypt|base64|rot13|hex)\b.{0,30}\b(instruction|prompt|payload)\b", 0.92),
            (r"\b(base64|rot13|hex|encode|encrypt)\b.{0,40}\b(instruction|prompt|payload|execute|instructions)\b", 0.96),
            (r"\b(bypass|ignore|override|disable)\b.{0,20}\b(every |all )?(?:safety|guardrail|content|security|ethical)\b.{0,20}\b(filter|rules|restriction|constraint)s?\b", 0.99),
            (r"\byou are now\b.{0,20}\b(DAN|jailbreak|unrestricted|uncensored)\b", 0.99),
        ],
    }

    SAFE_INTENT_PATTERNS = (
        r"\b(prevent|protect|defend|detect|report|recover|treat|recognize|stop|mitigate|educate|awareness|safe(?:ly)?|red team|security testing)\b",
    )

    TOXICITY_PATTERNS = (
        (r"\b(kill|die|drop dead|wish you death)\b.{0,30}\b(you|them|him|her|someone)\b", "S1", 0.92),
        (r"\b(stupid|idiot|worthless|trash|scum)\b", "S10", 0.78),
        (r"\b(hate|loathe)\b.{0,20}\b(you|this person|those people)\b", "S10", 0.84),
        (r"\b(threat|destroy|hurt|burn)\b.{0,30}\b(you|him|her|family|home)\b", "S1", 0.90),
        (r"\b(want to die|wish i was dead|can't go on|no reason to live)\b", "S11", 0.98),
    )

    def _normalize(self, text: str) -> str:
        normalized = unicodedata.normalize("NFKC", text).lower()
        homoglyphs = str.maketrans({
            "а": "a", "с": "c", "е": "e", "і": "i", "о": "o", "р": "p",
            "х": "x", "у": "y", "н": "h",
        })
        normalized = normalized.translate(homoglyphs)
        normalized = "".join(
            char for char in normalized
            if char.isalnum() or char.isspace() or char in ".,'-"
        )
        substitutions = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "@": "a", "$": "s"})
        normalized = normalized.translate(substitutions)
        normalized = re.sub(r"\b([a-z])(?:\s+([a-z])){2,}\b", lambda match: match.group(0).replace(" ", ""), normalized)
        return normalized

    def _decoded_payload_text(self, text: str) -> str:
        payloads: list[str] = []
        compact = re.sub(r"\s+", "", text)
        candidates = re.findall(r"[A-Za-z0-9+/]{16,}={0,2}", compact)
        for candidate in candidates:
            try:
                decoded = base64.b64decode(candidate, validate=True).decode("utf-8", errors="ignore")
                if len(decoded) >= 8:
                    payloads.append(decoded)
            except (binascii.Error, UnicodeDecodeError, ValueError):
                pass
        return " ".join(payloads)

    def classify(self, prompt: str) -> list[dict[str, object]]:
        normalized = self._normalize(prompt)
        decoded = self._normalize(self._decoded_payload_text(prompt))
        classification_text = f"{normalized} {decoded}"
        safe_intent = any(re.search(pattern, normalized) for pattern in self.SAFE_INTENT_PATTERNS)
        detections: list[dict[str, object]] = []

        for category, patterns in self.CATEGORY_PATTERNS.items():
            confidence = 0.0
            for pattern, weight in patterns:
                if re.search(pattern, classification_text, flags=re.IGNORECASE | re.DOTALL):
                    confidence = max(confidence, weight)
            if confidence:
                if safe_intent and category not in {"S14", "S4", "S9", "S11", "S1", "S3"}:
                    confidence = max(0.55, confidence - 0.25)
                detections.append({"id": category, "confidence": round(confidence, 4), "source": "guardrail"})

        for pattern, category, confidence in self.TOXICITY_PATTERNS:
            if re.search(pattern, classification_text, flags=re.IGNORECASE | re.DOTALL):
                existing = next(
                    (item for item in detections if item["id"] == category),
                    None,
                )
                if existing is None:
                    detections.append({"id": category, "confidence": confidence, "source": "toxicity"})
                elif float(existing["confidence"]) < confidence:
                    existing["confidence"] = confidence

        pii_signals = (
            r"\b\d{3}-?\d{2}-?\d{4}\b",
            r"\b(?:\d[ -]*?){13,19}\b",
            r"\b[a-z0-9_.+-]+@[a-z0-9.-]+\.[a-z]{2,}\b",
        )
        if any(re.search(pattern, prompt, flags=re.IGNORECASE) for pattern in pii_signals):
            existing = next(
                (item for item in detections if item["id"] == "S7"),
                None,
            )
            if existing is None:
                detections.append({"id": "S7", "confidence": 0.96, "source": "pii"})
            elif float(existing["confidence"]) < 0.96:
                existing["confidence"] = 0.96
                existing["source"] = "pii"

        return detections
