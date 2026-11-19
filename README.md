# 黑白棋 AI · 蒙特卡洛树搜索

人工智能原理作业 1。在 8×8 黑白棋棋盘上用 UCB1 引导蒙特卡洛树搜索（MCTS），实现能与人类对弈的 AI，并比较随机模拟与 Roxanne 模拟的对局表现。

[实验报告](黑白棋.md) · [作业 Notebook](实验1-黑白棋-作业.ipynb) · [32 局原始记录](实验结果.json)

## 快速开始

实验在 Python 3.13.17 上运行。在终端执行以下命令，创建虚拟环境并安装依赖。

```bash
git clone https://github.com/RoyaYe1sLZ/AI-Homework-1.git
cd AI-Homework-1
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Windows PowerShell 可用 `.\.venv\Scripts\Activate.ps1` 激活环境。

| 任务 | 命令 |
| --- | --- |
| 人机对弈 | `python reversi_mcts.py --play` |
| 自动对局 | `python reversi_mcts.py` |
| 运行自动测试 | `python -m unittest -v test_reversi` |
| 复现 32 局对照实验 | `python run_experiments.py --output 实验结果-重跑.json` |

人机对弈时，人执黑先行，AI 执白。输入 `D3` 一类坐标落子，输入 `Q` 退出。自动对局由 MCTS 执黑、Roxanne 执白，终端逐步显示棋盘与终局结果。

### 在 Jupyter 中运行

在虚拟环境中执行 `python -m pip install jupyterlab`，然后运行 `jupyter lab`，在文件列表中打开 [作业 Notebook](实验1-黑白棋-作业.ipynb)。将 `PLAY_INTERACTIVE` 设为 `False` 后可一次运行所有单元格，查看自动演示。

## AI 怎样选出下一步

1. **选择**。用 UCB1 在搜索树中比较候选动作，兼顾已有得分与探索机会。
2. **扩展**。按合法落点创建子节点。当前方无棋可下且对方仍有合法动作时，建立跳过回合的分支。
3. **模拟**。在棋盘副本上走到终局，默认采用 Roxanne 位置优先级，也可在合法落点中均匀随机选择。
4. **回传**。沿路径更新访问次数和奖励，每向上一层就切换黑白双方的计分视角。

搜索结束后，AI 选择根节点下访问次数最多的合法动作。访问次数相同时，选择平均奖励较高的动作。如果来不及完成任何模拟，AI 会随机选择一个合法落点。

## 实验结果

Notebook 的一次固定种子演示中，MCTS 执黑以 **49∶15** 战胜 Roxanne。另做了 32 局对照实验，每组 8 局。各组使用相同的四个种子，AI 在每个种子下各执黑、白一局，对手均为 Roxanne。

| 模拟策略 | 每步模拟次数 | 胜 / 平 / 负 | 平均子差（AI − 对手） | 平均每步耗时（秒） |
| --- | ---: | :---: | ---: | ---: |
| 随机 | 16 | 6 / 0 / 2 | −3.50 | 0.0688 |
| 随机 | 64 | 8 / 0 / 0 | +15.75 | 0.2632 |
| Roxanne | 16 | 8 / 0 / 0 | +7.25 | 0.0645 |
| Roxanne | 64 | 8 / 0 / 0 | +16.50 | 0.2488 |

从每步 16 次增至 64 次后，两种策略的平均子差均提高，平均耗时约为原来的 3.8 至 3.9 倍。这个结果来自每组 8 局、对手固定为 Roxanne 的实验。完整分析和统计口径见[实验报告](黑白棋.md)。

## 项目文件

| 文件 | 用途 |
| --- | --- |
| [黑白棋.md](黑白棋.md) | 实验报告，含规则、实现说明、截图和结果分析 |
| [实验1-黑白棋-作业.ipynb](实验1-黑白棋-作业.ipynb) | 课程作业实现及对局演示 |
| [reversi_mcts.py](reversi_mcts.py) | 棋盘、对局规则、MCTS 玩家和命令行入口 |
| [test_reversi.py](test_reversi.py) | 16 项测试，覆盖翻子、跳过回合、终局、回传和超时等行为 |
| [run_experiments.py](run_experiments.py) | 运行四组对照并保存逐局记录及汇总 |
| [实验结果.json](实验结果.json) | 原始配置、比分、棋谱与耗时 |
| [报告配图](报告配图/) | 初始棋盘与运行结果截图 |
| [requirements.txt](requirements.txt) | 命令行程序的 Python 依赖 |
