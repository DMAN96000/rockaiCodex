"""The fictional initiatives board: the short list a team keeps of what it is working on."""


class Board:
    def __init__(self):
        self.rows = []  # [number, title], in the order they were added

    def save(self, title, number=None):
        """Store an initiative: a new one, or the edited title of the one with this number."""
        number = max((row[0] for row in self.rows), default=0) + 1
        self.rows.append([number, title])
        return number

    def show(self):
        return " | ".join(f"{number} {title}" for number, title in self.rows) or "(empty)"


def play(steps):
    """What the board shows after steps such as "add Kickoff; edit 1 Kickoff v2"."""
    board = Board()
    for step in steps.split(";"):
        action, _, rest = step.strip().partition(" ")
        if action == "add":
            board.save(rest.strip())
        elif action == "edit":
            number, _, title = rest.strip().partition(" ")
            board.save(title.strip(), int(number))
        else:
            return f"error: unknown step {step.strip()!r}"
    return board.show()
