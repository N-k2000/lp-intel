"""DDQ assistant: retrieve approved answers for a new due-diligence question and draft a reply.

Pipeline:
  1. Retrieve: TF-IDF over each approved answer (question text weighted double, plus the answer).
     Two vectorizers are averaged: word 1-2 grams (meaning) and character 3-5 grams (robust to
     spelling variants like "cyber security" / "cybersecurity"). Common DDQ abbreviations are
     expanded first (OC, IC, FX, LP, NAV, key man). Cosine similarity, top 3 returned with scores.
  2. Gate: if the best score is below SIMILARITY_THRESHOLD, nothing in the library answers the
     question well enough, so it is flagged "Needs human answer" and no draft is written.
  3. Draft: with an API key, Claude writes the reply using ONLY the matched approved answers and must
     cite their IDs (e.g. [DDQ-014]); citations are checked against the retrieved IDs. Without a key
     (or if the AI reply cites answers it was not given) the draft is assembled from the top match.
     If the model judges that none of the matches answer the question, it is flagged for a human.
"""

import os
import re
from dataclasses import dataclass

import numpy as np

import pandas as pd
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel

from .briefs import DEFAULT_MODEL

# Calibrated on 20 paraphrased in-scope questions (lowest best-match 0.18) and 8 out-of-scope
# questions (7 of 8 at or below 0.15). TF-IDF matches words, not meaning, so the gate is a first
# filter; the drafting prompt also tells the model to name anything the approved answers don't cover.
SIMILARITY_THRESHOLD = 0.17
TOP_K = 3

# DDQ shorthand -> the words used in the library
_SYNONYMS = {r"\boc\b": "overcollateralization", r"\bic\b": "interest coverage", r"\bfx\b": "currency",
             r"\blps?\b": "investors", r"\bgp\b": "general partner", r"\bkey man\b": "key person",
             r"\bnav\b": "net asset value nav", r"\bcyber ?security\b": "cybersecurity"}
# Words that appear in almost every DDQ question and say nothing about the topic
_GENERIC = {"policy", "policies", "describe", "please", "provide", "explain", "fund", "fund's", "firm",
            "firm's", "process", "approach", "program", "does", "manager", "managers"}
_STOP_WORDS = sorted(ENGLISH_STOP_WORDS | _GENERIC)


def normalize(text: str) -> str:
    text = text.lower()
    for pattern, replacement in _SYNONYMS.items():
        text = re.sub(pattern, replacement, text)
    return text
CITATION_RE = re.compile(r"\[(DDQ-\d{3})\]")
NO_MATCH = "NO_RELEVANT_ANSWER"

SYSTEM_PROMPT = """You draft answers to investor due-diligence questionnaires (DDQs).
You are given a new DDQ question and a few previously APPROVED answers, each with an ID.

Rules:
- Use only facts stated in the approved answers. Do not add figures, names, policies or claims.
- If none of the approved answers address the question, reply with exactly NO_RELEVANT_ANSWER
  and nothing else.
- Cite every approved answer you rely on with its ID in square brackets, e.g. [DDQ-014],
  at the end of the sentence it supports. Cite at least one ID.
- If the approved answers cover the question only partly, answer the covered part and end with
  one sentence starting "Not covered by approved answers:" naming what is missing.
- Write in the first person plural ("we", "the fund"), in a formal, factual DDQ style.
- One to three short paragraphs, under 180 words. No headings, no preamble."""


class DDQIndex:
    """TF-IDF index over the approved answer library."""

    def __init__(self, library: pd.DataFrame):
        self.library = library.reset_index(drop=True)
        docs = (self.library["question"] + " " + self.library["question"] + " "
                + self.library["answer"]).map(normalize)
        self.vectorizers = [
            TfidfVectorizer(stop_words=_STOP_WORDS, ngram_range=(1, 2), sublinear_tf=True),
            TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True),
        ]
        self.matrices = [v.fit_transform(docs) for v in self.vectorizers]

    def similarity(self, question: str) -> np.ndarray:
        """Cosine similarity (0-1) of the question to every library entry."""
        q = normalize(question)
        return np.mean([linear_kernel(v.transform([q]), m).ravel()
                        for v, m in zip(self.vectorizers, self.matrices)], axis=0)

    def retrieve(self, question: str, k: int = TOP_K) -> pd.DataFrame:
        """Top-k approved answers with cosine similarity scores (0-1), best first."""
        cols = ["answer_id", "category", "question", "answer", "score"]
        if not question or not question.strip():
            return pd.DataFrame(columns=cols)
        scores = self.similarity(question)
        top = scores.argsort()[::-1][:k]
        out = self.library.iloc[top].copy()
        out["score"] = scores[top].round(3)
        return out[cols].reset_index(drop=True)


