# 论文查询

## 命令

```text
python scripts/papers.py --query "momentum commodity futures" --max 5
python scripts/papers.py --query "momentum commodity futures" --max 5 --sources openalex arxiv
```

## 来源

| 源 | 接口 | 说明 |
| --- | --- | --- |
| openalex | `https://api.openalex.org/works?search=` | 跨学科题录，含 DOI |
| arxiv | `https://export.arxiv.org/api/query` | 预印本；两次请求间隔遵守脚本限速 |
| semantic_scholar | `https://api.semanticscholar.org/graph/v1/paper/search` | 无密钥可用；`S2_API_KEY` 可提高限额 |
| crossref | `https://api.crossref.org/works?query=` | DOI 与出版信息 |

## 去重

按 DOI、arXiv ID、去掉标点后的标题去重，保留先出现的记录。

## 失败

单源失败写入 `errors`。四个源都失败时退出码为 1。
