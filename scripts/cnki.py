"""检索知网题录。遇到验证码或登录墙时停止，不下载全文。"""

from __future__ import annotations

import argparse
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.http_get import QueryError, get

SEARCH_URL = "https://kns.cnki.net/kns8s/defaultresult/index"


class _ResultParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.rows: list[dict[str, str]] = []
        self._cell = ""
        self._current: dict[str, str] | None = None
        self._href = ""
        self._in_row = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        class_name = attrs_dict.get("class") or ""
        if tag == "tr":
            self._in_row = True
            self._current = {"title": "", "authors": "", "source": "", "date": "", "url": ""}
        if not self._in_row or self._current is None:
            return
        if tag == "td":
            if "name" in class_name:
                self._cell = "title"
            elif "author" in class_name:
                self._cell = "authors"
            elif "source" in class_name:
                self._cell = "source"
            elif "date" in class_name:
                self._cell = "date"
            else:
                self._cell = ""
        if tag == "a" and self._cell == "title":
            self._href = attrs_dict.get("href") or ""

    def handle_endtag(self, tag: str) -> None:
        if tag == "td":
            self._cell = ""
        if tag == "tr" and self._current is not None:
            if self._current.get("title"):
                if self._href:
                    self._current["url"] = urljoin("https://kns.cnki.net", self._href)
                self.rows.append(self._current)
            self._current = None
            self._in_row = False
            self._href = ""

    def handle_data(self, data: str) -> None:
        if self._current is None or not self._cell:
            return
        text = data.strip()
        if text:
            self._current[self._cell] = (self._current[self._cell] + " " + text).strip()


def classify_page(final_url: str, html: str) -> str:
    """判断返回页是结果、验证码还是无法识别。"""
    blob = f"{final_url}\n{html}".lower()
    if "verify/home" in blob or "captchatype" in blob or "blockpuzzle" in blob:
        return "captcha"
    if "登录" in html and "kns8s" not in html:
        return "login"
    return "ok"


def parse_results(html: str) -> list[dict[str, Any]]:
    """从结果页提取题录。解析不到记录时失败，不编造。"""
    parser = _ResultParser()
    parser.feed(html)
    records = []
    for row in parser.rows:
        year_match = re.search(r"(19|20)\d{2}", row.get("date") or "")
        records.append(
            {
                "title": row.get("title") or "",
                "authors": row.get("authors") or "",
                "source": row.get("source") or "",
                "year": year_match.group(0) if year_match else "",
                "url": row.get("url") or "",
                "citation": "",
            }
        )
    if not records:
        raise QueryError("no CNKI records parsed")
    return records


def search_cnki(query: str, max_results: int = 10) -> dict[str, Any]:
    """检索知网题录。验证码出现时停止。"""
    response = get(SEARCH_URL, params={"kw": query, "korder": "SU"})
    kind = classify_page(str(response.url), response.text)
    if kind == "captcha":
        raise QueryError("CNKI returned a captcha page; complete verification in the browser, then retry")
    if kind == "login":
        raise QueryError("CNKI requires login for this query")
    records = parse_results(response.text)[:max_results]
    return {"query": query, "records": records, "source": "cnki"}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Search CNKI bibliographic records.")
    sub = parser.add_subparsers(dest="command", required=True)
    search_parser = sub.add_parser("search")
    search_parser.add_argument("--query", required=True)
    search_parser.add_argument("--max", type=int, default=10)
    args = parser.parse_args(argv)
    try:
        result = search_cnki(args.query, args.max)
    except QueryError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
