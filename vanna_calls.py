import streamlit as st
import os
from vanna.legacy.google.gemini_chat import GoogleGeminiChat
from vanna.legacy.chromadb.chromadb_vector import ChromaDB_VectorStore

class MyVanna(ChromaDB_VectorStore, GoogleGeminiChat):
    def __init__(self, config=None):
        ChromaDB_VectorStore.__init__(self, config=config)
        GoogleGeminiChat.__init__(self, config=config)

@st.cache_resource(ttl=3600)
def setup_vanna(db_path="northwind.sqlite"):
    import re
    # Create a clean collection name from the filename
    name = os.path.basename(db_path).lower()
    clean_name = re.sub(r'[^a-z0-9]', '-', name) # Fixed typo 0-9
    clean_name = re.sub(r'-+', '-', clean_name).strip('-')
    
    if len(clean_name) < 3:
        clean_name = f"col-{clean_name}"
    clean_name = clean_name[:63]

    # Get table names for strict grounding
    import sqlite3
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [row[0] for row in cursor.fetchall()]
    conn.close()
    
    db_name = os.path.basename(db_path)
    table_list = ", ".join(tables)
    instructions = f"""You are a professional SQL Analyst for the '{db_name}' database.
### CRITICAL RULES:
1. ONLY USE THESE TABLES: {table_list}
2. DO NOT assume any other tables exist (like 'Reviews', 'Authors', 'Products', 'Customers', or 'Orders').
3. If a question asks for data not in the tables above, EXPLAIN that the information is missing from '{db_name}'.
4. ALWAYS check the DDL provided in the context for exact column names.
5. Provide ONLY the SQL query, no pre-text."""

    # Get Gemini API key from Streamlit secrets
    api_key = st.secrets.get("GEMINI_API_KEY")
    if not api_key:
        print("Error: GEMINI_API_KEY not found in secrets.")
        return None

    # Define relaxed safety settings for data analysis
    # (Synthetic data often triggers false positives for PII/Harassment)
    from google.generativeai.types import HarmCategory, HarmBlockThreshold
    safety_settings = {
        HarmCategory.HARM_CATEGORY_HARASSMENT: HarmBlockThreshold.BLOCK_NONE,
        HarmCategory.HARM_CATEGORY_HATE_SPEECH: HarmBlockThreshold.BLOCK_NONE,
        HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: HarmBlockThreshold.BLOCK_NONE,
        HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: HarmBlockThreshold.BLOCK_NONE,
    }

    vn = MyVanna(config={
        'api_key': api_key,
        'model_name': 'gemini-1.5-flash', # Trying the most standard ID
        'path': 'vanna_knowledge',
        'collection_name': clean_name,
        'initial_prompt': instructions,
        'temperature': 0.0,
        'safety_settings': safety_settings
    })
    
    vn.connect_to_sqlite(db_path)
    return vn

@st.cache_data(show_spinner="Generating SQL query ...")
def generate_sql_cached(question: str, db_path):
    vn = setup_vanna(db_path=db_path)
    # Ensure allow_llm_to_see_data is used correctly
    return vn.generate_sql(question=question, allow_llm_to_see_data=True)

@st.cache_data(show_spinner="Checking for valid SQL ...")
def is_sql_valid_cached(sql: str, db_path):
    vn = setup_vanna(db_path=db_path)
    return vn.is_sql_valid(sql=sql)

@st.cache_data(show_spinner="Running SQL query ...")
def run_sql_cached(sql: str, db_path):
    vn = setup_vanna(db_path=db_path)
    return vn.run_sql(sql=sql)

@st.cache_data(show_spinner="Generating summary ...")
def generate_summary_cached(question, df, db_path):
    vn = setup_vanna(db_path=db_path)
    return vn.generate_summary(question=question, df=df)

def train_from_db(vn, db_path):
    """Extracts DDL and table info from the database and trains Vanna with throttling."""
    import time
    print(f"Extracting schema from {db_path}...")
    
    # 1. Get all DDL
    df_ddl = vn.run_sql("SELECT type, sql FROM sqlite_master WHERE sql is not null AND type = 'table'")
    ddl_list = df_ddl['sql'].to_list()
    table_names = []
    
    # Train DDL in batches with a small sleep to respect API limits
    for ddl in ddl_list:
        try:
            vn.train(ddl=ddl)
            time.sleep(1.5) # Sleep 1.5s between calls (Gemini Free tier is ~15-60 RPM)
            
            # Extract table name for documentation
            import re
            match = re.search(r'CREATE TABLE \[?(\w+)\]?', ddl, re.IGNORECASE)
            if match:
                table_names.append(match.group(1))
        except Exception as e:
            if "429" in str(e):
                print("Rate limit hit during DDL training. Skipping this table...")
                time.sleep(5)
            else:
                print(f"Error training on DDL: {e}")
            
    # 2. Train on Table Inventory (Documentation)
    if table_names:
        inventory_doc = f"The database '{os.path.basename(db_path)}' contains ONLY these tables: {', '.join(table_names)}. Do not use any other tables."
        try:
            vn.train(documentation=inventory_doc)
            time.sleep(1.5)
        except Exception as e:
            print(f"Error training on documentation: {e}")
        
    print(f"Auto-training complete for {len(table_names)} tables.")