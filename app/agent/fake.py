"""A deterministic stand-in for the real model.

Two modes:
- scripted: pass `responses=[...]` and each call returns the next string (tests use this to
  simulate invalid JSON, hallucinated lines, outages...).
- heuristic (default): a small rule-based reviewer that reads the numbered code from the prompt
  and flags well-known patterns. It lets the whole service run offline and doubles as the
  baseline the real model is compared against in eval/.
"""

import json
import re
from collections.abc import Callable
from dataclasses import dataclass

from app.agent.llm import LLMUnavailableError

_LINE_RE = re.compile(r"^\s*(\d+) ([ +]) \| (.*)$")
_LANG_RE = re.compile(r"^Language: (\S+)", re.MULTILINE)

_SQL = re.compile(
    r"""(?i)["'`].*\b(select\s.+\sfrom|insert\s+into|update\s+\w+\s+set|delete\s+from)\b"""
)
_SQL_INTERP = re.compile(r"""(\bf["']|["'`]\s*\+|\+\s*["'`]|["']\s*%\s*[\w(]|\.format\(|\$\{)""")


@dataclass(frozen=True)
class Rule:
    name: str
    matches: Callable[[str, str], bool]  # (line_text, language) -> bool
    severity: str
    category: str
    message: str
    suggestion: str


def _rx(pattern: str, languages: tuple[str, ...] | None = None) -> Callable[[str, str], bool]:
    compiled = re.compile(pattern)
    return lambda text, lang: (
        (languages is None or lang in languages) and bool(compiled.search(text))
    )


RULES: list[Rule] = [
    Rule(
        "sql-injection",
        lambda text, _: bool(_SQL.search(text) and _SQL_INTERP.search(text)),
        "critical",
        "security",
        "SQL is built from string interpolation, which allows SQL injection.",
        "Use a parameterized query and pass values separately.",
    ),
    Rule(
        "eval",
        _rx(r"(?<![\w.])(eval|exec)\s*\("),
        "critical",
        "security",
        "eval/exec runs arbitrary code; with any user input this is remote code execution.",
        "Parse the input explicitly (e.g. json.loads / ast.literal_eval) instead.",
    ),
    Rule(
        "hardcoded-secret",
        _rx(
            r"""(?i)\b\w*(password|passwd|secret|api_?key|token|access_?key)\w*\s*[:=]\s*["'][^"'\s]{6,}["']"""
        ),
        "critical",
        "security",
        "A secret is hard-coded in source code and will leak through version control.",
        "Load it from an environment variable or a secret manager.",
    ),
    Rule(
        "command-injection",
        _rx(
            r"shell\s*=\s*True|\bos\.system\(|Runtime\.getRuntime\(\)\.exec\(|child_process\.exec\("
        ),
        "major",
        "security",
        "A shell command is run with possibly untrusted input (command injection risk).",
        "Pass an argument list without a shell, and validate inputs.",
    ),
    Rule(
        "unsafe-deserialization",
        _rx(r"\bpickle\.loads?\(|\byaml\.load\((?!.*Loader)"),
        "critical",
        "security",
        "Deserializing untrusted data with pickle/yaml.load can execute arbitrary code.",
        "Use json, or yaml.safe_load.",
    ),
    Rule(
        "weak-hash",
        _rx(r"(?i)\b(md5|sha1)\b"),
        "major",
        "security",
        "MD5/SHA-1 are broken for security purposes such as password hashing.",
        "Use bcrypt/argon2 for passwords, or SHA-256 for integrity checks.",
    ),
    Rule(
        "tls-verify-off",
        _rx(r"verify\s*=\s*False"),
        "major",
        "security",
        "TLS certificate verification is disabled, allowing man-in-the-middle attacks.",
        "Remove verify=False and fix the certificate chain instead.",
    ),
    Rule(
        "mutable-default",
        _rx(r"def\s+\w+\(.*=\s*(\[\]|\{\}|set\(\))", ("python",)),
        "major",
        "bug",
        "Mutable default argument is shared between calls, so state leaks across calls.",
        "Default to None and create the list/dict inside the function.",
    ),
    Rule(
        "off-by-one",
        _rx(r"range\(\s*len\([^)]*\)\s*\+\s*1\s*\)|<=\s*\w+\.(length|size\(\))|<=\s*len\("),
        "major",
        "bug",
        "Loop bound includes the length itself, which reads one element past the end.",
        "Use < instead of <= (or range(len(x))).",
    ),
    Rule(
        "unclosed-file",
        _rx(r"^\s*\w+\s*=\s*open\(", ("python",)),
        "major",
        "bug",
        "File is opened without a context manager and may never be closed.",
        "Use `with open(...) as f:`.",
    ),
    Rule(
        "unclosed-stream",
        _rx(
            r"^(?!.*\btry\s*\().*=\s*new\s+(FileInputStream|FileOutputStream|FileReader|"
            r"BufferedReader|FileWriter|Scanner)\(",
            ("java",),
        ),
        "major",
        "bug",
        "Stream is opened outside try-with-resources and leaks if an exception is thrown.",
        "Open it in a try-with-resources block.",
    ),
    Rule(
        "bare-except",
        _rx(r"^\s*except\s*:|catch\s*\([^)]*\)\s*\{\s*\}"),
        "minor",
        "maintainability",
        "Exceptions are swallowed silently, hiding real failures.",
        "Catch specific exceptions and log or re-raise them.",
    ),
    Rule(
        "loose-equality",
        _rx(r"[^=!<>]==[^=]", ("javascript", "typescript")),
        "minor",
        "bug",
        "== performs type coercion and can give surprising results.",
        "Use === instead.",
    ),
    Rule(
        "find-without-check",
        _rx(r"\.find\([^)]*\)\.\w+", ("javascript", "typescript")),
        "major",
        "bug",
        "Array.find can return undefined; accessing a property on it will throw.",
        "Check the result before using it.",
    ),
    Rule(
        "none-comparison",
        _rx(r"[=!]=\s*None\b", ("python",)),
        "minor",
        "style",
        "Comparison to None should use `is` / `is not`.",
        "Write `x is None`.",
    ),
]


def heuristic_review(prompt: str) -> dict:
    language_match = _LANG_RE.search(prompt)
    language = language_match.group(1) if language_match else "unknown"
    findings = []
    for raw in prompt.splitlines():
        match = _LINE_RE.match(raw)
        if not match:
            continue
        number, text = int(match.group(1)), match.group(3)
        for rule in RULES:
            if rule.matches(text, language):
                findings.append(
                    {
                        "line_start": number,
                        "line_end": number,
                        "severity": rule.severity,
                        "category": rule.category,
                        "message": rule.message,
                        "suggestion": rule.suggestion,
                    }
                )
    if findings:
        summary = "The rule-based reviewer matched known risky patterns; see each finding."
    else:
        summary = "Rule-based review found no known risky patterns."
    return {"summary": summary, "findings": findings}


class FakeReviewLLM:
    def __init__(
        self,
        responses: list[str] | None = None,
        fail: bool = False,
        model_name: str = "fake-heuristic-v1",
    ):
        self.model_name = model_name
        self._responses = list(responses) if responses is not None else None
        self._fail = fail
        self.calls: list[tuple[str, str]] = []

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        self.calls.append((system_prompt, user_prompt))
        if self._fail:
            raise LLMUnavailableError("fake provider is down")
        if self._responses is not None:
            if not self._responses:
                raise AssertionError("FakeReviewLLM ran out of scripted responses")
            return self._responses.pop(0)
        return json.dumps(heuristic_review(user_prompt))
