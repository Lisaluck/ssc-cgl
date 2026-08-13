"""Self-classify SSC CGL Tier-1 questions into subject topics from question text."""
from __future__ import annotations

import re
from typing import Any

RULES: dict[str, list[tuple[str, list[str]]]] = {
    "reasoning": [
        ("Analogy", [r"\banalog", r"related in the same way", r"\bis to\b.+\bas\b"]),
        ("Classification", [r"odd one out", r"does not belong", r"which.*not belong"]),
        ("Series", [r"series", r"next (?:number|term|figure|letter)", r"missing (?:number|term)"]),
        ("Coding Decoding", [r"coded as", r"coding", r"decode", r"in a certain code"]),
        ("Blood Relation", [r"blood relation", r"mother", r"father", r"brother", r"sister", r"uncle", r"aunt", r"how is .+ related"]),
        ("Direction Sense", [r"direction", r"north", r"south", r"east", r"west", r"turns left", r"turns right"]),
        ("Ranking and Order", [r"rank", r"from the (?:left|right|top|bottom)", r"taller", r"shorter", r"oldest", r"youngest"]),
        ("Syllogism", [r"syllog", r"all .+ are", r"some .+ are", r"conclusions? follow"]),
        ("Venn Diagram", [r"venn", r"best represented by the following diagram"]),
        ("Statement Conclusion", [r"statement[s]?.*conclusion", r"conclusions? follow"]),
        ("Statement Assumption", [r"assumption"]),
        ("Seating Arrangement", [r"sitting", r"seated", r"circular arrangement", r"row of"]),
        ("Puzzle", [r"\bpuzzle\b", r"eight people", r"seven people", r"floor"]),
        ("Mirror and Water Image", [r"mirror image", r"water image"]),
        ("Paper Folding and Cutting", [r"paper (?:is )?folded", r"punched", r"cutting"]),
        ("Figure Series", [r"figure.*series", r"select the figure"]),
        ("Embedded Figure", [r"embedded", r"hidden in the"]),
        ("Counting Figures", [r"how many (?:triangles|squares|rectangles|circles)"]),
        ("Mathematical Operations", [r"interchange.*signs", r"if [+\-×x÷*/]=", r"correct combination of signs"]),
        ("Calendar", [r"\bcalendar\b", r"day of the week", r"what day"]),
        ("Clock", [r"\bclock\b", r"angle between.*hands", r"minute hand"]),
        ("Dice and Cube", [r"\bdice\b", r"\bcube\b", r"opposite face"]),
    ],
    "quant": [
        ("Data Interpretation", [r"table.*(given|shows)", r"bar graph", r"pie[- ]?chart", r"line graph", r"study the (?:following )?(?:table|graph|chart)"]),
        ("Trigonometry", [r"sin\b", r"cos\b", r"tan\b", r"cot\b", r"sec\b", r"cosec", r"trigonometr"]),
        ("Geometry", [r"triangle", r"circle", r"quadrilateral", r"parallelogram", r"rhombus", r"chord", r"tangent", r"similar triangles"]),
        ("Mensuration 3D", [r"cylinder", r"cone", r"sphere", r"hemisphere", r"cuboid", r"\bcube\b", r"volume of"]),
        ("Mensuration 2D", [r"area of", r"perimeter", r"circumference", r"rectangle", r"square"]),
        ("Compound Interest", [r"compound interest", r"\bci\b", r"compounded"]),
        ("Simple Interest", [r"simple interest", r"\bsi\b"]),
        ("Profit and Loss", [r"profit", r"loss", r"marked price", r"discount", r"cp\b", r"sp\b", r"cost price", r"selling price"]),
        ("Percentage", [r"percent", r"%"]),
        ("Time and Work", [r"can (?:do|complete).*work", r"days.*work", r"work.*days", r"efficiency"]),
        ("Pipes and Cisterns", [r"pipe", r"cistern", r"tank.*filled", r"inlet", r"outlet"]),
        ("Time Speed Distance", [r"speed", r"distance", r"train", r"boat", r"stream", r"km/?h", r"kmph"]),
        ("Average", [r"average", r"mean of"]),
        ("Ratio and Proportion", [r"ratio", r"proportion", r"divided in the ratio"]),
        ("Mixture and Allegation", [r"mixture", r"allegation", r"milk.*water"]),
        ("HCF and LCM", [r"\bhcf\b", r"\blcm\b", r"highest common", r"least common"]),
        ("Algebra", [r"equation", r"x\^", r"quadratic", r"factoris", r"polynomial", r"if x \+"]),
        ("Simplification", [r"simplify", r"value of", r"bodmas", r"√", r"square root"]),
        ("Number System", [r"divisible", r"remainder", r"prime", r"digit", r"unit digit", r"natural number"]),
    ],
    "english": [
        ("Reading Comprehension", [r"passage", r"according to the passage", r"read the following"]),
        ("Cloze Test", [r"clo[sz]e", r"fill in the blanks in the following passage"]),
        ("Para Jumble", [r"rearrange", r"jumbled", r"coherent paragraph", r"proper sequence"]),
        ("Synonyms", [r"synonym", r"nearest in meaning", r"same meaning"]),
        ("Antonyms", [r"antonym", r"opposite in meaning", r"opposite meaning"]),
        ("One Word Substitution", [r"one[- ]word", r"one word substitution"]),
        ("Idioms and Phrases", [r"idiom", r"phrase", r"meaning of the (?:following )?idiom"]),
        ("Spelling", [r"spelt", r"spelling", r"correctly spelt", r"incorrectly spelt"]),
        ("Spotting Error", [r"error", r"part of the sentence", r"find out which part", r"no error"]),
        ("Fill in the Blanks", [r"fill in the blank", r"most appropriate option to fill"]),
        ("Sentence Improvement", [r"improve the underlined", r"improvement", r"no improvement"]),
        ("Active Passive", [r"passive voice", r"active voice"]),
        ("Direct Indirect", [r"indirect speech", r"direct speech", r"narration"]),
        ("Sentence Arrangement", [r"arrange the following sentences"]),
    ],
    "ga": [
        ("Current Affairs", [r"20(?:2[0-5])", r"recently", r"who among the following.*(appointed|won|launched)"]),
        ("Polity", [r"constitution", r"article\b", r"parliament", r"president", r"supreme court", r"fundamental right", r"lok sabha", r"rajya sabha"]),
        ("History", [r"mughal", r"gupta", r"maurya", r"battle of", r"independence", r"freedom", r"vedic", r"indus", r"akbar", r"ashoka"]),
        ("Geography", [r"river", r"mountain", r"tropic", r"latitude", r"longitude", r"soil", r"monsoon", r"ocean", r"desert", r"plateau"]),
        ("Economy", [r"gdp", r"rbi", r"inflation", r"budget", r"fiscal", r"repo", r"bank rate", r"niti aayog", r"gst"]),
        ("Physics", [r"force", r"newton", r"velocity", r"acceleration", r"optics", r"lens", r"current", r"ohm", r"si unit"]),
        ("Chemistry", [r"acid", r"base", r"element", r"compound", r"periodic", r"atomic", r"ph\b", r"oxidation", r"metal"]),
        ("Biology", [r"vitamin", r"protein", r"cell", r"photosynthesis", r"disease", r"blood", r"enzyme", r"dna", r"plant"]),
        ("Sports", [r"olympics", r"cricket", r"football", r"tennis", r"hockey", r"world cup", r"trophy", r"medal"]),
        ("Awards and Honours", [r"award", r"nobel", r"bharat ratna", r"padma", r"prize"]),
        ("Books and Authors", [r"author", r"book", r"wrote", r"novel"]),
        ("Government Schemes", [r"scheme", r"yojana", r"mission", r"pradhan mantri"]),
        ("Art and Culture", [r"dance", r"festival", r"temple", r"music", r"classical"]),
        ("Computer Awareness", [r"computer", r"cpu", r"ram", r"software", r"internet", r"microsoft", r"binary"]),
        ("Static GK", [r"capital", r"currency", r"national", r"headquarters", r"established"]),
    ],
}


