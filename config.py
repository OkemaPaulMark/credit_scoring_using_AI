"""
Configuration settings for the AI Credit Scoring System
"""
import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # API Configuration
    BACKEND_HOST = os.getenv("BACKEND_HOST", "127.0.0.1")
    BACKEND_PORT = int(os.getenv("BACKEND_PORT", "8000"))
    BACKEND_URL = f"http://{BACKEND_HOST}:{BACKEND_PORT}"
    
    # LLM Configuration
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    LLM_MODEL = os.getenv("LLM_MODEL", "gemini-2.5-flash")
    LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.3"))
    
    # LangSmith Configuration (optional)
    LANGCHAIN_TRACING_V2 = os.getenv("LANGCHAIN_TRACING_V2", "false")
    LANGCHAIN_API_KEY = os.getenv("LANGCHAIN_API_KEY")
    LANGCHAIN_PROJECT = os.getenv("LANGCHAIN_PROJECT", "credit-scoring-system")
    
    # Credit Scoring Weights (sum should equal 100)
    WEIGHTS = {
        "character": 25,  # Payment history, credit behavior
        "capacity": 30,   # Income vs expenses ratio
        "capital": 20,    # Savings and assets
        "collateral": 15, # Security/collateral value
        "conditions": 10  # Loan purpose and external factors
    }
    
    # Scoring Thresholds
    EXCELLENT_SCORE = 80
    GOOD_SCORE = 65
    FAIR_SCORE = 50
    POOR_SCORE = 35
    
    # Loan Parameters
    MAX_LOAN_MULTIPLIER = 5.0  # Max loan = 5x annual income
    MIN_LOAN_AMOUNT = 1000
    MAX_LOAN_AMOUNT = 1000000
    
    # Document Processing
    ALLOWED_FILE_TYPES = ['.pdf', '.txt', '.docx']
    MAX_FILE_SIZE_MB = 10
    
    # Mock Data Configuration
    MOCK_CREDIT_HISTORY_SIZE = 1000
    DEFAULT_INTEREST_RATE = 0.08  # 8% annual rate

# Validation
if not Config.GEMINI_API_KEY:
    print("Warning: GEMINI_API_KEY not set. Please add it to your .env file or environment variables.")