@dataclass
class DraftResult:
    status: str               # "drafted" or "needs_human"
    text: str                 # drafted answer, or the reason it needs a human
    cited: list[str]          # answer IDs the draft cites
    source: str               # "template", model name, or "-"
    best_score: float


def needs_human(matches: pd.DataFrame, threshold: float = SIMILARITY_THRESHOLD) -> bool:
    return matches.empty or float(matches["score"].max()) < threshold


def citations(text: str) -> list[str]:
    seen = []
    for c in CITATION_RE.findall(text):
        if c not in seen:
            seen.append(c)
    return seen


def check_citations(text: str, allowed: list[str]) -> list[str]:
    """Return the cited IDs; raise ValueError if none are cited or any is not an allowed match."""
    cited = citations(text)
    if not cited:
        raise ValueError("the draft does not cite any approved answer")
    unknown = [c for c in cited if c not in allowed]
    if unknown:
        raise ValueError(f"the draft cites answers that were not retrieved: {', '.join(unknown)}")
    return cited


def template_draft(matches: pd.DataFrame) -> str:
    top = matches.iloc[0]
    return f"{top['answer']} [{top['answer_id']}]"


def _llm_draft(question: str, usable: pd.DataFrame, api_key: str, model: str) -> tuple[str, str]:
    import anthropic

    approved = "\n\n".join(f"[{r.answer_id}] ({r.category}) Q: {r.question}\nA: {r.answer}"
                           for r in usable.itertuples())
    msg = anthropic.Anthropic(api_key=api_key).messages.create(
        model=model,
        max_tokens=800,
        system=[{"type": "text", "text": SYSTEM_PROMPT, "cache_control": {"type": "ephemeral"}}],
        messages=[{"role": "user",
                   "content": f"New DDQ question:\n{question.strip()}\n\nApproved answers:\n{approved}"}],
    )
    if msg.stop_reason == "max_tokens":
        raise ValueError("the AI draft was cut off")
    text = "".join(b.text for b in msg.content if b.type == "text").strip()
    return text, f"{model} ({msg.usage.input_tokens} in / {msg.usage.output_tokens} out tokens)"


def draft_answer(question: str, matches: pd.DataFrame, api_key: str | None = None,
                 model: str = DEFAULT_MODEL, threshold: float = SIMILARITY_THRESHOLD) -> DraftResult:
    """Draft a DDQ answer from retrieved approved answers, or flag it for a human."""
    best = float(matches["score"].max()) if not matches.empty else 0.0
    if needs_human(matches, threshold):
        return DraftResult("needs_human",
                           f"No approved answer is similar enough (best match {best:.2f}, threshold "
                           f"{threshold:.2f}). This question needs a human answer.", [], "-", best)

    usable = matches[matches["score"] >= threshold]   # only pass relevant answers to the model
    api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
    if api_key:
        try:
            text, source = _llm_draft(question, usable, api_key, model)
            if NO_MATCH in text or not citations(text):
                # The model read the matches and found none relevant: a keyword overlap, not an answer.
                return DraftResult("needs_human",
                                   f"The closest approved answers (best match {best:.2f}) do not actually "
                                   "address this question. This question needs a human answer.",
                                   [], source, best)
            cited = check_citations(text, list(usable["answer_id"]))
            return DraftResult("drafted", text, cited, source, best)
        except Exception as e:  # network/auth error, or a draft citing answers it was not given
            text = template_draft(usable)
            return DraftResult("drafted", text, citations(text),
                               f"template (AI draft rejected: {e})", best)
    text = template_draft(usable)
    return DraftResult("drafted", text, citations(text), "template (no API key set)", best)
