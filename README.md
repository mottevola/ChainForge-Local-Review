# ChainForge 本地智能审查扩展

本项目复现并扩展 [ChainForge](https://github.com/ianarawjo/ChainForge)。原系统支持可视化提示词实验、脚本评分和大模型评分。我们将本地语义复核直接接入提示词节点，保留原判并解释改判原因。上游前端与服务端由 pip 安装，当前仓库包含小组开发的扩展源码、中文补丁、部署脚本和示例，不包含上游完整镜像、个人缓存或模型权重。

[论文 · Arawjo 等，CHI 2024](https://doi.org/10.1145/3613904.3642016) · [本项目](https://github.com/mottevola/ChainForge-Local-Review)

## Windows 快速启动

使用 Windows x64、Python 3.10 和 [Ollama](https://ollama.com/download/windows)。先启动 Ollama，确认服务地址为 127.0.0.1:11434。进入项目根目录，使用 PowerShell 运行下列命令。首次安装和下载权重需要联网。如已有同名模型，可跳过对应下载。请勿覆盖自己定制的千问别名。

```powershell
.\install.ps1
ollama pull qwen2.5:1.5b
ollama cp qwen2.5:1.5b qwen2.5-local:1.5b
ollama pull llama3.2:3b
ollama pull deepseek-r1:1.5b
ollama pull qwen3:4b-instruct
ollama list
.\start-local.ps1
```

打开 http://127.0.0.1:8004/ 。脚本使用项目虚拟环境并将提供方脚本注册到 .chainforge-data/provider_scripts 下。保持终端开启，按 Ctrl+C 停止。端口冲突时使用 `.\start-local.ps1 -Port 8010`。更新界面后重新执行安装脚本并强制刷新页面。仅在本机加载可信的工作流与代码。

## 第一次实验

1. 导入“客服分类-原始36条回答.cforge”，可直接复核历史回答，只需运行审查模型。完整重跑请另选“客服分类-公平对照版.cforge”，先在提示词节点运行生成。
2. 打开提示词节点的“智能审查”，确认问题、指令与参考答案列，选择审查全部回答。不要将参考答案填入作答提示词。
3. 对比原判与复核理由。“易错”指原判未通过、语义复核后判对。格式要求仍单独评价。材料不足时应交给人工。
4. 根据错例生成改写建议，另存原版指令，用相同输入对照，再用独立样本验证。其他数据集需检查字段映射，有些任务需要额外的评分标准。

## 源码导航

| 文件 | 用途 |
| --- | --- |
| run_local.py、localize.py | Flask 扩展路由、中文界面和画布脚本注入 |
| inline-review.js、index.html、judge.html | 画布内审查、分析视图、审查界面 |
| local_model_provider.py | 通过 Ollama 分别调用三种生成模型 |
| judge_agent.py、智能审查员提示词.txt | Qwen3 4B Instruct 审查、结构化评分、批量分流和建议生成。运行逻辑以 Python 源码为准 |
| review_fields.py、review_choices.py | 字段映射、候选项解析与歧义处理 |
| benchmark_review.py、benchmark_domains.py、benchmark_contrasts.py、report_review.py | 归档回答复核、跨任务用例、对照测试与统计。可选的外部五百条归档未随包提供 |

## 如何解读结果

36 条归档回答由 6 条消息、2 版提示词和 3 个模型组合得到。严格匹配通过 9 条，复核后语义通过 21 条，另有 15 条错误。该组参与过调试，结果不能代表未见数据的准确率。审查员通过系统提示词配置，未重新训练权重。

在另一组 60 条回答上，逐条审查和批量审查分别耗时 17.35 秒和 3.49 秒，分类一致。设备为 RTX 4060 Laptop 8 GB，模型预热后各测一次，缓存起点独立，允许同轮复用。计时只覆盖审查阶段，不代表相对原系统的整体提速。
