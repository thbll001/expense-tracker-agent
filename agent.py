from pydantic import BaseModel
from typing import Optional
from langchain_core.prompts import ChatPromptTemplate
from langgraph.graph import StateGraph, END
from langchain_openai import ChatOpenAI
import requests 
from datetime import datetime, time
import os
import json
import logging
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(filename)s (%(funcName)s): %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.StreamHandler(), 
        logging.FileHandler("agent_runs.log")
    ]
)

logger = logging.getLogger("expense_agent")

class ExpenseState(BaseModel):
    current_date: str
    user_input: str
    storage_dir: str
    amount: Optional[float] = None
    currency: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None
    date: Optional[str] = None
    usd_amount: Optional[float] = None

llm = ChatOpenAI(model = "gpt-4o-mini", temperature=0, max_tokens=500)
structured_llm = llm.with_structured_output(ExpenseState)

extractor_prompt = ChatPromptTemplate.from_messages([
    (
        "system", 
        "You are a strict data extraction engine. Analyze the user's input and extract "
        "the requested entity values. Do not include conversational filler.\n\n"
        "Allowed Categories:\n"
        "- Market\n- Dining\n- Transport\n- Bills\n- Shopping\n- Entertainment\n- Other\n\n"
        "Ignore the `storage_dir` variable; it is only used for backend file routing. "
        "Current Context:\n- Current Date: {current_date}"
    ),
    (
        "human", 
        "{user_input}"
    )
])

def extracter_node(state: ExpenseState) -> dict:
    logger.info(f"Starting data extraction for input: '{state.user_input[:30]}...'")
    try:
        formatted_messages = extractor_prompt.invoke({
            "current_date": state.current_date,
            "user_input": state.user_input,
            "storage_dir": state.storage_dir
        })

        response = structured_llm.invoke(formatted_messages)
        logger.info(f"Extraction successful. Category parsed: {response.category}")

        return {
            "amount": response.amount,
            "currency": response.currency,
            "category": response.category,
            "description": response.description,
            "date": response.date
        }
    except Exception as e:
        logger.error(f"Failed during LLM extraction node: {e}", exc_info=True)
        raise e

def currency_converter(state: ExpenseState) -> dict:
    amount = state.amount
    currency = state.currency.upper()
    
    logger.info(f"Converting base amount {amount} from {currency} to USD")

    if currency == "USD": 
        return {"usd_amount": amount}
    else:
        try:
            url = f"https://open.er-api.com/v6/latest/{currency}"
            response = requests.get(url).json()

            usd_rate = response["rates"]["USD"]
            usd_amount = round(amount * usd_rate, 2)
            
            logger.info(f"Conversion complete. Rate: {usd_rate} -> USD Amount: {usd_amount}")
            return {"usd_amount": usd_amount}
        except Exception as e:
            logger.warning(f"Exchange API failed, defaulting to base amount. Error: {e}")
            return {"usd_amount": None}


def data_appender_node(state: ExpenseState) -> dict:
    date_parts = state.date.split("-")
    year = date_parts[0]
    month = date_parts[1]
    
    filename = f"{month}.{year}.json"
    full_file_path = os.path.join(state.storage_dir, filename)

    logger.info(f"Attempting to save entry to file: {full_file_path}")
    try:
        os.makedirs(state.storage_dir, exist_ok=True)
        
        new_entry = {
            "date": state.date,
            "description": state.description,
            "category": state.category,
            "original_amount": state.amount,
            "original_currency": state.currency.upper(),
            "usd_amount": state.usd_amount
        }
        
        if os.path.exists(full_file_path):
            with open(full_file_path, "r") as f:
                try:
                    current_expenses = json.load(f)
                except json.JSONDecodeError:
                    current_expenses = []
        else:
            current_expenses = []
            
        current_expenses.append(new_entry)
        
        with open(full_file_path, "w") as f:
            json.dump(current_expenses, f, indent=4)
        
        logger.info(f"✅ Successfully appended entry: '{state.description[:20]}...' -> {full_file_path}")
    except Exception as e:
        logger.error(f"Failed to write expense to local file path {full_file_path}. Error: {e}", exc_info=True)
        raise e
    
    return {}

workflow = StateGraph(ExpenseState)
workflow.add_node("extracter", extracter_node)
workflow.add_node("currency_converter", currency_converter)
workflow.add_node("data_appender", data_appender_node)

workflow.set_entry_point("extracter")
workflow.add_edge("extracter", "currency_converter")
workflow.add_edge("currency_converter", "data_appender")
workflow.add_edge("data_appender", END)

expense_agent = workflow.compile()



if __name__ == "__main__":
    final_state = expense_agent.invoke({
    "current_date": datetime.now().strftime("%Y-%m-%d"),
    "user_input": "the food on 2 days ago was expensive. I paid like 70 canadian dollars",
    "storage_dir": "./expense-tracker/expenses"
    })

    print("Final State:", final_state)