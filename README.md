# 🤖 AI Data Assistant: Natural Language to SQL 📊

A professional, streamlined AI Assistant that lets you talk to your data! Powered by **Google Gemini 1.5 Flash** and **Vanna AI**, this application allows you to upload any SQLite database and ask questions in plain English—no SQL knowledge required.

## ✨ Key Features
- **🧠 Zero-Config AI Training**: Automatically extracts DDL and table relationships from your database for high-precision query generation.
- **💬 Continuous Chat History**: Maintains a multi-turn dialogue state, allowing for complex follow-up questions.
- **📁 Dynamic Multi-Database Support**: Switch between different SQLite files on-the-fly with isolated vector-memory.
- **🔍 Data Explorer**: Integrated visual browser for reviewing raw tables and structure.
- **⚡ Super-Fast Reasoning**: Leverages the high RPM limits and low latency of Gemini 1.5 Flash.
- **💎 Premium UI**: Built with Streamlit and custom CSS for a modern, sleek user experience.

## 🛠️ Tech Stack
- **AI Engine**: Google Gemini (via Vanna AI)
- **Vector DB**: ChromaDB (for schema-grounding RAG)
- **UI Framework**: Streamlit
- **Data Handling**: Pandas & SQLite

## 🚀 Quick Start
1. **Clone the Repo**:
   ```bash
   git clone https://github.com/your-username/ai-data-assistant.git
   cd ai-data-assistant
   ```
2. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
3. **Set your Secrets**:
   Create a `.streamlit/secrets.toml` file and add your key:
   ```toml
   GEMINI_API_KEY = "your-api-key-here"
   ```
4. **Run the App**:
   ```bash
   streamlit run app.py
   ```

## 🌐 Deploy to Cloud
This project is cloud-ready! Simply host on **Streamlit Community Cloud** or **Hugging Face Spaces** using the provided `requirements.txt`. (Be sure to set your `GEMINI_API_KEY` in the hosting platform's secrets dashboard!)

---
*Created with ❤️ by rohib.*
