"""读取一篇公开的微信公众号文章。"""

from __future__ import annotations

import argparse
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.http_get import QueryError, get_text

WECHAT_UA = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
    "AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 MicroMessenger/8.0.47"
)


class _BodyExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self._capture = False
        self._depth = 0
        self._skip = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        if tag in {"script", "style"}:
            self._skip = True
        if attrs_dict.get("id") == "js_content":
            self._capture = True
            self._depth = 1
            return
        if self._capture:
            self._depth += 1

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style"}:
            self._skip = False
        if self._capture:
            self._depth -= 1
            if self._depth <= 0:
                self._capture = False

    def handle_data(self, data: str) -> None:
        if self._capture and not self._skip:
            text = data.strip()
            if text:
                self.parts.append(text)


def validate_url(url: str) -> str:
    """只接受 mp.weixin.qq.com 的公开文章链接。"""
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or parsed.netloc != "mp.weixin.qq.com":
        raise QueryError("only public mp.weixin.qq.com article URLs are accepted")
    return url


def parse_article(html: str, url: str) -> dict[str, str]:
    """从公众号文章 HTML 提取标题、公众号名和正文。"""
    if any(marker in html for marker in ("环境异常", "完成验证后即可继续访问", "去验证")):
        raise QueryError("wechat verification page; open the article in WeChat and retry later")
    if "该内容已被发布者删除" in html or "此内容因违规无法查看" in html:
        raise QueryError("article unavailable")
    title_match = re.search(r'property="og:title"\s+content="([^"]+)"', html)
    if not title_match:
        title_match = re.search(r'id="activity-name"[^>]*>\s*(?:<span[^>]*>)?(.*?)(?:</span>)?\s*</h1>', html, re.S)
    account_match = re.search(r'id="js_name"[^>]*>\s*([^<]+)\s*<', html)
    extractor = _BodyExtractor()
    extractor.feed(html)
    text = "\n".join(extractor.parts).strip()
    if not text:
        raise QueryError("article body not found")
    return {
        "title": (title_match.group(1).strip() if title_match else ""),
        "account": (account_match.group(1).strip() if account_match else ""),
        "url": url,
        "text": text,
        "source": "wechat",
    }


def read_article(url: str) -> dict[str, str]:
    """下载并解析一篇公开公众号文章。"""
    url = validate_url(url)
    html = get_text(url, headers={"User-Agent": WECHAT_UA, "Referer": "https://mp.weixin.qq.com/"})
    return parse_article(html, url)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Read one public WeChat article.")
    parser.add_argument("--url", required=True)
    args = parser.parse_args(argv)
    try:
        article = read_article(args.url)
    except QueryError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(json.dumps(article, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
