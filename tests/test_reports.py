from scripts.reports import normalize_report, parse_detail_html


def test_normalize_report_keeps_core_fields():
    item = {
        "title": "利润略超预期，盈利筑底企稳",
        "orgSName": "中邮证券",
        "publishDate": "2026-11-19 00:00:00.000",
        "emRatingName": "买入",
        "infoCode": "AP202611191831864270",
        "encodeUrl": "abc123",
        "attachPages": 12,
        "stockName": "贵州茅台",
    }
    report = normalize_report(item, "stock")
    assert report["title"] == "利润略超预期，盈利筑底企稳"
    assert report["org"] == "中邮证券"
    assert report["date"] == "2026-11-19"
    assert report["info_code"] == "AP202611191831864270"
    assert report["pdf_url"].endswith("H3_AP202611191831864270_1.pdf")


def test_parse_detail_html_extracts_abstract_and_pdf():
    html = """
    <html><body>
    <h1>利润略超预期</h1>
    <div class="ctx-content"><p>公司盈利筑底企稳。</p></div>
    <a class="pdf-link" href="https://pdf.dfcfw.com/pdf/H3_AP1_1.pdf">下载</a>
    </body></html>
    """
    detail = parse_detail_html(html)
    assert "盈利筑底企稳" in detail["abstract"]
    assert detail["pdf_url"].endswith("H3_AP1_1.pdf")
