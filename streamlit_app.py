import os
from pathlib import Path
import streamlit as st
from app.memory.store import MemoryStore

st.set_page_config(page_title="Personalized Learning Coach", page_icon="🎓", layout="wide")
st.title("🎓 Personalized Learning Resource Discovery")
st.caption("Five-agent learning assistant · Individual learner accounts · Persistent progress")

memory = MemoryStore()

def configured_secret(name, default=""):
    try:
        return str(st.secrets.get(name, os.getenv(name, default)))
    except Exception:
        return os.getenv(name, default)

def show_auth():
    st.subheader("Learner account")
    login_tab, register_tab = st.tabs(["Sign in", "Create account"])
    with login_tab:
        with st.form("login_form"):
            username = st.text_input("Username", key="login_username")
            password = st.text_input("Password", type="password", key="login_password")
            submitted = st.form_submit_button("Sign in", type="primary")
        if submitted:
            if memory.authenticate(username, password):
                st.session_state["learner_id"] = username.strip().lower()
                st.rerun()
            else:
                st.error("Incorrect username or password.")
    with register_tab:
        with st.form("register_form"):
            new_username = st.text_input("Choose a username", key="register_username")
            new_password = st.text_input("Choose a password (8+ characters)", type="password")
            confirm = st.text_input("Confirm password", type="password")
            create = st.form_submit_button("Create account")
        if create:
            if new_password != confirm:
                st.error("Passwords do not match.")
            else:
                ok, msg = memory.register(new_username, new_password)
                (st.success if ok else st.error)(msg)

if "learner_id" not in st.session_state:
    show_auth()
    st.stop()

learner_id = st.session_state["learner_id"]
saved_profile, saved_summary = memory.get(learner_id)

with st.sidebar:
    st.header(f"Welcome, {learner_id}")
    if st.button("Sign out"):
        del st.session_state["learner_id"]
        st.rerun()
    st.divider()
    st.header("Backend configuration")
    from app.core.config import GROQ_API_KEY, YOUTUBE_API_KEY, GITHUB_TOKEN, TAVILY_API_KEY
    st.caption("API credentials are loaded server-side from Colab Secrets. They are not entered or displayed in this interface.")
    st.write("LLM (Groq):", "Configured" if GROQ_API_KEY else "Missing")
    st.write("YouTube search:", "Configured" if YOUTUBE_API_KEY else "Not configured")
    st.write("GitHub search:", "Configured" if GITHUB_TOKEN else "Public API (no token)")
    st.write("Web search (Tavily):", "Configured" if TAVILY_API_KEY else "Missing")
    st.caption("To change credentials, edit Colab → Secrets, then restart the Streamlit process.")

new_tab, history_tab, profile_tab = st.tabs(["Build a learning roadmap", "My learning history", "My profile"])