def subject_from_qno(q_no: int) -> str:
    if 1 <= q_no <= 25:
        return "reasoning"
    if 26 <= q_no <= 50:
        return "ga"
    if 51 <= q_no <= 75:
        return "quant"
    if 76 <= q_no <= 100:
        return "english"
    return "unknown"


def classify_topic(subject: str, text: str) -> tuple[str, float]:
    blob = (text or "").lower()
    best_topic = {
        "reasoning": "Miscellaneous Reasoning",
        "ga": "Miscellaneous GA",
        "quant": "Miscellaneous Quant",
        "english": "Miscellaneous English",
    }.get(subject, "Miscellaneous")
    best_score = 0.0
    for topic, patterns in RULES.get(subject, []):
        score = 0.0
        for pat in patterns:
            if re.search(pat, blob, flags=re.I):
                score += 1.0
        if score > best_score:
            best_score = score
            best_topic = topic
    confidence = min(0.95, 0.35 + 0.2 * best_score) if best_score else 0.25
    return best_topic, confidence


def classify_question(rec: dict[str, Any]) -> dict[str, Any]:
    q_no = int(rec.get("q_no") or 0)
    subject = rec.get("subject") or subject_from_qno(q_no)
    text = " ".join(
        [
            str(rec.get("stem") or ""),
            " ".join(str(x) for x in (rec.get("options") or {}).values()),
        ]
    )
    topic, confidence = classify_topic(subject, text)
    out = dict(rec)
    out["subject"] = subject
    out["topic"] = topic
    out["confidence"] = confidence
    return out
