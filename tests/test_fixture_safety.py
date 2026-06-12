"""自动校验 fixtures/ 不含任何真实敏感信息."""
import re
from pathlib import Path

import pytest

FIXTURES = Path("./fixtures")

DENY_PATTERNS = [
    (re.compile(r'\b(?:25\.75|10\.247|172\.16)\.\d{1,3}\.\d{1,3}\b'), "real internal IP"),
    (re.compile(r'MII[A-Za-z0-9+/=\-_]{50,}'), "IAM token"),
    (re.compile(r'(?i)sn-xyddljypt\d+'), "real account name"),
    (re.compile(r'(?i)SN#dljy\w+'), "real password"),
]


@pytest.mark.parametrize("fpath", sorted(FIXTURES.glob("*.json")))
def test_no_sensitive_info(fpath: Path) -> None:
    text = fpath.read_text(encoding="utf-8")
    for pat, label in DENY_PATTERNS:
        m = pat.search(text)
        assert not m, f"{fpath.name} contains real {label}: {m.group()!r}"