with new_tab:
    st.subheader("What do you want to learn?")
    with st.form("learning_request"):
        goal = st.text_area("Learning goal", placeholder="Example: Learn retrieval-augmented generation with LlamaIndex.")
        level = st.selectbox("Current level", ["beginner", "intermediate", "advanced"],
                             index=["beginner","intermediate","advanced"].index(saved_profile.get("current_level","beginner"))
                             if saved_profile.get("current_level") in ["beginner","intermediate","advanced"] else 0)
        language = st.selectbox("Preferred language", ["English", "Arabic", "Other"],
                                index=["English","Arabic","Other"].index(saved_profile.get("preferences",{}).get("language","English"))
                                if saved_profile.get("preferences",{}).get("language") in ["English","Arabic","Other"] else 0)
        budget = st.selectbox("Budget preference", ["Free resources only", "Free first; paid if clearly better"])
        platforms = st.multiselect("Search platforms", ["huggingface","github","youtube","web"],
                                   default=["huggingface","github","youtube","web"])
        submitted = st.form_submit_button("Build my learning roadmap", type="primary")

    if submitted:
        if not goal.strip():
            st.error("Please enter a learning goal.")
            st.stop()
        from app.core.config import GROQ_API_KEY, YOUTUBE_API_KEY, TAVILY_API_KEY
        if not GROQ_API_KEY:
            st.error("GROQ_API_KEY is missing. Add it in Colab Secrets, then restart the Streamlit process.")
            st.stop()

        from app.core.logging_config import setup_logging
        from app.core.workflow import LearningWorkflow
        setup_logging()
        prefs = {"budget": "free_only" if budget == "Free resources only" else "free_first",
                 "platforms": platforms, "language": language,
                 "resource_types": ["tutorial","course","documentation","project","video"]}
        status = st.status("Starting your five-agent workflow...", expanded=True)
        try:
            status.write("Agent 1: retrieving your profile and compressed learning memory")
            workflow = LearningWorkflow()
            status.write("Agents 2–3: searching platforms, evaluating and retrying if needed")
            result = workflow.run(learner_id, goal.strip(), level, prefs)
            memory.save_roadmap(learner_id, result["roadmap"])
            status.write("Agents 4–5: ranking resources and generating your learning path")
            status.update(label="Roadmap saved to your learner account", state="complete", expanded=False)
            st.session_state["active_run_id"] = result["roadmap"]["run_id"]
            st.success("Your roadmap and progress tracker have been saved.")
            st.markdown(result["roadmap_markdown"])
            c1,c2,c3 = st.columns(3)
            c1.metric("Approved resources",len(result["roadmap"]["ranked_resources"]))
            c2.metric("Search cycles",result["roadmap"]["search_cycles"])
            c3.metric("Learning stages",len(result["roadmap"]["stages"]))
            resources = result["roadmap"]["ranked_resources"]
            if resources:
                st.dataframe(resources,use_container_width=True)
            else:
                st.error("No resources were returned by the selected search platforms. Open the run diagnostics below to see which platform failed or returned zero results.")
            csv_path=Path(result["artifacts"]["csv"])
            json_path=Path(result["artifacts"]["json"])
            c1,c2=st.columns(2)
            c1.download_button("Download resources CSV",csv_path.read_bytes(),file_name=csv_path.name,mime="text/csv")
            c2.download_button("Download roadmap JSON",json_path.read_bytes(),file_name=json_path.name,mime="application/json")
            with st.expander("Evaluation report and run details"):
                st.json(result["roadmap"]["evaluation_report"])
                st.write("Run ID:",result["roadmap"]["run_id"])
                st.write("Log file:",result["artifacts"]["log"])
                st.code(Path(result["artifacts"]["log"]).read_text(encoding="utf-8")[-12000:] if Path(result["artifacts"]["log"]).exists() else "No log file found.")
        except Exception as exc:
            status.update(label="Workflow failed",state="error")
            st.exception(exc)

with history_tab:
    st.subheader("Your saved learning journeys")
    history = memory.history(learner_id)
    if not history:
        st.info("No learning roadmaps yet. Build your first roadmap in the previous tab.")
    else:
        options = {f'{h["created"][:10]} · {h["goal"][:75]} · {h["run_id"]}':h["run_id"] for h in history}
        selected_label = st.selectbox("Choose a saved roadmap", list(options.keys()))
        run_id = options[selected_label]
        roadmap = memory.get_roadmap(learner_id, run_id)
        progress = memory.progress(learner_id, run_id)
        stages = roadmap.get("stages", [])
        done = sum(progress.get(i,False) for i in range(len(stages)))
        st.progress(done / max(1,len(stages)), text=f"{done} of {len(stages)} stages completed")
        st.markdown(f"**Goal:** {roadmap['learner'].get('objective','')}")
        st.markdown("### Your stage checklist")
        for i, stage in enumerate(stages):
            checked = st.checkbox(stage.get("title",f"Stage {i+1}"),
                                  value=progress.get(i,False), key=f"stage_{learner_id}_{run_id}_{i}")
            if checked != progress.get(i,False):
                memory.set_stage_completed(learner_id,run_id,i,checked)
                st.rerun()
            with st.expander("View stage details"):
                st.write(stage.get("objective",""))
                st.write("Estimated hours:",stage.get("estimated_hours","Unknown"))
                for task in stage.get("practice_tasks",[]):
                    st.markdown(f"- {task}")
                for url in stage.get("resource_urls",[]):
                    st.markdown(f"- {url}")
        with st.expander("Saved roadmap JSON"):
            st.json(roadmap)

with profile_tab:
    st.subheader("Your learner profile")
    st.write("**Learner account:**", learner_id)
    if saved_profile:
        st.write("**Learning subject:**", saved_profile.get("subject","Not set"))
        st.write("**Current level:**", saved_profile.get("current_level","Not set"))
        st.write("**Known topics:**", ", ".join(saved_profile.get("known_topics",[])) or "Not recorded yet")
        st.write("**Knowledge gaps:**", ", ".join(saved_profile.get("knowledge_gaps",[])) or "Not recorded yet")
        st.write("**Preferences:**")
        st.json(saved_profile.get("preferences",{}))
    else:
        st.info("Your profile will be built after your first roadmap.")
    st.write("**Compressed memory summary**")
    st.caption(saved_summary or "No memory summary yet.")
    st.metric("Saved learning journeys",len(memory.history(learner_id)))

st.divider()
st.caption("Each account has separate profile, compressed memory, roadmap history and completion progress. Passwords are stored as salted PBKDF2 hashes.")
