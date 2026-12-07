import unittest

from initiatives.board import Board, play


class BoardTest(unittest.TestCase):
    def test_new_initiatives_are_numbered_in_order(self):
        board = Board()
        self.assertEqual([board.save("Kickoff"), board.save("Launch")], [1, 2])
        self.assertEqual(board.show(), "1 Kickoff | 2 Launch")

    def test_an_empty_board_says_so(self):
        self.assertEqual(play(""), "error: unknown step ''")
        self.assertEqual(Board().show(), "(empty)")

    def test_an_unknown_step_is_reported(self):
        self.assertEqual(play("add Kickoff; archive 1"), "error: unknown step 'archive 1'")
