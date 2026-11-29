import json
from pathlib import Path


def create(title, today):
    return {"title": title, "created": today, "status": "open", "waiting_on": ""}


def reopen(item, today):
    item.update(status="open", created=today)


def view(item):
    return f"{item['title']} | {item['status']}"


if __name__ == "__main__":
    for row in json.loads(Path(__file__).with_name("items.json").read_text()):
        print(view(row))
