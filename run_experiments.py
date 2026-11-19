"""固定种子、交换先后手，比较模拟策略与搜索次数；逐步验证合法性。"""
import argparse
import json
import platform
import random
from copy import deepcopy
from pathlib import Path
from time import perf_counter
from reversi_mcts import AIPlayer, ReversiBoard, RoxannePlayer, oppo


def play(policy, iterations, seed, ai_color):
    ai = AIPlayer(ai_color, time_limit=55, max_iterations=iterations,
                  rollout_policy=policy, seed=seed)
    rival = RoxannePlayer(oppo(ai_color), rng=random.Random(seed + 10000))
    players = {ai_color: ai, oppo(ai_color): rival}
    board = ReversiBoard(); color = 'X'; passes = 0; trace = []; costs = []
    total_iterations = 0; cutoffs = 0
    while passes < 2:
        legal = list(board.get_legal_actions(color))
        if not legal:
            trace.append({'color': color, 'action': None})
            passes += 1
        else:
            before = deepcopy(board._board)
            start = perf_counter(); action = players[color].get_move(board); elapsed = perf_counter()-start
            if board._board != before or action not in legal or elapsed >= 60:
                raise AssertionError('棋盘篡改、非法落子或超时')
            if color == ai_color:
                costs.append(elapsed); total_iterations += ai.last_iterations
                cutoffs += int(ai.last_iterations < iterations)
            assert board._move(action, color)
            trace.append({'color': color, 'action': action})
            passes = 0
        color = oppo(color)
        assert len(trace) <= 124
    winner, diff = board.get_winner()
    outcome = 'draw' if winner == 2 else ('win' if ['X','O'][winner] == ai_color else 'loss')
    return dict(policy=policy, iterations=iterations, seed=seed, ai_color=ai_color,
                outcome=outcome, black=board.count('X'), white=board.count('O'),
                ai_disc_margin=board.count(ai_color)-board.count(oppo(ai_color)),
                moves=sum(t['action'] is not None for t in trace),
                passes=sum(t['action'] is None for t in trace),
                ai_total_seconds=sum(costs), ai_moves=len(costs), max_move_seconds=max(costs),
                total_iterations=total_iterations, budget_cutoffs=cutoffs,
                final_board=[''.join(row) for row in board._board], trace=trace)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output', default='实验结果.json')
    args=parser.parse_args()
    games=[]; summary=[]
    for policy in ['random','roxanne']:
        for iterations in [16,64]:
            group=[]
            for seed in [101,102,103,104]:
                for color in ['X','O']:
                    r=play(policy,iterations,seed,color); games.append(r); group.append(r)
                    print(f'{policy:7} simulations={iterations} seed={seed} AI={color}: {r["outcome"]} {r["black"]}:{r["white"]}',flush=True)
            wins=sum(g['outcome']=='win' for g in group); draws=sum(g['outcome']=='draw' for g in group)
            summary.append(dict(policy=policy,iterations=iterations,games=len(group),wins=wins,draws=draws,
                                losses=len(group)-wins-draws,win_rate=wins/len(group),
                                score_rate=(wins+.5*draws)/len(group),
                                mean_disc_margin=sum(g['ai_disc_margin'] for g in group)/len(group),
                                mean_move_seconds=sum(g['ai_total_seconds'] for g in group)/sum(g['ai_moves'] for g in group),
                                max_move_seconds=max(g['max_move_seconds'] for g in group),
                                budget_cutoffs=sum(g['budget_cutoffs'] for g in group)))
    result={'environment':{'python':platform.python_version(),'platform':platform.platform()},
            'design':{'opponent':'RoxannePlayer','seeds':[101,102,103,104],
                      'colors':['X','O'],'exploration':'sqrt(2)','per_move_safety_budget_seconds':55,
                      'note':'终局连续两次 pass 也计入 passes；胜率为胜局数/总局数。'},
            'summary':summary,'games':games}
    Path(args.output).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(summary,ensure_ascii=False,indent=2))

if __name__=='__main__': main()
