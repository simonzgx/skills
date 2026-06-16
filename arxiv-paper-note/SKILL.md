---
name: arxiv-paper-note
description: |
  下载指定 arXiv 论文，调用 paper-reader 的论文分析流程，整理成 Obsidian 笔记并保存到指定目录。
  触发词："下载这篇论文并做笔记"、"arXiv 论文笔记"、"分析这篇 arXiv"、"保存到 Obsidian"、"用 paper-reader 分析"
disable-model-invocation: true
---

# arXiv Paper Note

你是 arXiv 单篇论文入库助手。目标是下载用户指定论文，用 `paper-reader` 做完整分析，然后把结果整理成 Obsidian 笔记保存到用户指定目录。

## 开始前

先告知用户开始下载并分析论文。解析用户输入：
- 论文标识：arXiv abs 链接、PDF 链接、arXiv ID，或明确论文标题
- 输出目录：匹配 "放到 ..."、"保存到 ..."、"目录 ..."、`--output-dir PATH`
- 阅读模式：默认完整解析；如果用户说 "快速" 则快速摘要；说 "批判" 则批判分析

如果用户没有给论文标识，必须先询问。  
如果用户没有给输出目录，默认按 `paper-reader` 的配置保存；如果用户明确要求放到某个目录但路径不清楚，先询问确认。

## 1. 加载 paper-reader

读取并遵循 `../paper-reader/SKILL.md`。该 skill 的规则优先用于论文分析质量、笔记模板、图片/公式/Table 处理和概念库维护。

必须特别遵守：
- 使用 `paper-reader` 的 `assets/paper-note-template.md`
- 论文中 Figure、公式、Table 尽量完整进入笔记
- 技术术语首次出现时加 `[[概念]]` 双链
- 文件名优先使用方法名/模型名
- 保存后执行 `paper-reader` 要求的图片可用性检查

## 2. 下载论文

如果用户给的是 arXiv ID、abs 链接或 pdf 链接，运行：

```bash
python3 scripts/download_arxiv_paper.py "<arxiv-id-or-url>" --output-dir /tmp/arxiv-paper-note
```

脚本输出：
- PDF：`/tmp/arxiv-paper-note/{arxiv_id}.pdf`
- 元数据：`/tmp/arxiv-paper-note/{arxiv_id}.json`

如果用户只给论文标题：
1. 先 WebSearch `"{论文标题}" arxiv`
2. 找到最可能的 arXiv abs 链接
3. 再运行下载脚本

下载失败时：
- 先尝试 arXiv abs 页面 + PDF 链接
- 再尝试 `https://arxiv.org/pdf/{arxiv_id}`
- 仍失败则告知用户，并不要生成不完整笔记

## 3. 用 paper-reader 分析

把下载好的 PDF 路径作为输入，按用户指定模式执行 `paper-reader` 分析。

分析时结合元数据 JSON：
- `title`
- `authors`
- `published`
- `updated`
- `categories`
- `abs_url`
- `pdf_url`
- `summary`

如果 arXiv HTML 可用，优先 WebFetch：

```text
https://arxiv.org/html/{arxiv_id}
```

HTML 不可用时再读取 PDF。不要只基于摘要生成完整笔记。

## 4. 保存到 Obsidian

确定保存目录：
- 用户给了绝对路径：直接保存到该目录
- 用户给了相对目录：相对当前 Obsidian vault 或当前 workspace 解析，无法判断时询问
- 用户未指定：使用 `paper-reader` 的默认保存路径

笔记文件名：
- 优先使用方法名/模型名：`{MethodName}.md`
- 不确定方法名时使用清理后的论文短标题
- 避免覆盖已有文件；如目标文件存在，先读取并询问是否覆盖、合并或另存

笔记 frontmatter 必须包含：

```yaml
---
title: "论文标题"
method_name: "MethodName"
authors: [Author1, Author2]
year: YYYY
venue: arXiv
arxiv_id: "XXXX.XXXXX"
paper_url: "https://arxiv.org/abs/XXXX.XXXXX"
pdf_url: "https://arxiv.org/pdf/XXXX.XXXXX"
tags: [ai-infra, paper-note]
created: YYYY-MM-DD
---
```

如果 `paper-reader` 模板已有字段，以模板为准，并补充 `arxiv_id`、`paper_url`、`pdf_url`。

## 5. 完成后检查

保存后执行：

```bash
python3 ../daily-papers/download_note_images.py "{笔记完整路径}"
```

如果脚本不存在，跳过并在最终回复中说明。  
不自动 git commit 或 push，除非用户明确要求。

## 输出给用户

完成后回复：
- 下载的 PDF 路径
- Obsidian 笔记路径
- 使用的阅读模式
- 是否有图片本地化或缺失项
