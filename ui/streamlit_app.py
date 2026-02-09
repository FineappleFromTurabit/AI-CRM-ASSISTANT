import streamlit as st
import requests
import pandas as pd

API_URL = "http://localhost:8000/chat"

# --------------------------------------------------
# PAGE CONFIG
# --------------------------------------------------
st.set_page_config(
    page_title="AI CRM Assistant",
    page_icon="🤖",
    layout="wide"
)

st.title("🤖 AI CRM Assistant")

# --------------------------------------------------
# SESSION STATE
# --------------------------------------------------
if "messages" not in st.session_state:
    st.session_state.messages = []

# --------------------------------------------------
# CHAT INPUT
# --------------------------------------------------
user_input = st.chat_input("Ask something...")

if user_input:
    st.session_state.messages.append(("user", user_input))

    try:
        res = requests.post(
            API_URL,
            json={"message": user_input},
            timeout=15
        )
        payload = res.json()
        reply = payload.get("reply")
    except Exception:
        reply = {"type": "error", "message": "Backend not reachable"}

    st.session_state.messages.append(("assistant", reply))


# --------------------------------------------------
# RENDER UI
# --------------------------------------------------
for role, msg in st.session_state.messages:

    # -----------------------------
    # USER MESSAGE
    # -----------------------------
    if role == "user":
        st.chat_message("user").write(msg)
        continue

    # -----------------------------
    # TICKETS TABLE (STYLISH)
    # -----------------------------
    if isinstance(msg, dict) and msg.get("type") == "tickets":
        df = pd.DataFrame(msg["data"])

        if df.empty:
            st.warning("No tickets found.")
            continue

        # Rename columns
        df = df.rename(columns={
            "hubspot_id": "ID",
            "title": "Title",
            "priority": "Priority",
            "status": "Status",
            "created_at": "Created At"
        })

        # Normalize Priority
        df["Priority"] = (
            df["Priority"]
            .fillna("Medium")
            .str.capitalize()
        )

        # Normalize Status
        df["Status"] = df["Status"].replace({
            "1": "Open",
            "2": "InProgress",
            "4": "Closed"
        })

        # Optional: reorder columns
        preferred_order = ["ID", "Title", "Priority", "Status"]
        df = df[[c for c in preferred_order if c in df.columns ]]
        
        st.subheader("📋 Support Tickets")
        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True
        )
        continue

    # -----------------------------
    # SUCCESS MESSAGE
    # -----------------------------
    if isinstance(msg, str) and msg.startswith("✅"):
        st.success(msg)
        continue

    # -----------------------------
    # WARNING / ERROR
    # -----------------------------
    if isinstance(msg, dict) and msg.get("type") == "error":
        st.error(msg.get("message", "Something went wrong"))
        continue

    if isinstance(msg, str) and msg.startswith(("⚠️", "Please")):
        st.warning(msg)
        continue

    # -----------------------------
    # NORMAL ASSISTANT MESSAGE
    # -----------------------------
    st.chat_message("assistant").write(msg)
