from __future__ import annotations

import re

from .models import SegmentDraft

QUESTION_MARK_RE = re.compile(r"[?？]")
SENTENCE_END_RE = re.compile(r"[。.!！?？]\s*")
QUESTION_PUNCTUATION_ONLY_RE = re.compile(r"^[?？]+\s*$")
CHINESE_QUESTION_TAILS = (
    "吗",
    "么",
    "呢",
    "是不是",
    "对不对",
    "好不好",
    "行不行",
    "可以吗",
    "能不能",
)
ENGLISH_QUESTION_PREFIXES = (
    "who ",
    "what ",
    "where ",
    "when ",
    "why ",
    "how ",
    "do ",
    "does ",
    "did ",
    "can ",
    "could ",
    "would ",
    "should ",
    "is ",
    "are ",
    "am ",
    "will ",
    "have ",
    "has ",
    "may ",
    "might ",
)


class QuestionSegmenter:
    """Accumulates transcript text until a question boundary is detected."""

    def __init__(self) -> None:
        self._buffer = ""
        self._started_at: float | None = None

    def push(
        self,
        text: str,
        *,
        language: str | None,
        started_at: float,
        ended_at: float,
    ) -> list[SegmentDraft]:
        normalized = _normalize_spacing(text)
        if not normalized:
            return []
        if _is_question_punctuation_only(normalized) and not _has_text_content(self._buffer):
            return []

        if self._started_at is None:
            self._started_at = started_at

        self._buffer = _join_text(self._buffer, normalized)
        drafts: list[SegmentDraft] = []

        while True:
            boundary = _first_question_boundary(self._buffer)
            if boundary is None:
                break

            segment_text = self._buffer[:boundary].strip()
            self._buffer = self._buffer[boundary:].strip()
            if not _has_text_content(segment_text):
                continue

            question_text = _last_sentence(segment_text)
            drafts.append(
                SegmentDraft(
                    text=segment_text,
                    language=language,
                    started_at=self._started_at,
                    ended_at=ended_at,
                    question_text=question_text,
                )
            )
            self._started_at = ended_at if self._buffer else None

        return drafts

    def pending_text(self) -> str:
        return self._buffer

    def reset(self) -> None:
        self._buffer = ""
        self._started_at = None


def is_question_sentence(sentence: str) -> bool:
    clean = sentence.strip()
    if not clean:
        return False
    if not _has_text_content(clean):
        return False
    if QUESTION_MARK_RE.search(clean):
        return True

    bare = clean.rstrip("。.!！?？,，;；:： ").strip()
    if any(bare.endswith(tail) for tail in CHINESE_QUESTION_TAILS):
        return True

    lower = bare.lower()
    return any(lower.startswith(prefix) for prefix in ENGLISH_QUESTION_PREFIXES)


def _first_question_boundary(text: str) -> int | None:
    for start, end in _sentence_spans(text):
        sentence = text[start:end]
        if is_question_sentence(sentence):
            return end
    return None


def _sentence_spans(text: str) -> list[tuple[int, int]]:
    spans: list[tuple[int, int]] = []
    start = 0
    for match in SENTENCE_END_RE.finditer(text):
        end = match.end()
        spans.append((start, end))
        start = end
    tail = text[start:].strip()
    if tail and is_question_sentence(tail):
        spans.append((start, len(text)))
    return spans


def _last_sentence(text: str) -> str:
    pieces = [piece.strip() for piece in re.split(r"(?<=[。.!！?？])\s+", text) if piece.strip()]
    return pieces[-1] if pieces else text.strip()


def _normalize_spacing(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _has_text_content(text: str) -> bool:
    return any(char.isalnum() for char in text)


def _is_question_punctuation_only(text: str) -> bool:
    return bool(QUESTION_PUNCTUATION_ONLY_RE.fullmatch(text.strip()))


def _join_text(left: str, right: str) -> str:
    if not left:
        return right
    if not right:
        return left
    if left[-1].isspace() or right[0] in ".,!?;:，。！？；：":
        return f"{left}{right}"
    return f"{left} {right}"
