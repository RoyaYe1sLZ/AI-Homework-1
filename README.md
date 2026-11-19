# AI 作业 1 · 黑白棋 MCTS 实验

用 UCB1 蒙特卡洛树搜索实现黑白棋玩家，并比较随机模拟与 Roxanne 模拟在不同搜索次数下的对局表现。实现、截图和结果分析见 [实验报告](黑白棋.md)。

- [作业 Notebook](实验1-黑白棋-作业.ipynb)
- [32 局对照实验原始记录](实验结果.json)

在 Python 环境中安装依赖，然后运行测试或人机对弈。

```bash
python3 -m pip install -r requirements.txt
python3 -m unittest -v test_reversi
python3 reversi_mcts.py --play
```

人机对弈中，人执黑、AI 执白，输入 `Q` 退出。复现实验可运行 `python3 run_experiments.py --output 实验结果-重跑.json`。
