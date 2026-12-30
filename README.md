# 拾光 · AI 日报

使用伯乐 Skill 筛选来源，独立构建静态站点。仅发布 site/，不需要自建服务器。北京时间每天 02:17、08:17、14:17、20:17 计划构建；GitHub 调度可能延后。推送 main 和手动运行也会更新。

在 GitHub 仓库 Settings → Pages 选择 GitHub Actions，运行 AI Daily 工作流。发布网址见 deploy 环境。仓库默认分支应为 main。

本地使用 Python 3.12 安装 requirements.txt，执行 `python -m unittest` 和 `python daily.py`，打开 site/index.html。线上另装 CPU PyTorch 和 Transformers，使用 Helsinki-NLP/opus-mt-en-zh 翻译公开英文标题和项目简介。翻译失败时保留原文。

来源和规则在 daily.py。公告只有日期时 Anthropic 按 UTC、DeepSeek 按北京时间零点计算。HN 使用提交时间。新闻按 24 小时滚动，热榜按抓取时的排名。按标题和链接去重，不做跨语言语义合并。少于五个来源可解析或新闻为空时停止发布。综合来源按关键词筛选，条目仅代表原作者观点。

来源评估参考 [伯乐](https://github.com/LearnPrompt/ai-news-radar) 的七天归档。36氪使用 www 子域 RSS。量子位和机器之心采用按域名筛选的 Google 新闻 RSS，索引可能延迟。机器之心首轮缺乏近期样本。HNRSS 与伯乐上游归档重复率高，本站未导入该归档，仅保留单条 HN 订阅。

translations.json 仅为已校对的原文与译文对照，按完整文本匹配，不参与选题或日期判断。新标题使用机器翻译，展示时保留原文。
