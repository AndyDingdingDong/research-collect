import pytest

from scripts.http_get import QueryError
from scripts.wechat import parse_article, validate_url


def test_validate_url_accepts_public_short_link():
    assert validate_url("https://mp.weixin.qq.com/s/Qgq2wrRjbJLyOpsW6zwJFQ").startswith(
        "https://mp.weixin.qq.com/"
    )


def test_validate_url_rejects_other_hosts():
    with pytest.raises(QueryError):
        validate_url("https://example.com/article")


def test_parse_article_reads_title_account_and_body():
    html = """
    <html>
      <meta property="og:title" content="一文讲透 AI Agent" />
      <a id="js_name">智能体AI</a>
      <div id="js_content"><p>第一段正文。</p><p>第二段正文。</p></div>
    </html>
    """
    article = parse_article(html, "https://mp.weixin.qq.com/s/demo")
    assert article["title"] == "一文讲透 AI Agent"
    assert article["account"] == "智能体AI"
    assert "第一段正文" in article["text"]


def test_parse_article_stops_on_verification_page():
    with pytest.raises(QueryError, match="verification"):
        parse_article("<html>当前环境异常，完成验证后即可继续访问</html>", "https://mp.weixin.qq.com/s/demo")
