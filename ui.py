import streamlit as st
import requests
from datetime import datetime

st.set_page_config(page_title="Expense Tracker", page_icon="💰", layout="wide")

API_BASE_URL = "http://127.0.0.1:8000"
LOG_EXPENSE_URL = f"{API_BASE_URL}/api/expense"
GET_EXPENSES_URL = f"{API_BASE_URL}/api/expenses"

st.title("💰 Expense Tracker Agent")
st.markdown("Type your expense in plain natural language (e.g., *'I spent 15 EUR on lunch today'*).")

st.sidebar.header("🗓️ Filter & Routing Options")
current_year = datetime.now().year
current_month = f"{datetime.now().month:02d}"

selected_month = st.sidebar.selectbox(
    "Select Month", 
    ["01", "02", "03", "04", "05", "06", "07", "08", "09", "10", "11", "12"],
    index=int(current_month) - 1
)
selected_year = st.sidebar.selectbox("Select Year", [2025, 2026, 2027], index=1)
storage_directory = st.sidebar.text_input("Storage Directory", "./expenses")

with st.form("expense_form", clear_on_submit=True):
    user_input = st.text_input("Enter Transaction Description:", placeholder="I bought coffee for 4.50 USD at Starbucks yesterday")
    submit_button = st.form_submit_button("Process Expense with Agent 🚀")

if submit_button and user_input:
    with st.spinner("Agent is analyzing text and converting currency..."):
        try:
            payload = {"user_input": user_input, "storage_dir": storage_directory}
            response = requests.post(LOG_EXPENSE_URL, json=payload)
            
            if response.status_code == 200:
                result = response.json()
                extracted = result["data"]
                st.success(
                    f"✅ **Logged Successfully!** Parased: *{extracted['description']}* | "
                    f"Category: `{extracted['category']}` | Amount: **${extracted['usd_amount']} USD**"
                )
            else:
                st.error(f"Error from server: {response.json().get('detail')}")
        except Exception as e:
            st.error(f"Could not connect to the FastAPI server: {e}")

st.write("---")

st.subheader(f"📊 Expense Summary for {selected_month}/{selected_year}")

try:
    params = {"month": selected_month, "year": str(selected_year), "storage_dir": storage_directory}
    data_response = requests.get(GET_EXPENSES_URL, params=params).json()
    
    if data_response.get("status") == "success":
        total_usd = data_response.get("total_usd", 0.0)
        expenses_list = data_response.get("expenses", [])
        
        st.metric(label="Total Spent (Converted to USD)", value=f"${total_usd:,.2f}")
        
        if expenses_list:
            st.dataframe(
                expenses_list, 
                column_config={
                    "date": "Date",
                    "description": "Description",
                    "category": "Category",
                    "original_amount": "Orig. Amt",
                    "original_currency": "Currency",
                    "usd_amount": "USD Amount"
                },
                use_container_width=True
            )
        else:
            st.info("No transactions found logged for this specific month range.")
            
except Exception as e:
    if "Connection refused" in str(e) or "Max retries exceeded" in str(e):
        st.info("⏳ Waiting for Backend Server to finish booting up... Hang tight!")
    else:
        st.warning(f"Unable to load active history log streams: {e}")