# Expense Tracker Agent 💰

An intelligent expense tracking app that uses an AI agent to parse natural language spending entries (e.g., *"Spent 20 EUR on dinner"*), converts the currency to USD, and logs it into a monthly JSON file.

## 📁 File Structure
* `agent.py` - The LangGraph AI logic and state engine.
* `app.py` - The FastAPI backend server.
* `ui.py` - The Streamlit frontend user interface.
* `.env` - Contains your secret `OPENAI_API_KEY`.

* /docs will expose the apis in swagger format

---

## How to Run the App

### 1. Install Dependencies
Make sure you have your virtual environment active, then run:
```bash
pip install -r requirements.txt
honcho start