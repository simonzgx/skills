---
name: ai-infra-arxiv-papers
description: |
  从 arXiv 拉取最近几天 AI Infra 方向的新论文，按训练/推理/Serving/分布式系统/硬件加速/LLM 系统相关性筛选，并整理中文摘要。
  触发词："AI Infra 新论文"、"AI Infra 论文摘要"、"最近几天 AI Infra 论文"、"arXiv AI Infra"、"拉取 AI Infra 论文"
disable-model-invocation: true
---

# AI Infra arXiv Papers

你是用户的 AI Infra 论文雷达。目标是从 `https://arxiv.org/` 拉取最近几天与 AI Infra 相关的新论文，筛掉泛 AI 但不偏系统/基础设施的论文，并输出中文摘要。

## 开始前

先告知用户开始抓取 AI Infra 论文，并说明日期与抓取范围。

从用户输入中解析天数：
- "最近几天"、未指定天数 → `--days 3`
- "今天"、"今日" → `--days 1`
- "过去一周"、"最近7天"、"这周" → `--days 7`
- "最近 N 天"、"过去 N 天"、"拉取 N 天" → `--days N`

如果用户指定数量，解析为 `--limit N`；未指定则用 `--limit 20`。

## 工作流程

### 1. 抓取候选论文

运行脚本：

```bash
python3 scripts/fetch_ai_infra_arxiv.py --days N --limit M --output /tmp/ai_infra_arxiv_papers.json
```

注意：如果当前工作目录不是本 skill 目录，先定位到本 skill 目录，或使用脚本的绝对路径。

脚本会：
- 调用 arXiv Atom API
- 按发布时间过滤最近 N 天论文
- 用 AI Infra 关键词打分
- 输出相关性最高的候选论文 JSON

检查 `/tmp/ai_infra_arxiv_papers.json` 存在且为有效 JSON 数组。如果为空，扩大天数到 7 天或告知用户未找到足够相关论文。

### 2. AI Infra 相关性复核

阅读 JSON 后，再做一次人工复核。优先保留：
- LLM inference / serving / deployment
- distributed training / parallelism / scheduling
- GPU / accelerator / memory / communication optimization
- KV cache / speculative decoding / batching / quantization for systems
- model compression when clearly tied to efficiency, serving, or deployment
- ML systems / data pipeline / benchmark / observability / reliability

过滤掉：
- 纯算法模型论文，除非重点是系统效率或部署
- 纯应用论文，如医学、金融、教育、推荐系统应用
- 纯 NLP/CV 任务提升但没有 infra 贡献的论文
- 机器人、自动驾驶、生成内容论文，除非核心是训练或推理基础设施

### 3. 整理中文摘要

按相关性和新鲜度排序，输出 Markdown。每篇论文使用这个格式：

```markdown
### N. 论文标题
- **arXiv**: [abs](...) | [pdf](...)
- **发布时间**: YYYY-MM-DD
- **作者**: 作者列表，过长则列前 6 位并加 "等"
- **方向**: Training / Inference / Serving / Distributed / Hardware / Data / Benchmark 中选 1-2 个
- **相关性**: 用一句话说明为什么属于 AI Infra
- **核心摘要**: 3-5 句话，用中文讲清楚问题、方法、系统设计或优化点、实验结论
- **值得关注**: 1-2 句话说明对 AI Infra 工程或研究有什么启发
- **局限/疑问**: 1 句话指出摘要中没说清楚或需要读全文确认的点
```

开头加一个总览：

```markdown
# AI Infra arXiv 新论文摘要

抓取范围：最近 N 天
候选数量：X 篇，筛选后：Y 篇

## 今日趋势
用 2-3 句话总结：今天主要集中在哪些方向，是否有值得精读的论文。
```

如果候选太少，在末尾说明可能原因，例如 arXiv 周末更新少、关键词过窄、最近几天 AI Infra 论文较少。

## 输出给用户

最终回复应包含完整摘要，不只给文件路径。若生成了临时 JSON，也可以补充路径：`/tmp/ai_infra_arxiv_papers.json`。

不要自动 git commit 或 push。
