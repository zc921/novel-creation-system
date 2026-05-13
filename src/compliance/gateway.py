import re
from pathlib import Path
from typing import Any

from src.config import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)


class ComplianceGateway:
    def __init__(self) -> None:
        self._sensitive_words: set[str] = set()
        self._loaded = False

    def _ensure_loaded(self) -> None:
        if self._loaded:
            return
        words_file = Path(settings.compliance_sensitive_words_file)
        if words_file.exists():
            try:
                content = words_file.read_text(encoding="utf-8")
                for line in content.strip().split("\n"):
                    word = line.strip()
                    if word and not word.startswith("#"):
                        self._sensitive_words.add(word)
                logger.info("sensitive_words_loaded", count=len(self._sensitive_words))
            except Exception as e:
                logger.error("sensitive_words_load_failed", error=str(e))
        self._loaded = True

    def quick_scan(self, content: str) -> dict[str, Any]:
        if not settings.compliance_enabled:
            return {"passed": True, "risk_level": "safe", "violations": []}

        self._ensure_loaded()
        violations: list[dict[str, Any]] = []

        content_lower = content.lower()
        for word in self._sensitive_words:
            if word.lower() in content_lower:
                violations.append({
                    "type": "sensitive_word",
                    "severity": "P1",
                    "word": word,
                    "action": "block",
                })

        if violations:
            logger.warning("compliance_quick_scan_violations", count=len(violations))
            return {
                "passed": False,
                "risk_level": "high",
                "violations": violations,
            }

        return {"passed": True, "risk_level": "safe", "violations": []}

    def check_content_length(self, content: str, min_len: int = 0, max_len: int = 0) -> dict[str, Any]:
        char_count = len(content)
        issues = []
        if min_len and char_count < min_len:
            issues.append(f"内容过短({char_count}字)，最少需要{min_len}字")
        if max_len and char_count > max_len:
            issues.append(f"内容过长({char_count}字)，最多允许{max_len}字")
        return {"passed": len(issues) == 0, "issues": issues, "char_count": char_count}

    def check_forbidden_patterns(self, content: str) -> dict[str, Any]:
        forbidden_patterns = [
            (r"色情|淫秽|裸体|性交", "色情低俗内容"),
            (r"血腥|虐杀|肢解|酷刑", "暴力血腥内容"),
            (r"习近平|毛泽东|共产党|六四|天安门", "政治敏感内容"),
        ]
        violations = []
        for pattern, desc in forbidden_patterns:
            if re.search(pattern, content, re.IGNORECASE):
                violations.append({"type": "forbidden_pattern", "description": desc, "severity": "P0"})
        return {"passed": len(violations) == 0, "violations": violations}


compliance_gateway = ComplianceGateway()
