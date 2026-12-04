"""The dashboard, and after each run a note of the uploads Streamlit still holds for the browser session.

For tests/browser_screenshot.py only. It runs the dashboard exactly as its own entry point does, then writes the
names of the files held by the server's upload store, and by this session's widget state, to the file named in
ROCKFLOW_TEST_UPLOAD_PROBE. Nothing in RockFlow reads an upload's name; this test double does, to prove it is gone.
"""
import json
import os
from pathlib import Path

import streamlit as st
from streamlit.runtime.scriptrunner import get_script_run_ctx
from streamlit.runtime.uploaded_file_manager import UploadedFile

from rockflow.dashboard.app import main

try:
    main()
finally:
    context = get_script_run_ctx()
    stored = context.uploaded_file_mgr.file_storage.get(context.session_id, {})
    state = [value for key, value in st.session_state.items() if isinstance(value, UploadedFile)]
    probe = Path(os.environ["ROCKFLOW_TEST_UPLOAD_PROBE"])
    scratch = probe.with_suffix(".tmp")
    scratch.write_text(json.dumps({"stored": sorted(record.name for record in stored.values()),
                                   "state": sorted(upload.name for upload in state)}), encoding="utf-8")
    os.replace(scratch, probe)
