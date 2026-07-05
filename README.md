# Role-aware Task Prompt Adaptation

这是一个我自己做实验用的轻量级多智能体代码生成研究项目，用来验证：

> 在层级式多智能体系统中，Manager 给不同 Sub-Agent 分发任务时，是否应该根据角色生成不同内容、不同粒度和不同格式的 prompt。

项目不是完整 Agent 平台，而是一个可运行、可对比、可解释的实验框架。

## 实验场景

任务是 Python 代码生成。每道题由四个子 Agent 协作完成：

- `Coder`：生成初版代码。
- `Tester`：运行测试并反馈结果。
- `Reviewer`：审查代码风险。
- `Fixer`：根据反馈生成最终代码。

`Manager` 维护共享信息池 `Blackboard`，再按不同策略给各个子 Agent 生成 prompt。

## 对比策略

- `full_context`：把完整上下文发给每个 Agent。
- `fixed_prompt`：给所有 Agent 使用统一摘要模板。
- `pact_style`：使用 ACTION / STATE / RESULT 结构化消息。
- `role_aware`：根据子 Agent 的角色 profile 选择信息单元并控制粒度。
- `role_aware_no_granularity`：消融实验，保留 profile，不使用动态粒度。
- `role_aware_low_only`：消融实验，所有 Agent 都使用 low 粒度。
- `role_aware_no_profile`：消融实验，不使用 profile 做信息筛选。

## 项目结构

```text
agents/          子 Agent 实现
baselines/       三种 baseline prompt 分发策略
communication/   Blackboard、信息单元、粒度控制和 Role-aware Adapter
data/            内置任务和子 Agent profile
evaluation/      代码提取、测试执行和指标计算
experiments/     实验主流程
llm/             mock client 和 OpenAI-compatible client
tests/           pytest 测试
main.py          命令行入口
```

## 环境配置

```bash
python -m venv .venv
```

Windows:

```powershell
.venv\Scripts\activate
```

Linux / macOS:

```bash
source .venv/bin/activate
```

安装依赖：

```bash
pip install -U pip
pip install -r requirements.txt
```

## 运行 mock 实验

mock 模式不调用真实 API，适合先验证流程。

```bash
python main.py --strategy all --provider mock --limit 10
```

运行单个策略：

```bash
python main.py --strategy role_aware --provider mock --limit 10
```

运行消融策略：

```bash
python main.py --strategy role_aware_no_profile --provider mock --limit 10
```

## 运行在线模型实验

复制 `.env.example` 为 `.env`，填入自己的 OpenAI-compatible API 配置。

```env
MODEL_PROVIDER=openai
OPENAI_API_KEY=your_api_key_here
OPENAI_BASE_URL=https://your-openai-compatible-endpoint.example/v1
OPENAI_MODEL=your-model-name
```

然后运行：

```bash
python main.py --strategy all --provider openai --limit 5 --output_dir results_api
```

真实 API key 不要提交到仓库。

## 测试

```bash
pytest
```

## 输出文件

实验运行后会生成：

```text
results/summary.csv
results/summary.json
results/detail_*.json
results/detail_*.csv
results/prompts_*.jsonl
results/comparison_table.md
results/conclusion.md
```

## 说明

这个仓库保留的是实验代码架构和可复现实验流程，不包含我的个人 API key、临时实验日志、API 调试记录或给自己看的分析文档。

尚老师快来救救我！！！
