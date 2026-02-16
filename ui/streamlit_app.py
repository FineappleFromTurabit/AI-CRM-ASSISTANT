import streamlit as st
import requests
import pandas as pd
import redis
# --------------------------------------------------
# CONFIG
# --------------------------------------------------
st.set_page_config(
    page_title="AI CRM Assistant",
    page_icon="🤖",
    layout="wide"
)

LOGIN_URL = "http://192.168.1.107:8000/login"
CHAT_API_URL = "http://localhost:8005/chat"

# --------------------------------------------------
# SESSION STATE INIT
# --------------------------------------------------
if "token" not in st.session_state:
    st.session_state.token = None

if "user" not in st.session_state:
    st.session_state.user = None

if "messages" not in st.session_state:
    st.session_state.messages = []

# --------------------------------------------------
# SIDEBAR NAVIGATION
# --------------------------------------------------


# Optional user info
if st.session_state.token:
    st.sidebar.success("Logged in")
    if st.sidebar.button("Logout"):
        st.session_state.token = None
        st.session_state.user = None
        st.session_state.messages = []
        st.rerun()

# --------------------------------------------------
# LOGIN PAGE
# --------------------------------------------------
if not st.session_state.token:


    st.title("🔐 Login")

    email = st.text_input("Email")
    password = st.text_input("Password", type="password")

    if st.button("Login"):
        if not email or not password:
            st.warning("Please enter email and password")
        else:
            try:
                res = requests.post(
                    LOGIN_URL,
                    json={"email": email, "password": password},
                    timeout=10
                )

                if res.status_code == 200:
                    data = res.json()
                    st.session_state.token = data["token"]

                    st.session_state.user = data["user"]
                    st.success("Login successful!")
                    st.rerun()
                    
                    
                else:
                    st.error(res.text)

            except Exception as e:
                st.error(f"Login failed: {e}")

# --------------------------------------------------
# CHATBOT PAGE
# --------------------------------------------------
else:

    # Auth guard
    if not st.session_state.token:
        st.warning("⚠️ Please login first to access the chatbot.")
        st.stop()

    st.title("🤖 AI CRM Assistant")
    st.sidebar.subheader(f"Welcome, {st.session_state.user['name']}! ({st.session_state.user['mail']})")
    st.sidebar.write(f"Role: {st.session_state.user['role']}")
    headers = {
        "Authorization": f"Bearer {st.session_state.token}"
    }
    # Chat input
    user_input = st.chat_input("Ask something...")

    if user_input:
        st.session_state.messages.append(("user", user_input))

        try:
            res = requests.post(
                CHAT_API_URL,
                json={"message": user_input},
                headers=headers,
                timeout=200
            )


            if res.status_code != 200:
                reply = {
                    "type": "error",
                    "message": f"Backend error: {res.status_code}"
                }
            else:
                payload = res.json()
                reply = payload.get("reply")

        except requests.exceptions.RequestException as e:
            reply = {
                "type": "error",
                "message": f"Connection error: {str(e)}"
            }


        st.session_state.messages.append(("assistant", reply))

    # --------------------------------------------------
    # RENDER CHAT
    # --------------------------------------------------
    for role, msg in st.session_state.messages:

        if role == "user":
            st.chat_message("user").write(msg)
            continue

        # Tickets table
        if isinstance(msg, dict) and msg.get("type") == "tickets":
            df = pd.DataFrame(msg["data"])

            if df.empty:
                st.warning("No tickets found.")
                continue

            df = df.rename(columns={
                "hubspot_id": "ID",
                "title": "Title",
                "priority": "Priority",
                "status": "Status",
                "created_at": "Created At"
            })

            df["Priority"] = df["Priority"].fillna("Medium").str.capitalize()
            df["Status"] = df["Status"].replace({
                "1": "Open",
                "2": "In Progress",
                "4": "Closed"
            })

            st.dataframe(df, use_container_width=True, hide_index=True)
            continue

        # Error message

        
        if isinstance(msg, dict) and msg.get("type") == "workload":

            data = msg["data"]
            tickets = data.get("tickets", [])

            rows = []
            for t in tickets:
                props = t["properties"]

                rows.append({
                    "ID": t["id"],
                    "Title": props.get("subject"),
                   
                    "Priority": props.get("hs_ticket_priority"),
                    "Status": props.get("hs_pipeline_stage"),
                    "Created": props.get("createdate")
                })

            df = pd.DataFrame(rows)

            if df.empty:
                st.warning("No tickets assigned to this agent.")
            else:
                df["Priority"] = df["Priority"].fillna("Medium").str.capitalize()

                df["Status"] = df["Status"].replace({
                    "1": "Open",
                    "2": "In Progress",
                    "4": "Closed"
                })

                st.subheader("🎯 Assigned Tickets")
                st.dataframe(df, use_container_width=True, hide_index=True)

            continue
        if isinstance(msg, dict) and msg.get("type") == "error":
            st.error(msg.get("message", "Something went wrong"))
            continue

        # Normal assistant text
        st.chat_message("assistant").write(msg)
