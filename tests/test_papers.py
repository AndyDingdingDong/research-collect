from scripts.papers import dedupe_papers, normalize_arxiv, normalize_crossref, normalize_openalex, normalize_s2


def test_normalize_openalex_keeps_title_doi_and_url():
    work = {
        "display_name": "Momentum strategies in commodity futures markets",
        "doi": "https://doi.org/10.1016/j.jbankfin.2006.12.005",
        "id": "https://openalex.org/W123",
        "publication_year": 2008,
        "authorships": [{"author": {"display_name": "Ada Lovelace"}}],
        "cited_by_count": 12,
    }
    paper = normalize_openalex(work)
    assert paper["title"] == "Momentum strategies in commodity futures markets"
    assert paper["doi"] == "10.1016/j.jbankfin.2006.12.005"
    assert paper["url"] == "https://openalex.org/W123"
    assert paper["year"] == 2008
    assert paper["source"] == "openalex"


def test_normalize_arxiv_reads_atom_entry():
    entry = {
        "title": "Attention Is All You Need",
        "id": "http://arxiv.org/abs/1706.03762v5",
        "published": "2017-06-12T00:00:00Z",
        "authors": ["Ashish Vaswani"],
        "summary": "The dominant sequence transduction models...",
    }
    paper = normalize_arxiv(entry)
    assert paper["arxiv_id"] == "1706.03762"
    assert paper["year"] == 2017
    assert paper["url"] == "https://arxiv.org/abs/1706.03762"


def test_dedupe_prefers_doi_then_arxiv_then_title():
    papers = [
        {"title": "Same Paper", "doi": "10.1/abc", "arxiv_id": None, "source": "crossref", "url": "https://doi.org/10.1/abc"},
        {"title": "Same Paper", "doi": "10.1/abc", "arxiv_id": "1234.5678", "source": "openalex", "url": "https://openalex.org/W1"},
        {"title": "Other", "doi": None, "arxiv_id": "9999.0001", "source": "arxiv", "url": "https://arxiv.org/abs/9999.0001"},
        {"title": "Other", "doi": None, "arxiv_id": "9999.0001", "source": "s2", "url": "https://semanticscholar.org/p/1"},
    ]
    unique = dedupe_papers(papers)
    assert len(unique) == 2
    assert unique[0]["doi"] == "10.1/abc"
    assert unique[1]["arxiv_id"] == "9999.0001"


def test_normalize_crossref_and_s2():
    crossref = normalize_crossref(
        {
            "title": ["Commodity Momentum Decomposition"],
            "DOI": "10.2139/ssrn.4176234",
            "URL": "https://doi.org/10.2139/ssrn.4176234",
            "issued": {"date-parts": [[2022]]},
            "author": [{"given": "A", "family": "Author"}],
        }
    )
    s2 = normalize_s2(
        {
            "title": "Commodity Momentum Decomposition",
            "url": "https://www.semanticscholar.org/paper/1",
            "year": 2022,
            "externalIds": {"DOI": "10.2139/ssrn.4176234"},
            "authors": [{"name": "A Author"}],
        }
    )
    assert crossref["doi"] == s2["doi"] == "10.2139/ssrn.4176234"
