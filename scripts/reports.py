"""查询东方财富公开研报列表和摘要；仅在明确要求时下载公开 PDF。"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.http_get import QueryError, get, get_json, get_text

LIST_URL = "https://reportapi.eastmoney.com/report/list"
JG_URL = "https://reportapi.eastmoney.com/report/jg"
PDF_TMPL = "https://pdf.dfcfw.com/pdf/H3_{info_code}_1.pdf"
DETAIL_TMPL = {
    "industry": "https://data.eastmoney.com/report/zw_industry.jshtml?encodeUrl={encode}",
    "stock": "https://data.eastmoney.com/report/zw_stock.jshtml?encodeUrl={encode}",
    "strategy": "https://data.eastmoney.com/report/zw_macresearch.jshtml?encodeUrl={encode}",
    "macro": "https://data.eastmoney.com/report/zw_macresearch.jshtml?encodeUrl={encode}",
    "morning": "https://data.eastmoney.com/report/zw_macresearch.jshtml?encodeUrl={encode}",
}
QTYPE = {"stock": 0, "industry": 1, "strategy": 2, "macro": 3, "morning": 4}


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self._skip = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"script", "style"}:
            self._skip = True

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style"}:
            self._skip = False

    def handle_data(self, data: str) -> None:
        if not self._skip:
            text = data.strip()
            if text:
                self.parts.append(text)


def normalize_report(item: dict[str, Any], report_type: str) -> dict[str, Any]:
    """把东财一条研报记录收成统一字段。"""
    info_code = item.get("infoCode") or ""
    publish = str(item.get("publishDate") or "")
    return {
        "title": item.get("title") or "",
        "org": item.get("orgSName") or item.get("orgName") or "",
        "date": publish[:10],
        "rating": item.get("emRatingName") or "",
        "info_code": info_code,
        "encode_url": item.get("encodeUrl") or "",
        "pages": item.get("attachPages"),
        "stock_name": item.get("stockName") or "",
        "industry_name": item.get("industryName") or "",
        "pdf_url": PDF_TMPL.format(info_code=info_code) if info_code else "",
        "type": report_type,
        "source": "eastmoney",
    }


def list_reports(
    report_type: str,
    *,
    code: str | None = None,
    industry: str | None = None,
    max_results: int = 10,
    begin: str = "2025-01-01",
    end: str | None = None,
) -> dict[str, Any]:
    """查询研报列表。stock 需要股票代码，industry 需要行业代码。"""
    if report_type not in QTYPE:
        raise QueryError(f"unknown report type: {report_type}")
    end = end or date.today().isoformat()
    params: dict[str, Any] = {
        "pageSize": max_results,
        "pageNo": 1,
        "beginTime": begin,
        "endTime": end,
        "qType": QTYPE[report_type],
    }
    if report_type == "stock":
        if not code:
            raise QueryError("stock reports require --code")
        params["code"] = code
        payload = get_json(LIST_URL, params=params)
    elif report_type == "industry":
        if not industry:
            raise QueryError("industry reports require --industry")
        params["industryCode"] = industry
        payload = get_json(LIST_URL, params=params)
    else:
        payload = get_json(JG_URL, params=params)
    if not isinstance(payload, dict):
        raise QueryError("eastmoney report list is not an object")
    rows = payload.get("data") or []
    reports = [normalize_report(item, report_type) for item in rows]
    return {"type": report_type, "hits": payload.get("hits"), "reports": reports}


def parse_detail_html(html: str) -> dict[str, str]:
    """从研报详情页提取摘要和 PDF 链接。"""
    pdf_match = re.search(r"https://pdf\.dfcfw\.com/pdf/[^\s\"']+\.pdf", html)
    extractor = _TextExtractor()
    extractor.feed(html)
    text = "\n".join(extractor.parts)
    for marker in ("投资要点", "核心观点", "事件"):
        index = text.find(marker)
        if index >= 0:
            text = text[index:]
            break
    abstract = text[:800]
    return {"abstract": abstract, "pdf_url": pdf_match.group(0) if pdf_match else ""}


def fetch_detail(report_type: str, encode_url: str) -> dict[str, str]:
    """按 encodeUrl 打开详情页，返回摘要。"""
    if report_type not in DETAIL_TMPL:
        raise QueryError(f"unknown report type: {report_type}")
    url = DETAIL_TMPL[report_type].format(encode=quote(encode_url, safe=""))
    html = get_text(url)
    detail = parse_detail_html(html)
    detail["detail_url"] = url
    return detail


def download_pdf(info_code: str, output_dir: Path) -> Path:
    """下载公开研报 PDF，并检查文件头。"""
    if not info_code:
        raise QueryError("info_code is required")
    output_dir.mkdir(parents=True, exist_ok=True)
    url = PDF_TMPL.format(info_code=info_code)
    response = get(url, headers={"User-Agent": "Mozilla/5.0"})
    data = response.content
    if not data.startswith(b"%PDF"):
        raise QueryError("downloaded file is not a PDF")
    path = output_dir / f"{info_code}.pdf"
    path.write_bytes(data)
    return path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Query Eastmoney public research reports.")
    sub = parser.add_subparsers(dest="command", required=True)

    list_parser = sub.add_parser("list")
    list_parser.add_argument("--type", required=True, choices=sorted(QTYPE))
    list_parser.add_argument("--code")
    list_parser.add_argument("--industry")
    list_parser.add_argument("--max", type=int, default=10)
    list_parser.add_argument("--begin", default="2025-01-01")
    list_parser.add_argument("--end")

    detail_parser = sub.add_parser("detail")
    detail_parser.add_argument("--type", required=True, choices=sorted(QTYPE))
    detail_parser.add_argument("--encode-url", required=True)

    download_parser = sub.add_parser("download")
    download_parser.add_argument("--info-code", required=True)
    download_parser.add_argument("--output", default="reports")

    args = parser.parse_args(argv)
    try:
        if args.command == "list":
            result = list_reports(
                args.type,
                code=args.code,
                industry=args.industry,
                max_results=args.max,
                begin=args.begin,
                end=args.end,
            )
            print(json.dumps(result, ensure_ascii=False, indent=2))
        elif args.command == "detail":
            print(json.dumps(fetch_detail(args.type, args.encode_url), ensure_ascii=False, indent=2))
        else:
            path = download_pdf(args.info_code, Path(args.output))
            print(json.dumps({"path": str(path)}, ensure_ascii=False))
    except QueryError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
