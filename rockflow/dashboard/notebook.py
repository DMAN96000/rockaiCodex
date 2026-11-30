"""The notebook entry point, and a working copy of it that a notebook platform may freely edit.

Notebook platforms save execution counts, outputs and metadata into the notebook they open. Opening
the tracked `rockflow_dashboard.ipynb` would therefore change the repository. `write_notebook(DIR)`
writes an untracked working copy instead: `rockflow_dashboard.local.ipynb`, ignored by Git when it
sits in the checkout. This module needs no Streamlit.
"""
import json
from pathlib import Path

SOURCE = ["from rockflow.dashboard.app import main\n", "\n", "main()"]
TRACKED = "rockflow_dashboard.ipynb"
WORKING_COPY = "rockflow_dashboard.local.ipynb"


def notebook_text():
    """The two-line entry point as a notebook with no outputs: the tracked file is exactly this text."""
    notebook = {"cells": [{"cell_type": "code", "execution_count": None, "id": "rockflow-dashboard", "metadata": {},
                           "outputs": [], "source": SOURCE}],
                "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                             "language_info": {"name": "python"}},
                "nbformat": 4, "nbformat_minor": 5}
    return json.dumps(notebook, indent=1) + "\n"


def write_notebook(directory):
    """Write DIR/rockflow_dashboard.local.ipynb unless it exists. A platform may have saved into it: keep that."""
    target = Path(directory).expanduser().resolve() / WORKING_COPY
    if target.exists():
        return target, False
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(notebook_text(), encoding="utf-8")
    return target, True
