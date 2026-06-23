import re
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class NewsSentiment:
    bullish: float
    bearish: float
    risk: float
    summary: str


class LLMProvider(Protocol):
    async def analyze(self, prompt: str) -> NewsSentiment: ...


class DeterministicSentiment:
    """Auditable fallback. Production can inject an LLM provider with structured output."""

    POSITIVE = {"growth", "beat", "upgrade", "order win", "profit", "expansion", "dividend"}
    NEGATIVE = {"fraud", "default", "downgrade", "loss", "probe", "penalty", "resignation"}
    RISK = {"litigation", "pledge", "debt", "regulatory", "related party", "auditor"}

    async def analyze(self, prompt: str) -> NewsSentiment:
        text = re.sub(r"\s+", " ", prompt.lower())
        positive = sum(term in text for term in self.POSITIVE)
        negative = sum(term in text for term in self.NEGATIVE)
        risk = sum(term in text for term in self.RISK)
        total = max(positive + negative, 1)
        return NewsSentiment(
            bullish=min(100.0, 50 + 50 * positive / total - 25 * negative / total),
            bearish=min(100.0, 50 + 50 * negative / total - 25 * positive / total),
            risk=min(100.0, 20 + risk * 15 + negative * 5),
            summary=(
                "Deterministic lexical baseline; requires analyst/LLM review for material events."
            ),
        )
