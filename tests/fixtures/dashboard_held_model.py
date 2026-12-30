"""The dashboard with a scripted model that answers only once the file ROCKFLOW_TEST_HOLD names is gone, so that a browser
test can look at the page while a task works."""
import os
from pathlib import Path
import runpy
import time

from example.dashboard import scripted

HOLD = Path(os.environ["ROCKFLOW_TEST_HOLD"])

if not hasattr(scripted.PantryModel, "unheld"):
    scripted.PantryModel.unheld = scripted.PantryModel.complete

    def complete(self, *args):
        while HOLD.exists():
            time.sleep(0.1)
        return self.unheld(*args)

    scripted.PantryModel.complete = complete

runpy.run_path(str(Path(__file__).resolve().parents[2] / "rockflow/dashboard/app.py"), run_name="__main__")
