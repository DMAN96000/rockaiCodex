"""Project-scoped setup actions for the Streamlit dashboard."""
from ..core import Stop
from ..setup_examples import scope_text
from ..regression_setup import RegressionSetup


def setup_button(st, ws, project):
    """The control that opens the setup, beside the message box's other controls. Nothing while the setup is open."""
    key = "regression-setup-" + project["id"]
    if st.session_state.get(key):
        return
    existing = ws.evidence_setup(project)
    label = "Repair regression setup" if existing["code"] == "not_editable" else (
        "Regression testing" if existing["ready"] else "Set up regression testing")
    if st.button(label, key=key + "-open", icon=":material/fact_check:"):
        st.session_state[key] = True
        st.rerun()


def setup_panel(st, ws, project, md):
    """The setup itself, once its control was pressed."""
    project_id = project["id"]
    key = "regression-setup-" + project_id
    if not st.session_state.get(key):
        return
    existing = ws.evidence_setup(project)
    repair = existing["code"] == "not_editable"
    with st.container(border=True):
        st.markdown("**Regression setup · " + md(project["name"]) + "**")
        if st.button("Close setup", key=key + "-close"):
            st.session_state.pop(key)
            st.rerun()
        try:
            service = RegressionSetup(ws, project_id)
            state = service.current()
            phase, report = service.preview(state) if state else ("new", None)
            if state and (state.get("test_review_tree") or state.get("commit")):
                st.info(scope_text(state.get("assertion_scope")))
            if phase in ("active", "registered"):
                if phase == "active":
                    st.success("Registration active. The named smoke example passed on the accepted setup revision.")
                else:
                    st.info("The project moved beyond the verified setup revision. This receipt shows the earlier smoke run.")
                st.code(state["commit"] + "\n" + state["trigger"]["setup"]["method"])
                return
            if phase == "new" and not repair:
                if existing["registered"]:
                    st.info("Existing registration: " + md(", ".join(existing["registered"]))
                            + ". This setup has no verified smoke receipt for it.")
                    return
            if phase in ("new", "stale", "blocked", "running", "interrupted"):
                if phase == "stale":
                    st.warning("The revision or project registration changed. Prepare a fresh proposal.")
                if phase in ("running", "interrupted"):
                    st.warning("Setup did not finish. Prepare a fresh proposal to review and verify.")
                if phase == "blocked":
                    st.warning(md(state["error"]))
                if repair:
                    st.caption("Repair can move a tracked example file out of protected tests while keeping the existing assertions.")
                    if st.button("Prepare repair proposal", key=key + "-prepare-repair"):
                        service.prepare_repair()
                        st.rerun()
                    return
                behavior = st.text_input("What should happen? Describe one expected behavior.", key=key + "-behavior")
                if st.button("Prepare setup proposal", key=key + "-prepare", disabled=not behavior.strip()):
                    service.prepare(behavior)
                    st.rerun()
                return
            if phase == "needs_input" and st.button("Start a different proposal", key=key + "-restart-" + state["id"]):
                service.act(state["id"], "restart", state.get("test_review_tree", state["id"]))
                st.rerun()
            if phase == "needs_input" and not state.get("test_review_tree"):
                answer = st.text_input(md(state["question"]), key=key + "-answer-" + str(len(state["answers"])))
                if st.button("Clarify behavior", disabled=not answer.strip(), key=key + "-clarify"):
                    service.act(state["id"], "answer", answer)
                    st.rerun()
                return
            if phase == "finalizing":
                st.warning("The checks finished, but saving the verified candidate is pending.")
                if st.button("Finish verified setup candidate", key=key + "-finish-" + state["id"]):
                    service.act(state["id"], "finish", state["pending_commit"])
                    st.rerun()
                return
            if phase not in ("needs_input", "ready", "accepted"):
                st.warning("Setup has no completed verification. Inspect the setup run before proceeding.")
                return
            info = state["trigger"]["setup"]
            st.write(md(state["request"]))
            st.caption("Existing assertion " + md(state["anchor"]) + " on start revision " + state["base"])
            if info.get("repair"):
                migration = info["repair"]
                st.write("Move " + md(migration["old"]) + " to " + md(migration["new"]) + ".")
                with st.expander("Named examples to preserve"):
                    st.code("\n".join(migration["methods"]))
            else:
                st.json(state["sample"])
                with st.expander("Inspected project behavior"):
                    st.code(state["implementation"], language="python")
                    st.code(state["assertion"], language="python")
            st.caption("Proposed mandatory check and permanent project scope")
            registration = {"check": info["registration"], "write": info["write"]}
            if "read" in info:
                registration["read"] = info["read"]
            st.json(registration)
            if phase == "needs_input":
                tree = state["test_review_tree"]
                diff = service.repo.diff(state["base"], tree, complete=True)
                if diff:
                    st.code(diff, language="diff")
                else:
                    st.caption("The matching harness and literal example are already tracked on this exact revision.")
                    st.code(service.repo.git("cat-file", "blob", tree + ":" + info["module"]).decode(), language="python")
                st.caption("Approval runs the registered suite on the original revision and this exact candidate tree. " + tree)
                if st.button("Approve this setup candidate to run checks", key=key + "-run-" + state["id"] + tree):
                    service.act(state["id"], "approve", tree)
                    st.rerun()
                return
            if info.get("repair"):
                st.success("All registered examples passed on both revisions and the mandatory test inventory matched.")
            else:
                st.success("The mandatory check passed the original assertion and the named setup example.")
            st.code(info["method"] + "\n" + state["candidate_tree"])
            if phase == "ready":
                if not report["eligible"]:
                    st.warning(md(report["reason"]))
                    return
                st.code(report["diff"], language="diff")
                if st.button("Accept verified setup files", key=key + "-accept-" + report["preview_id"]):
                    service.act(state["id"], "accept", report["preview_id"])
                    st.rerun()
            else:
                st.caption("Files accepted. Activate to use this registration for future project changes.")
                if st.button("Activate reviewed registration", key=key + "-activate-" + state["id"] + state["commit"]):
                    service.act(state["id"], "activate", state["commit"])
                    st.rerun()
        except (Stop, OSError, ValueError) as exc:
            st.error(md(str(exc)))
