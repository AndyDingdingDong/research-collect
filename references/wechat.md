# 公众号单篇阅读

```text
python scripts/wechat.py --url https://mp.weixin.qq.com/s/<id>
```

只接受 `mp.weixin.qq.com`。脚本用微信内置浏览器风格的 User-Agent 读取公开页，提取 `og:title`、公众号名和 `#js_content` 正文。

遇到这些情况就停：

- 环境异常 / 完成验证
- 发布者删除
- 违规无法查看
- 找不到正文

不要整号抓历史，不要提交 Cookie。
