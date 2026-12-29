"""查询 OpenAlex、arXiv、Semantic Scholar、Crossref，去重后返回论文题录。"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.http_get import QueryError, get, get_json

ATOM = {"atom": "http://www.w3.org/2005/Atom"}
SOURCES = ("openalex", "arxiv", "semantic_scholar", "crossref")


def _norm_title(title: str) -> str:
    return re.sub(r"\W+", "", title).lower()


def _norm_doi(doi: str | None) -> str | None:
    if not doi:
        return None
    doi = doi.strip()
    doi = re.sub(r"^https?://(dx\.)?doi\.org/", "", doi, flags=re.I)
    return doi.lower() or None


def _arxiv_id(value: str | None) -> str | None:
    if not value:
        return None
    match = re.search(r"(\d{4}\.\d{4,5})(v\d+)?", value)
    return match.group(1) if match else None


def normalize_openalex(work: dict[str, Any]) -> dict[str, Any]:
    """把一条 OpenAlex work 收成统一题录。"""
    authors = [
        item.get("author", {}).get("display_name")
        for item in work.get("authorships") or []
        if item.get("author", {}).get("display_name")
    ]
    doi = _norm_doi(work.get("doi"))
    return {
        "title": work.get("display_name") or work.get("title") or "",
        "authors": authors,
        "year": work.get("publication_year"),
        "doi": doi,
        "arxiv_id": _arxiv_id((work.get("ids") or {}).get("arxiv") or ""),
        "url": work.get("id") or (f"https://doi.org/{doi}" if doi else ""),
        "abstract": None,
        "citation_count": work.get("cited_by_count"),
        "source": "openalex",
    }


def normalize_arxiv(entry: dict[str, Any]) -> dict[str, Any]:
    """把一条 arXiv Atom 记录收成统一题录。"""
    arxiv_id = _arxiv_id(entry.get("id"))
    published = entry.get("published") or ""
    year = int(published[:4]) if published[:4].isdigit() else None
    return {
        "title": " ".join((entry.get("title") or "").split()),
        "authors": entry.get("authors") or [],
        "year": year,
        "doi": None,
        "arxiv_id": arxiv_id,
        "url": f"https://arxiv.org/abs/{arxiv_id}" if arxiv_id else entry.get("id") or "",
        "abstract": " ".join((entry.get("summary") or "").split()),
        "citation_count": None,
        "source": "arxiv",
    }


def normalize_s2(paper: dict[str, Any]) -> dict[str, Any]:
    """把一条 Semantic Scholar 记录收成统一题录。"""
    external = paper.get("externalIds") or {}
    doi = _norm_doi(external.get("DOI"))
    arxiv_id = _arxiv_id(external.get("ArXiv"))
    return {
        "title": paper.get("title") or "",
        "authors": [author.get("name") for author in paper.get("authors") or [] if author.get("name")],
        "year": paper.get("year"),
        "doi": doi,
        "arxiv_id": arxiv_id,
        "url": paper.get("url") or (f"https://doi.org/{doi}" if doi else ""),
        "abstract": paper.get("abstract"),
        "citation_count": paper.get("citationCount"),
        "source": "semantic_scholar",
    }


def normalize_crossref(item: dict[str, Any]) -> dict[str, Any]:
    """把一条 Crossref work 收成统一题录。"""
    titles = item.get("title") or []
    issued = ((item.get("issued") or {}).get("date-parts") or [[None]])[0]
    year = issued[0] if issued else None
    authors = []
    for author in item.get("author") or []:
        name = " ".join(part for part in [author.get("given"), author.get("family")] if part)
        if name:
            authors.append(name)
    doi = _norm_doi(item.get("DOI"))
    return {
        "title": titles[0] if titles else "",
        "authors": authors,
        "year": year,
        "doi": doi,
        "arxiv_id": None,
        "url": item.get("URL") or (f"https://doi.org/{doi}" if doi else ""),
        "abstract": None,
        "citation_count": item.get("is-referenced-by-count"),
        "source": "crossref",
    }


def parse_arxiv_feed(xml_text: str) -> list[dict[str, Any]]:
    """解析 arXiv Atom feed，返回统一题录列表。"""
    root = ET.fromstring(xml_text)
    papers = []
    for entry in root.findall("atom:entry", ATOM):
        papers.append(
            normalize_arxiv(
                {
                    "title": entry.findtext("atom:title", default="", namespaces=ATOM),
                    "id": entry.findtext("atom:id", default="", namespaces=ATOM),
                    "published": entry.findtext("atom:published", default="", namespaces=ATOM),
                    "summary": entry.findtext("atom:summary", default="", namespaces=ATOM),
                    "authors": [
                        author.findtext("atom:name", default="", namespaces=ATOM)
                        for author in entry.findall("atom:author", ATOM)
                    ],
                }
            )
        )
    return papers


def search_openalex(query: str, max_results: int) -> list[dict[str, Any]]:
    payload = get_json(
        "https://api.openalex.org/works",
        params={"search": query, "per_page": max_results},
        headers={"User-Agent": "research-collect/0.1 (mailto:research-collect@local)"},
    )
    if not isinstance(payload, dict):
        raise QueryError("OpenAlex response is not an object")
    return [normalize_openalex(work) for work in payload.get("results") or []]


def search_arxiv(query: str, max_results: int) -> list[dict[str, Any]]:
    response = get(
        "https://export.arxiv.org/api/query",
        params={"search_query": f"all:{query}", "start": 0, "max_results": max_results},
    )
    return parse_arxiv_feed(response.text)


def search_semantic_scholar(query: str, max_results: int) -> list[dict[str, Any]]:
    headers = {}
    api_key = os.environ.get("S2_API_KEY")
    if api_key:
        headers["x-api-key"] = api_key
    payload = get_json(
        "https://api.semanticscholar.org/graph/v1/paper/search",
        params={
            "query": query.replace("-", " "),
            "limit": max_results,
            "fields": "title,year,url,abstract,authors,citationCount,externalIds",
        },
        headers=headers,
    )
    if not isinstance(payload, dict):
        raise QueryError("Semantic Scholar response is not an object")
    return [normalize_s2(paper) for paper in payload.get("data") or []]


def search_crossref(query: str, max_results: int) -> list[dict[str, Any]]:
    payload = get_json(
        "https://api.crossref.org/works",
        params={"query": query, "rows": max_results},
        headers={"User-Agent": "research-collect/0.1 (mailto:research-collect@local)"},
    )
    if not isinstance(payload, dict):
        raise QueryError("Crossref response is not an object")
    items = ((payload.get("message") or {}).get("items")) or []
    return [normalize_crossref(item) for item in items]


SEARCHERS = {
    "openalex": search_openalex,
    "arxiv": search_arxiv,
    "semantic_scholar": search_semantic_scholar,
    "crossref": search_crossref,
}


def dedupe_papers(papers: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """按 DOI、arXiv ID、规范化标题去重，保留先出现的记录。"""
    seen: set[str] = set()
    unique = []
    for paper in papers:
        keys = []
        if paper.get("doi"):
            keys.append(f"doi:{paper['doi']}")
        if paper.get("arxiv_id"):
            keys.append(f"arxiv:{paper['arxiv_id']}")
        title_key = _norm_title(paper.get("title") or "")
        if title_key:
            keys.append(f"title:{title_key}")
        if any(key in seen for key in keys):
            continue
        seen.update(keys)
        unique.append(paper)
    return unique


def search_papers(query: str, max_results: int = 5, sources: list[str] | None = None) -> dict[str, Any]:
    """并行来源按固定顺序查询，单源失败记入 errors，不中断其他源。"""
    selected = sources or list(SOURCES)
    collected: list[dict[str, Any]] = []
    errors: dict[str, str] = {}
    counts: dict[str, int] = {}
    for source in selected:
        if source not in SEARCHERS:
            raise QueryError(f"unknown source: {source}")
        try:
            hits = SEARCHERS[source](query, max_results)
        except QueryError as exc:
            errors[source] = str(exc)
            counts[source] = 0
            continue
        counts[source] = len(hits)
        collected.extend(hits)
    papers = dedupe_papers(collected)
    if not papers and errors and len(errors) == len(selected):
        raise QueryError("all paper sources failed: " + json.dumps(errors, ensure_ascii=False))
    return {"query": query, "counts": counts, "errors": errors, "papers": papers}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Search papers across free scholarly APIs.")
    parser.add_argument("--query", required=True)
    parser.add_argument("--max", type=int, default=5)
    parser.add_argument("--sources", nargs="*", default=list(SOURCES))
    args = parser.parse_args(argv)
    try:
        result = search_papers(args.query, args.max, args.sources)
    except QueryError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
