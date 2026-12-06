# 四维文献精读 · Paper Deep Reading

一套面向科研学习的中文精读 skill。**先说明论文发现了什么，再解释作者怎样得到这些结论。**

| 维度 | 要回答的问题 |
|---|---|
| What | 研究对象、科学问题和假说是什么？ |
| Why | 已有依据是什么，为什么还需要这项研究？ |
| How | **得到了什么结论，用什么方法和证据得到，支持到哪一步？** |
| So what | 改变了什么认识，有什么用，边界和新问题是什么？ |

## 输出内容

开头的一句话核心结论，加上中英文摘要/要点对照、四维分析、Results–Figure 对照总表、按 Results 映射的关键图与 Panel 精读、技术学习卡、统计学习卡、术语表、主动回忆清单和证据索引。

How 的每条结论采用：

> **结论：一句完整的发现** → 怎么做 → 看到什么 → 因此能说什么 → 还不能说什么。

区分作者主张、实际证据与分析者判断。缺少全文或图像就说明实际阅读范围，不用摘要冒充全文精读。方法论文、综述和共识使用相应的证据流程，不强套实验模板。

完整约定见 [SKILL.md](skills/paper-deep-reading/SKILL.md)，笔记样式见 [精读模板](skills/paper-deep-reading/references/reading-template.md)。

## v1.1.1：补齐 How 的 Results 总—分结构

**总：** 在逐图精读前，用一张表整合原文 Results 各级标题、对应 Figure/Panel、实验目的、研究方法和核心结果。**分：** 沿用同一 Results 顺序与分组，再讲各图、各 Panel。每组开头仍先说清结论，再解释方法与证据。

一个 Result 可对应多张图；方法图与讨论推论保留各自位置。综述没有原创 Results 时使用作者真实章节，保留“总表—按章节分述”的关系。此次修正同时保留旧笔记的结论式标题兼容性；脚本接受分组标题不表示已验证表格完整或科学内容正确。

## v1.1：结论审读与证据反查

交付前新增一轮 [结论审读](skills/paper-deep-reading/references/conclusion-review.md)：只读核心结论与小标题，检查能否看出对象、具体发现与支持范围；再从每条结论倒查结果、方法/对照、反证和不一致亚组。修正同步到开头、How 与 So what，回查状态合并到已有矩阵。

配套 [阅读评估样例](evals/README.md) 包括 5 篇真实论文的 6 个案例和 2 个合成边界案例。输入与评阅依据分开保存，便于后续比较技能版本。参考改写由分析者拟定，尚不是用户确认的标准答案；自动化文件检查不为科学解释打分。样例检查的重点是能否讲清结论、是否忠于证据、是否如实说明材料范围。

## 安装到 Codex

本仓库只包含一个 skill，实际安装目录是 `skills/paper-deep-reading/`。

可在 Codex 中对 skill-installer 说：

```text
从 https://github.com/yuanhuangtu-design/paper-deep-reading-skill 安装 skills/paper-deep-reading。
```

也可以下载本仓库，把该目录复制到 `$CODEX_HOME/skills/paper-deep-reading`；未设置 `CODEX_HOME` 时一般为用户目录的 `.codex/skills/paper-deep-reading`。已有同名版本时先备份再更新。重新启动或刷新技能列表后使用。

示例请求：

```text
使用 $paper-deep-reading，按我们的四维方法精读这篇 DOI 对应的论文。
```

```text
使用 $paper-deep-reading 精读我提供的 PDF，保存到我指定的 Obsidian 文献目录。
```

```text
更新这篇已有精读：保留我的补充，重点补齐 How 的结论和逐图证据。
```

也支持自然语言触发。Obsidian、飞书、Zotero 都可选，skill 本身不自带这些服务的连接、凭据或全文访问权。PDF/网页阅读使用运行环境已有工具；不要求安装特定解析服务。

## 笔记检查

检查脚本使用 Python 3.10+ 标准库，无需安装第三方包：

```text
python skills/paper-deep-reading/scripts/validate_note.py "笔记路径.md" --check-layout
python -m unittest discover -s tests -v
```

它检查笔记的约定结构、结论条目、必要元数据和本地图片链接；`--check-layout` 另检查论文目录与文件名。简单元数据采用模板所示的单行值。图片使用相对路径，有空格/括号时用尖括号包围；也支持 Obsidian 图片嵌入。远程图片只提示未做可用性核验。

**通过检查不代表科学内容正确。** 论文身份、数值、翻译、图像解读、引文定位与因果判断仍需对照原文。脚本不会联网、上传论文或修改笔记。

v1.1 同时修复了 Windows 中长路径笔记与图片的读取问题；文件名本身仍需符合系统限制。

## 仓库结构

```text
skills/paper-deep-reading/
  SKILL.md
  agents/openai.yaml
  references/reading-template.md
  references/evidence-guide.md
  references/article-types.md
  references/conclusion-review.md
  scripts/validate_note.py
tests/test_validate_note.py
evals/README.md
evals/cases.json
evals/review-guide.md
evals/reports/v1.1.0-self-review.md
```

## 来源与许可

本版依据作者在精读实践中形成的四维约定重新编写，版本为 **1.1.1**。早期本机流程曾参考 [astraelia/research-learning-skills](https://github.com/astraelia/research-learning-skills) 的单篇阅读思路；本仓库不分发其技能文本、模板或脚本。

本仓库新编内容采用 [MIT License](LICENSE)。论文、摘要和图表的权利归各自权利人，不能因使用本 skill 就视为取得转载授权。仓库不包含个人文献笔记、论文文件或服务凭据。
