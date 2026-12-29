# research-collect

给 Agent 用的信息搜集 skill。查券商研报、英文学术论文、知网题录，并阅读公开的微信公众号单篇文章。

仓库：https://github.com/AndyDingdingDong/research-collect

## 安装

把本仓库复制到：

```text
~/.agents/skills/research-collect/
```

然后安装依赖：

```text
python -m pip install -r requirements.txt
```

## 命令

```text
python -m pytest tests -q
python scripts/papers.py --query "momentum commodity futures" --max 5
python scripts/reports.py list --type stock --code 600519 --max 5
python scripts/wechat.py --url https://mp.weixin.qq.com/s/<id>
python scripts/cnki.py search --query "期限结构" --max 10
```

本机系统代理无效时：

```powershell
$env:RESEARCH_COLLECT_TRUST_ENV="0"
```

## 边界

- 研报默认只查列表和摘要，明确要求时才下公开 PDF。
- 知网只做题录；验证码出现就停。
- 公众号只读用户给出的公开单篇链接。
- 不绕过登录墙、验证码或付费墙。

## 许可

MIT
