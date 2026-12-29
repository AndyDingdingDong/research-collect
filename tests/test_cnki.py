import pytest

from scripts.cnki import classify_page, parse_results
from scripts.http_get import QueryError


def test_classify_page_detects_captcha_redirect():
    kind = classify_page(
        "https://kns.cnki.net/verify/home?captchaType=blockPuzzle",
        "<html>verify</html>",
    )
    assert kind == "captcha"


def test_parse_results_reads_title_author_source_year():
    html = """
    <table>
      <tr>
        <td class="name"><a href="/kcms/detail/detail.aspx?filename=ABC">期限结构与商品期货</a></td>
        <td class="author">张三;李四</td>
        <td class="source">期货研究</td>
        <td class="date">2024-01-01</td>
      </tr>
    </table>
    """
    rows = parse_results(html)
    assert rows[0]["title"] == "期限结构与商品期货"
    assert rows[0]["authors"] == "张三;李四"
    assert rows[0]["source"] == "期货研究"
    assert rows[0]["year"] == "2024"


def test_parse_results_raises_when_no_rows():
    with pytest.raises(QueryError, match="no CNKI records"):
        parse_results("<html><body>empty</body></html>")
