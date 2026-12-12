"""共享正则与字符映射：checker 与 fixer 的唯一事实来源。

为什么单独抽一个模块：
v0.4.0 中 checker 与 fixer 各自定义了一套正则，其中全角字符集不一致
（checker 缺「（）」），导致「检查说不合规、修正却不改」或反之的分歧。
抽出来之后，规则只有一份，从机制上杜绝再次分歧。
"""

from __future__ import annotations

import re

# ---- 条目结构 ----
TAG_RE = re.compile(r"\[([A-Z]{1,2}(?:/[A-Z]{1,2})?)\]")
# 结构识别保留成对全角方括号；是否符合编号格式由 checker 单独判断。
NUMBER_MARKER = r"(?:\[\d+\]|［\d+］)"
NUM_RE = re.compile(rf"^(?={NUMBER_MARKER})[\[［](\d+)[\]］]\s*(.*)$", re.DOTALL)
AUTHOR_TITLE_SEPARATOR_RE = re.compile(r"\.(?=\s)")
# 自动缩略仅识别常见短中文姓名和“西文大写姓 + 名首字母”。
PERSONAL_AUTHOR_RE = re.compile(r"(?:[\u4e00-\u9fff]{2,4}|[A-Z]+(?:[-'][A-Z]+)*(?:\s+[A-Z]){1,4})")


def author_zone_bounds(text: str) -> tuple[int, int] | None:
    """返回作者区的边界；无法可靠识别作者与题名分隔符时返回 ``None``。"""
    num = NUM_RE.match(text)
    body_start = num.start(2) if num else 0
    tag = TAG_RE.search(text, body_start)
    if tag is None:
        return None
    search_end = tag.start()
    separator = AUTHOR_TITLE_SEPARATOR_RE.search(text, body_start, search_end)
    if separator is None:
        return None
    return body_start, separator.start()


# ---- 字段校验 ----
YEAR_RE = re.compile(r"(?:\d{4}|\(\d{4}-\d{2}-\d{2}\))")
URL_RE = re.compile(r"https?://", re.IGNORECASE)
# 定位连续的资源地址片段；供字段解析屏蔽与自动修正保护共用。
LOCATOR_RE = re.compile(r"(?i)(?:https?://|\b10\.\d{2,9}/)\S+")
_DATE = r"\d{4}-\d{2}-\d{2}"
CITE_DATE_RE = re.compile(rf"(?:\[{_DATE}\]|［{_DATE}］)")

# ---- 全角标点 ----
# 映射表是唯一事实来源，字符集由它反推，两边不可能再不一致。
FULLWIDTH_MAP: dict[str, str] = {
    "，": ", ",
    "。": ".",
    "；": "; ",
    "：": ": ",
    "（": "(",
    "）": ")",
    "？": "?",
    "！": "!",
}
FULLWIDTH_TRANS = str.maketrans(FULLWIDTH_MAP)
FULLWIDTH_PUNCT = re.compile("[" + "".join(re.escape(c) for c in FULLWIDTH_MAP) + "]")
