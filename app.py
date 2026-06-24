from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from datetime import datetime
import logging
import os
import json
from fastapi import Query

from agent import expense_agent 

logger = logging.getLogger("expense_agent.api")

app = FastAPI(
    title="AI Expense Tracker Agent API",
    description="Backend server exposing the LangGraph data extraction pipeline",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Allows all origins, narrow this down in prod
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ExpensePayload(BaseModel):
    user_input: str
    storage_dir: str = "./expenses"

@app.get("/")
def read_root():
    return {"status": "online", "message": "Expense Tracker Agent API is running safely."}

@app.post("/api/expense")
async def log_new_expense(payload: ExpensePayload):
    logger.info(f"Received API request with payload: {payload.user_input}")
    
    try:
        final_state = expense_agent.invoke({
            "current_date": datetime.now().strftime("%Y-%m-%d"),
            "user_input": payload.user_input,
            "storage_dir": payload.storage_dir
        })
        
        return {
            "status": "success",
            "message": "Transaction processed successfully",
            "data": {
                "date": final_state.get("date"),
                "description": final_state.get("description"),
                "category": final_state.get("category"),
                "original_amount": final_state.get("amount"),
                "original_currency": final_state.get("currency"),
                "usd_amount": final_state.get("usd_amount")
            }
        }
        
    except Exception as e:
        logger.error(f"API processing failure: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500, 
            detail=f"The agent engine encountered an error parsing your entry: {str(e)}"
        )

@app.get("/api/expenses")
async def get_monthly_expenses(
    month: str = Query(..., description="Format: MM (e.g., 06)"),
    year: str = Query(..., description="Format: YYYY (e.g., 2026)"),
    storage_dir: str = "./expenses"
):
    filename = f"{month}.{year}.json"
    full_file_path = os.path.join(storage_dir, filename)
    
    logger.info(f"API requesting data for: {filename}")
    
    if not os.path.exists(full_file_path):
        return {
            "status": "success",
            "month": month,
            "year": year,
            "total_usd": 0.0,
            "expenses": []
        }
        
    try:
        with open(full_file_path, "r") as f:
            expenses = json.load(f)
            
        total_usd = sum(item.get("usd_amount", 0.0) for item in expenses if item.get("usd_amount"))
        
        return {
            "status": "success",
            "month": month,
            "year": year,
            "total_usd": round(total_usd, 2),
            "expenses": expenses
        }
        
    except Exception as e:
        logger.error(f"Failed to read data file {full_file_path}: {str(e)}")
        raise HTTPException(status_code=500, detail="Error reading historical data files.")