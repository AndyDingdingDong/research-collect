# 研报查询

数据来自东方财富研报中心公开接口，无需 API Key。

## 列表

```text
python scripts/reports.py list --type stock --code 600519 --max 5
python scripts/reports.py list --type industry --industry 1046 --max 5
python scripts/reports.py list --type strategy --max 5
python scripts/reports.py list --type macro --max 5
python scripts/reports.py list --type morning --max 5
```

| type | 接口 |
| --- | --- |
| stock / industry | `https://reportapi.eastmoney.com/report/list` |
| strategy / macro / morning | `https://reportapi.eastmoney.com/report/jg` |

## 摘要

```text
python scripts/reports.py detail --type stock --encode-url <encode_url>
```

## PDF

仅当用户明确要求下载：

```text
python scripts/reports.py download --info-code AP202611191831864270 --output reports
```

下载后检查文件头是否为 `%PDF`。单次不要连续猛下。
