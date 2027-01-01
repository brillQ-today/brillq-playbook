"""Tokens are estimated from the kinds of characters in a text."""

from __future__ import annotations

import pytest

from brillq_playbook import validate_skill
from brillq_playbook.tokens import estimate_tokens


@pytest.mark.parametrize("text,counted", [  # what o200k_base makes of them
    ("Read the invoice, compare its number with the order and list what is missing.", 16),
    ("\u8bfb\u53d6\u53d1\u7968\uff0c\u5c06\u5176\u7f16\u53f7\u4e0e\u8ba2\u5355\u8fdb\u884c\u6bd4\u8f83\uff0c\u5e76\u5217\u51fa\u7f3a\u5931\u7684\u5185\u5bb9\u3002", 18),
    ("\u041f\u0440\u043e\u0447\u0438\u0442\u0430\u0439 \u0441\u0447\u0451\u0442, \u0441\u0440\u0430\u0432\u043d\u0438 \u0435\u0433\u043e \u043d\u043e\u043c\u0435\u0440 "
     "\u0441 \u0437\u0430\u043a\u0430\u0437\u043e\u043c \u0438 \u043f\u0435\u0440\u0435\u0447\u0438\u0441\u043b\u0438, \u0447\u0435\u0433\u043e "
     "\u043d\u0435 \u0445\u0432\u0430\u0442\u0430\u0435\u0442.", 21),
    ("Przeczytaj faktur\u0119, por\u00f3wnaj jej numer z zam\u00f3wieniem i wypisz, czego brakuje.", 26),
    ("```python\nfor row in rows:\n    print(row[\"name\"], f\"{row['amount']:.2f}\")\n```\n", 26),
    ("| Name                 | Amount     |\n|----------------------|------------|\n| travel               | 1,250.00   |\n| office               | 90.50      |\n", 35)])
def test_close_to_a_tokenizer(text, counted):
    assert abs(estimate_tokens(text) - counted) <= 0.25 * counted


def test_very_long_texts():
    assert estimate_tokens("") == 0
    assert estimate_tokens("Read the list.\n" * 80_000) == pytest.approx(4 * estimate_tokens("Read the list.\n" * 20_000), rel=0.01)


def test_a_long_text_in_chinese_is_told(tmp_path):
    folder = tmp_path / "invoices"
    folder.mkdir()
    text = "\u8bfb\u53d6\u53d1\u7968\uff0c\u5c06\u5176\u7f16\u53f7\u4e0e\u8ba2\u5355\u8fdb\u884c\u6bd4\u8f83\u3002\n"
    for lines, told in ((200, []), (400, ["large-body"])):
        (folder / "SKILL.md").write_text("---\nname: invoices\ndescription: Checks invoices. Use when an invoice arrives for approval.\n---\n"
                                         + "".join(f"{number}. {text}" for number in range(lines)), encoding="utf-8")
        assert [issue.code for issue in validate_skill(folder).issues if issue.code == "large-body"] == told
