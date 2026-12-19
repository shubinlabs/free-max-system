"""Local, deterministic task router. No network access and no API credentials."""
from dataclasses import dataclass, asdict
from typing import List
import re
import unicodedata

@dataclass
class Route:
    category: str
    primary: str
    fallback: str
    workflow: List[str]
    verification: str

RULES = [
    ("coding", ["code", "python", "javascript", "typescript", "debug", "bug", "github", "программ", "код", "ошибк", "репозитор"]),
    ("research", ["research", "deep research", "sources", "citation", "literature", "исслед", "источник", "литератур", "ссылк", "сравни"]),
    ("documents", ["pdf", "document", "docx", "xlsx", "csv", "spreadsheet", "таблиц", "документ", "файл", "эксель"]),
    ("learning", ["learn", "study", "explain", "course", "учить", "обуч", "объясни", "курс", "разобраться"]),
    ("image", ["image", "picture", "photo", "illustration", "изображен", "картин", "фото", "иллюстрац"]),
]

ROUTES = {
    "coding": Route("coding", "ChatGPT Free + GitHub", "Gemini Free / Claude Free + local Python", [
        "Ask ChatGPT to inspect the task and propose a minimal change.",
        "Use GitHub for version control; run tests locally before accepting changes.",
        "Ask a second model to review risky logic or edge cases."
    ], "Run tests; inspect the diff; never execute unreviewed code or expose secrets."),
    "research": Route("research", "ChatGPT Search / Deep Research", "Perplexity Standard; Gemini Notebook for supplied sources", [
        "Define the research question and date range.",
        "Collect primary sources and record publication dates.",
        "Synthesize claims with citations; separate facts, inference, and uncertainty."
    ], "Open the cited sources; verify key claims against primary documents and note conflicts."),
    "documents": Route("documents", "ChatGPT file analysis", "Gemini Notebook for source-grounded reading; local Python for structured data", [
        "Upload only non-sensitive files or use local processing.",
        "Ask for extracted facts with page/sheet/row references.",
        "Export the result and compare it with the source file."
    ], "Check totals, formulas, units, missing rows, and source references."),
    "learning": Route("learning", "ChatGPT Free / Study mode if available", "Claude Free or Gemini Free", [
        "Ask for a short diagnostic of current knowledge.",
        "Learn one concept at a time with worked examples.",
        "Solve a fresh problem without looking at the explanation."
    ], "Use retrieval practice: explain the concept from memory and solve an unseen example."),
    "image": Route("image", "ChatGPT image generation / image understanding", "Gemini Free", [
        "Specify subject, purpose, composition, style, and required text.",
        "Generate one draft and critique it against the brief.",
        "Iterate only on concrete defects."
    ], "Check visual accuracy, typography, composition, and usage rights of any reference assets."),
    "general": Route("general", "ChatGPT Free", "Gemini Free / Claude Free", [
        "State the goal, constraints, and desired output.",
        "Ask for a concise first answer and explicit assumptions.",
        "Use a second model when the decision is consequential or uncertain."
    ], "Check factual claims, assumptions, and whether the output actually meets the request.")
}

def _normalize(text: str) -> str:
    """Normalize text for robust Russian/English intent matching."""
    text = unicodedata.normalize("NFKC", text).lower().replace("ё", "е")
    return re.sub(r"\s+", " ", text).strip()

# Intent rules run before keyword scoring. They prevent the word "Python" or
# "программирование" from turning a learning request into a coding request.
LEARNING_INTENT_PATTERNS = (
    r"\bсоставь\s+(?:мне\s+)?(?:программу|план|курс)\s+(?:изучения|обучения|освоения)",
    r"\b(?:план|программа|курс)\s+(?:изучения|обучения|освоения)",
    r"\b(?:научи|обучи)\b",
    r"\b(?:изучи|изучать|изучения|обучаться|обучение|освоить|осваивать)\b",
    r"\b(?:помоги|помогите)\s+(?:мне\s+)?(?:разобраться|научиться|выучить)",
    r"\b(?:объясни|объясните)\b",
    r"\b(?:учебн(?:ый|ую|ое)|обучающ(?:ий|ую|ее))\b",
    r"\b(?:learn|study|teach me|learning plan|study plan|tutorial|course)\b",
)

CODING_INTENT_PATTERNS = (
    r"\b(?:напиши|создай|разработай|реализуй|сгенерируй)\s+(?:мне\s+)?(?:код|скрипт|приложение|программу|функцию|класс|модуль|api)",
    r"\b(?:исправь|отладь|оптимизируй|рефакторинг|запусти)\b",
    r"\b(?:write|build|develop|implement|debug|fix|refactor)\b",
    r"\b(?:rest\s+api|скрипт|исходный код|программный код)\b",
)

def classify(task: str) -> str:
    text = _normalize(task)
    if any(re.search(pattern, text) for pattern in LEARNING_INTENT_PATTERNS):
        return "learning"
    if any(re.search(pattern, text) for pattern in CODING_INTENT_PATTERNS):
        return "coding"
    scores = {}
    for category, terms in RULES:
        scores[category] = sum(1 for term in terms if term in text)
    if scores.get("learning", 0) and scores.get("learning", 0) >= scores.get("coding", 0):
        return "learning"
    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else "general"

def route_task(task: str) -> Route:
    if not task or not task.strip():
        raise ValueError("Task description must not be empty.")
    return ROUTES[classify(task)]

def route_as_dict(task: str):
    return asdict(route_task(task))
