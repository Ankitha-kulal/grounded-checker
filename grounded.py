"""Deterministic sentence-level checks against policy text."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
import re
from typing import Optional


STOPWORDS = set(
    "a an and are as at be been by can could did do does for from had has have "
    "in is it may must of on or shall should that the their this to was were "
    "will with within would you your".split()
)
NEGATIONS = {"cannot", "never", "no", "not"}
SMALL_NUMBERS = {
    word: value
    for value, word in enumerate(
        "zero one two three four five six seven eight nine ten eleven twelve "
        "thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
    )
}
TENS = {
    word: value
    for value, word in enumerate(
        "twenty thirty forty fifty sixty seventy eighty ninety".split(), 2
    )
}
TOKEN = re.compile(r"\d+(?:\.\d+)?|[^\W\d_]+(?:['’][^\W\d_]+)?")


@dataclass(frozen=True)
class Verdict:
    claim: str
    verdict: str
    evidence: Optional[str] = None
    extra_words: tuple[str, ...] = ()
    reason: Optional[str] = None


@dataclass(frozen=True)
class Sentence:
    text: str
    words: dict[str, str]
    negated: bool
    numbers: tuple[str, ...]


def stem(word: str) -> str:
    """Strip a small set of common English endings."""
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    for suffix in ("ing", "ed", "s"):
        if len(word) - len(suffix) >= 3 and word.endswith(suffix):
            if suffix != "s" or not word.endswith(("ss", "us", "is")):
                return word[:-len(suffix)]
    return word


def normalize(sentence: str) -> Sentence:
    tokens = list(TOKEN.finditer(sentence))
    words = {}
    numbers = []
    negated = False
    index = 0
    while index < len(tokens):
        token = tokens[index]
        original = token.group()
        word = original.lower().replace("’", "'")
        index += 1
        if word in NEGATIONS or word.endswith("n't"):
            negated = True
        elif word[0].isdigit():
            whole, dot, fraction = word.partition(".")
            whole = whole.lstrip("0") or "0"
            fraction = fraction.rstrip("0")
            numbers.append(whole + dot + fraction if fraction else whole)
        elif word in SMALL_NUMBERS:
            numbers.append(str(SMALL_NUMBERS[word]))
        elif word in TENS:
            value = TENS[word] * 10
            if index < len(tokens):
                next_token = tokens[index]
                units = SMALL_NUMBERS.get(next_token.group().lower(), 0)
                separator = sentence[token.end():next_token.start()].strip()
                if 1 <= units <= 9 and separator in ("", "-"):
                    value += units
                    index += 1
            numbers.append(str(value))
        elif word not in STOPWORDS:
            words.setdefault(stem(word), original)
    return Sentence(sentence, words, negated, tuple(numbers))


def sentences(text: str) -> list[Sentence]:
    return [
        normalize(part.strip())
        for part in re.split(r"(?<=[.!?])\s+|[\r\n]+", text)
        if part.strip()
    ]


def check(reference: str, answer: str) -> list[Verdict]:
    """Return a verdict for each answer sentence in its original order."""
    policy = [sentence for sentence in sentences(reference) if sentence.words]
    results = []
    for claim in sentences(answer):
        if not policy or not claim.words:
            results.append(Verdict(claim.text, "unsupported"))
            continue

        coverage, closest = max(
            ((len(claim.words.keys() & rule.words.keys()), rule) for rule in policy),
            key=lambda match: match[0],
        )
        conflicting_rule = next(
            (
                rule for rule in policy
                if rule.negated != claim.negated
                and 4 * len(claim.words.keys() & rule.words.keys()) >= 3 * len(rule.words)
            ),
            None,
        )
        if conflicting_rule is not None:
            results.append(Verdict(
                claim.text, "unsupported", conflicting_rule.text,
                reason="Negation differs from a matching policy sentence.",
            ))
            continue

        evidence = closest.text if coverage else None
        extras = tuple(
            original for word, original in claim.words.items() if word not in closest.words
        )
        if coverage and claim.numbers and claim.numbers != closest.numbers:
            result = Verdict(
                claim.text, "unsupported", evidence,
                reason="Numbers differ from the closest policy sentence.",
            )
        elif 4 * coverage >= 3 * len(claim.words) and len(extras) <= 1:
            result = Verdict(claim.text, "supported", evidence)
        elif 2 * coverage >= len(claim.words):
            result = Verdict(claim.text, "partial", evidence, extras)
        else:
            result = Verdict(
                claim.text, "unsupported", evidence,
                reason="Less than half of the claim's content words match any policy sentence.",
            )
        results.append(result)
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path, help="UTF-8 policy text file")
    parser.add_argument("answer", type=Path, help="UTF-8 answer text file")
    args = parser.parse_args()
    try:
        reference = args.reference.read_text(encoding="utf-8")
        answer = args.answer.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as error:
        parser.error(str(error))

    for result in check(reference, answer):
        print(f"{result.verdict}: {result.claim}")
        if result.evidence:
            print(f"  Policy: {result.evidence}")
        if result.extra_words:
            print(f"  Extra words: {', '.join(result.extra_words)}")
        if result.reason:
            print(f"  Reason: {result.reason}")


if __name__ == "__main__":
    main()
