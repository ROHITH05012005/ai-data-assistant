import time
import streamlit as st
import os

# Custom CSS for Premium Look
st.markdown("""
<style>
    .main {
        background-color: #f8fafc;
    }
    .stChatFloatingInputContainer {
        bottom: 20px;
    }
    .stChatMessage {
        border-radius: 15px;
        padding: 15px;
        margin-bottom: 15px;
    }
    .stSidebar {
        background-color: #ffffff;
        border-right: 1px solid #e2e8f0;
    }
    .stButton button {
        border-radius: 8px;
    }
</style>
""", unsafe_allow_html=True)
from vanna_calls import (
    generate_sql_cached,
    run_sql_cached,
    is_sql_valid_cached,
    generate_summary_cached
)

# Use a cleaner emoji-based avatar to avoid broken image links
avatar_url = "🤖" 

st.set_page_config(layout="wide")


def set_question(question):
    if question:
        st.session_state["messages"].append({"role": "user", "content": question})
    st.session_state["my_question"] = question


# Initialize chat history
if "messages" not in st.session_state:
    st.session_state["messages"] = []

st.sidebar.title("📁 Database Manager")
uploaded_file = st.sidebar.file_uploader("Upload a SQLite database", type=["sqlite", "db"])

if uploaded_file is not None:
    # Save the uploaded file
    if not os.path.exists("uploads"):
        os.makedirs("uploads")
    
    db_path = os.path.join("uploads", uploaded_file.name)
    with open(db_path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    
    if st.session_state.get("db_path") != db_path:
        st.session_state["db_path"] = db_path
        st.session_state["new_db_uploaded"] = True
        st.rerun()
else:
    if "db_path" not in st.session_state:
        st.session_state["db_path"] = None

if st.session_state["db_path"] is None:
    st.title("AI Data Assistant")
    st.info("👋 Welcome! Please upload a SQLite database (.sqlite or .db) in the sidebar to begin your analysis.")
    st.stop()

current_db = st.session_state["db_path"]
st.sidebar.success(f"Active: {os.path.basename(current_db)}")

# Setup Vanna with current DB
from vanna_calls import setup_vanna, train_from_db
vn = setup_vanna(db_path=current_db)

# Auto-train if new DB
if st.session_state.get("new_db_uploaded", False):
    with st.spinner(f"Analyzing {os.path.basename(current_db)}..."):
        train_from_db(vn, current_db)
        st.session_state["new_db_uploaded"] = False
        st.sidebar.info("Database analyzed & ready!")

st.sidebar.divider()
st.sidebar.title("⚙️ Output Settings")
st.sidebar.checkbox("Show SQL", value=True, key="show_sql")
st.sidebar.checkbox("Show Table", value=True, key="show_table")
st.sidebar.checkbox("Show Summary", value=True, key="show_summary")

def clear_chat():
    st.session_state["messages"] = []
    st.session_state["my_question"] = None

st.sidebar.button("Reset Chat", on_click=clear_chat, use_container_width=True)

st.title("AI Data Assistant")

# Define Tabs
tab1, tab2 = st.tabs(["💬 Chat AI", "🔍 Data Explorer"])

with tab1:
    # 1. Display chat history
    for message in st.session_state["messages"]:
        with st.chat_message(message["role"], avatar=avatar_url if message["role"] == "assistant" else None):
            st.markdown(message["content"])
            if "sql" in message and st.session_state.get("show_sql", True):
                st.code(message["sql"], language="sql")
            if "df" in message and st.session_state.get("show_table", True):
                st.dataframe(message["df"])
            if "summary" in message and st.session_state.get("show_summary", True):
                st.write(message["summary"])

    # 2. Get new input
    prompt = st.chat_input("Ask about your data...")
    if prompt:
        # Add user message to history
        st.session_state["messages"].append({"role": "user", "content": prompt})
        # Note: We don't display it here manually, st.rerun() will handle it in the history loop
        
        # We need to process the response
        with st.chat_message("assistant", avatar=avatar_url):
            sql = generate_sql_cached(question=prompt, db_path=current_db)
            if sql and is_sql_valid_cached(sql=sql, db_path=current_db):
                response_data = {"role": "assistant", "content": "Here are the results:"}
                
                if st.session_state.get("show_sql", True):
                    st.code(sql, language="sql")
                    response_data["sql"] = sql
                
                df = run_sql_cached(sql=sql, db_path=current_db)
                if df is not None:
                    if st.session_state.get("show_table", True):
                        st.dataframe(df)
                        response_data["df"] = df
                    
                    if st.session_state.get("show_summary", True):
                        summary = generate_summary_cached(question=prompt, df=df, db_path=current_db)
                        if summary:
                            st.write(summary)
                            response_data["summary"] = summary
                    
                    st.session_state["messages"].append(response_data)
                else:
                    msg = "I wasn't able to retrieve data for that query."
                    st.error(msg)
                    st.session_state["messages"].append({"role": "assistant", "content": msg})
            else:
                msg = "I'm sorry, I couldn't generate a valid SQL query for that question."
                st.error(msg)
                st.session_state["messages"].append({"role": "assistant", "content": msg})
        
        st.rerun()

with tab2:
    st.header("🔍 Database Explorer")
    st.write("Browse your data tables directly without writing any queries.")
    
    # Fetch all table names
    try:
        table_df = run_sql_cached("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';", db_path=current_db)
        table_names = table_df["name"].tolist()
        
        selected_table = st.selectbox("Select a table to browse:", table_names)
        
        if selected_table:
            st.subheader(f"Table: {selected_table}")
            # Use a slightly different cache key or a direct run to see raw data
            rows_df = run_sql_cached(f"SELECT * FROM [{selected_table}] LIMIT 100", db_path=current_db)
            st.dataframe(rows_df, use_container_width=True)
            st.info(f"Showing first 100 rows of {selected_table}.")
    except Exception as e:
        st.error(f"Could not load tables: {e}")
