"""规则、UCT、收益视角、pass、超时和完整游戏回归测试。"""
import contextlib
import io
import random
import unittest
from copy import deepcopy
from time import perf_counter
from unittest.mock import patch
from reversi_mcts import ReversiBoard, Game, HumanPlayer, TreeNode, SilentGame, RandomPlayer, AIPlayer, oppo


def pass_board():
    b = ReversiBoard()
    b._board = [list('XXXXXXXX') for _ in range(8)]
    b._board[0][:2] = ['.', 'O']
    return b


class ReversiTests(unittest.TestCase):
    def test_initial_flip_undo(self):
        b = ReversiBoard(); before = deepcopy(b._board)
        self.assertEqual(set(b.get_legal_actions('X')), {'D3', 'C4', 'F5', 'E6'})
        flips = b._move('D3', 'X')
        self.assertEqual(flips, ['D4'])
        self.assertEqual((b.count('X'), b.count('O')), (4, 1))
        b.backpropagation('D3', flips, 'X')
        self.assertEqual(b._board, before)

    def test_eight_directions(self):
        b = ReversiBoard(); b._board = [['.'] * 8 for _ in range(8)]
        for dr, dc in [(-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1)]:
            b._board[3+dr][3+dc] = 'O'; b._board[3+2*dr][3+2*dc] = 'X'
        self.assertEqual(len(b._move('D4', 'X')), 8)
        self.assertEqual((b.count('X'), b.count('O')), (17, 0))

    def test_illegal_moves(self):
        b = ReversiBoard(); before = deepcopy(b._board)
        for move in ['A1', 'D4', (-1, 0)]: self.assertFalse(b._move(move, 'X'))
        self.assertEqual(b._board, before)

    def test_ucb_and_unvisited(self):
        ai = AIPlayer('X', seed=1); root = TreeNode(None, 'X'); root.n = 20
        for move, wins in [('D3', 8), ('C4', 2)]:
            c = TreeNode(root, 'O'); c.n = 10; c.w = wins; root.child[move] = c
        b = ReversiBoard()
        self.assertIs(ai.select(root, b), root.child['D3'])
        self.assertEqual(b._board[2][3], 'X')
        root.child['C4'].n = 0
        self.assertIs(ai.select(root, ReversiBoard()), root.child['C4'])

    def test_ucb_exploration(self):
        ai = AIPlayer('X', seed=1); root = TreeNode(None, 'X'); root.n = 101
        for move, visits, wins in [('D3', 100, 90), ('C4', 1, 0)]:
            c = TreeNode(root, 'O'); c.n = visits; c.w = wins; root.child[move] = c
        self.assertIs(ai.select(root, ReversiBoard()), root.child['C4'])

    def test_expand_pass_terminal(self):
        ai = AIPlayer('X'); root = TreeNode(None, 'X'); ai.expand(root, ReversiBoard())
        self.assertEqual(set(root.child), {'D3', 'C4', 'F5', 'E6'})
        b = pass_board(); node = TreeNode(None, 'O'); ai.expand(node, b)
        self.assertEqual(list(node.child), [None]); self.assertEqual(node.child[None].color, 'X')
        before = deepcopy(b._board)
        self.assertIs(ai.select(node, b), node.child[None]); self.assertEqual(b._board, before)
        b._move('A1', 'X'); terminal = TreeNode(None, 'O'); ai.expand(terminal, b)
        self.assertEqual(terminal.child, {})

    def test_backprop_perspective_and_draw(self):
        root = TreeNode(None, 'X'); child = TreeNode(root, 'O'); leaf = TreeNode(child, 'X')
        AIPlayer('X').back_prop(leaf, 1)
        self.assertEqual([(n.n,n.w) for n in [leaf,child,root]], [(1,1),(1,0),(1,1)])
        AIPlayer('X').back_prop(leaf, .5)
        self.assertEqual([(n.n,n.w) for n in [leaf,child,root]], [(2,1.5),(2,.5),(2,1.5)])

    def test_simulate_pass_no_mutation(self):
        for color in ['X','O']:
            b = pass_board(); before = deepcopy(b._board)
            self.assertEqual(AIPlayer(color).simulate(TreeNode(None,color),b), (0,64))
            self.assertEqual(b._board,before)

    def test_simulate_correct_starting_player(self):
        ai = AIPlayer('O',seed=1); seen = []; original = ai.sim_white.get_move
        def record(b):
            seen.append(b.count('.')); return original(b)
        ai.sim_white.get_move = record
        ai.simulate(TreeNode(None,'O'), ReversiBoard())
        self.assertEqual(seen[0],60)

    def test_terminal_draw_with_empty_spaces(self):
        b = ReversiBoard(); b._board = [['.']*8 for _ in range(8)]
        b._board[0][0]='X'; b._board[7][7]='O'; ai=AIPlayer('X')
        self.assertIsNone(ai.get_move(b))
        self.assertEqual(ai.simulate(TreeNode(None,'X'),b),(2,0))

    def test_small_budget_legal_no_mutation(self):
        for budget in [0,.01,.1]:
            b=ReversiBoard(); before=deepcopy(b._board); ai=AIPlayer('X',time_limit=budget,seed=8)
            start=perf_counter(); move=ai.get_move(b)
            self.assertLess(perf_counter()-start,1)
            self.assertIn(move,list(b.get_legal_actions('X'))); self.assertEqual(b._board,before)
        self.assertIsNone(AIPlayer('O').get_move(pass_board()))

    def test_deadline_discards_incomplete_simulation(self):
        ai=AIPlayer('X',seed=1)
        with patch.object(ai,'simulate',side_effect=TimeoutError):
            self.assertIn(ai.get_move(ReversiBoard()),['D3','C4','F5','E6'])
        self.assertEqual(ai.last_iterations,0); self.assertEqual(ai.last_root.n,0)
        with self.assertRaises(TimeoutError):
            SilentGame(RandomPlayer('X'),RandomPlayer('O'),deadline=0).run()

    def test_reproducibility_tree_counts(self):
        results=[]
        for _ in range(2):
            ai=AIPlayer('X',time_limit=55,max_iterations=12,seed=2026)
            move=ai.get_move(ReversiBoard())
            self.assertEqual(ai.last_iterations,12); self.assertEqual(ai.last_root.n,12)
            self.assertEqual(sum(c.n for c in ai.last_root.child.values()),12)
            results.append((move,[(k,c.n,c.w) for k,c in ai.last_root.child.items()]))
        self.assertEqual(results[0],results[1])

    def test_forced_win_both_colors(self):
        for color in ['X','O']:
            b=pass_board()
            if color=='O': b._board=[[oppo(c) if c!='.' else '.' for c in row] for row in b._board]
            ai=AIPlayer(color,max_iterations=8,seed=1)
            self.assertEqual(ai.get_move(b),'A1')
            c=ai.last_root.child['A1']; self.assertEqual(c.w,c.n)

    def test_game_constructor_reset_and_human_input(self):
        black,white=RandomPlayer('X'),RandomPlayer('O'); game=Game(black,white)
        game.board._move('D3','X'); game.game_init()
        self.assertIs(game.black_player,black); self.assertEqual(game.board.count('.'),60)
        game.board=pass_board()
        with contextlib.redirect_stdout(io.StringIO()): self.assertEqual(game.run(),('black_win',64))
        with patch('builtins.input',side_effect=['','a',' d3 ']),contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(HumanPlayer('X').get_move(ReversiBoard()),'D3')

    def test_complete_game(self):
        b=ReversiBoard(); players={'X':AIPlayer('X',time_limit=55,max_iterations=4,seed=20),
                                  'O':RandomPlayer('O',random.Random(21))}
        color='X'; moves=0; passes=0
        while passes<2:
            legal=list(b.get_legal_actions(color))
            if legal:
                before=deepcopy(b._board); action=players[color].get_move(b)
                self.assertIn(action,legal); self.assertEqual(b._board,before)
                self.assertTrue(b._move(action,color)); moves+=1; passes=0
                self.assertLessEqual(moves,60)
            else: passes+=1
            color=oppo(color)
        self.assertEqual(b.count('X')+b.count('O'),moves+4)
        self.assertIn(b.get_winner()[0],[0,1,2])

if __name__=='__main__': unittest.main(verbosity=2)
