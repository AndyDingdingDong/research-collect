---
name: research-collect
description: 查询券商研报、英文学术论文、知网题录，并阅读公开的微信公众号单篇文章。用户要查研报、论文、知网题录、公众号文章，或给出 mp.weixin.qq.com 链接时使用。
---

# research-collect

按用户问题选择一个来源，运行对应脚本，返回带来源链接的结果。查不到就说明原因，不编造。

脚本目录：本 skill 所在目录下的 `scripts/`。在仓库根目录运行时，把 `scripts/` 换成绝对路径。

本机如果系统代理地址无效，先设 `RESEARCH_COLLECT_TRUST_ENV=0`。

## 路由

| 用户要什么 | 跑什么 |
| --- | --- |
| 英文论文、预印本、DOI、相关工作 | `python scripts/papers.py --query "..." --max 5` |
| 个股/行业/策略/宏观/晨报 | `python scripts/reports.py list --type stock --code 600519 --max 5` |
| 研报摘要 | 先 list，再用返回的 `encode_url` 跑 `detail` |
| 下载研报 PDF | 仅当用户明确说下载：`python scripts/reports.py download --info-code ... --output reports` |
| 公众号文章 | `python scripts/wechat.py --url https://mp.weixin.qq.com/s/...` |
| 知网题录 | `python scripts/cnki.py search --query "..." --max 10` |

一次只做用户点名的来源。用户同时要论文和研报时，分开查，分开报告。

## 论文

默认查 OpenAlex、arXiv、Semantic Scholar、Crossref。单源失败记入 `errors`，其他源继续。全部失败才退出非零。

Semantic Scholar 若设置了 `S2_API_KEY`，请求会带上该密钥。没有密钥也可以查，但可能遇到 429。

细节见 [references/papers.md](references/papers.md)。

## 研报

默认只列标题、机构、日期、评级。用户要看某篇观点时再取摘要。用户没说下载，不下 PDF。

`stock` 必须给 6 位股票代码。`industry` 必须给东财行业代码。策略、宏观、晨报不用代码。

细节见 [references/reports.md](references/reports.md)。

## 公众号

只读用户给出的一篇 `mp.weixin.qq.com` 公开链接。不整号归档，不读聊天记录。

页面若是验证页、已删除或违规，停止并告诉用户。

细节见 [references/wechat.md](references/wechat.md)。

## 知网

只返回题录：标题、作者、来源、年份、链接。不下载全文。

当前公开检索经常直接返回验证码页。脚本会停止，并请用户在浏览器里完成验证后再试。不要改用镜像站，不要代过验证码。

细节见 [references/cnki.md](references/cnki.md)。

## 输出

- 列出标题、来源或机构、日期或年份、链接。
- 摘要只根据实际取回的文本写。
- 研报观点是机构观点，不是投资建议。
- 失败时原样报告脚本错误。
