"""
Pydantic models for data validation and API schemas
"""

from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from enum import Enum


class LoanPurpose(str, Enum):
    HOME_PURCHASE = "home_purchase"
    HOME_IMPROVEMENT = "home_improvement"
    AUTO_LOAN = "auto_loan"
    BUSINESS = "business"
    EDUCATION = "education"
    DEBT_CONSOLIDATION = "debt_consolidation"
    PERSONAL = "personal"
    OTHER = "other"


class EmploymentType(str, Enum):
    FULL_TIME = "full_time"
    PART_TIME = "part_time"
    SELF_EMPLOYED = "self_employed"
    CONTRACT = "contract"
    UNEMPLOYED = "unemployed"
    RETIRED = "retired"


class LoanApplicationRequest(BaseModel):
    """Request model for loan application"""

    # Personal Information
    name: str = Field(..., min_length=1, max_length=100)
    age: int = Field(..., ge=18, le=100)
    employment_type: EmploymentType

    # Financial Information
    annual_income: float = Field(..., ge=0)
    monthly_expenses: float = Field(..., ge=0)
    savings: float = Field(..., ge=0)
    existing_debt: float = Field(0, ge=0)

    # Loan Details
    requested_amount: float = Field(..., ge=1000)
    loan_purpose: LoanPurpose
    collateral_value: float = Field(0, ge=0)

    # Optional fields for enhanced scoring
    years_of_employment: Optional[int] = Field(None, ge=0)
    previous_loans: Optional[int] = Field(0, ge=0)
    credit_card_count: Optional[int] = Field(0, ge=0)

    @validator("monthly_expenses")
    def expenses_reasonable(cls, v, values):
        if "annual_income" in values:
            annual_income = values["annual_income"]
            if v * 12 > annual_income * 1.5:  # Expenses can't be >150% of income
                raise ValueError(
                    "Monthly expenses seem unreasonably high compared to income"
                )
        return v


class FiveCScores(BaseModel):
    """Individual scores for the 5Cs of credit"""

    character: float = Field(..., ge=0, le=100)
    capacity: float = Field(..., ge=0, le=100)
    capital: float = Field(..., ge=0, le=100)
    collateral: float = Field(..., ge=0, le=100)
    conditions: float = Field(..., ge=0, le=100)


class DocumentAnalysis(BaseModel):
    """Results from document processing"""

    filename: str
    file_type: str
    extracted_data: Dict[str, Any]
    verification_status: Dict[str, bool]
    confidence_score: float = Field(..., ge=0, le=1)


class LoanRecommendation(BaseModel):
    """Loan recommendation based on credit analysis"""

    approved: bool
    recommended_amount: float = Field(..., ge=0)
    interest_rate: float = Field(..., ge=0)
    max_loan_term_months: int = Field(..., ge=6, le=480)  # 6 months to 40 years
    monthly_payment: float = Field(..., ge=0)

    # Risk assessment
    risk_level: str = Field(..., pattern="^(Low|Medium|High|Very High)$")
    confidence_score: float = Field(..., ge=0, le=1)


class CreditScoringResponse(BaseModel):
    """Complete response from credit scoring system"""

    # Basic Results
    overall_score: float = Field(..., ge=0, le=100)
    five_c_scores: FiveCScores

    # Loan Recommendation
    loan_recommendation: LoanRecommendation

    # AI-Generated Explanations
    score_explanation: str
    improvement_suggestions: List[str]

    # Document Analysis (if applicable)
    document_analysis: Optional[List[DocumentAnalysis]] = None

    # Processing Metadata
    processing_time_ms: float
    model_version: str = "v1.0"


class DocumentUpload(BaseModel):
    """Model for document upload metadata"""

    filename: str
    content_type: str
    size_bytes: int
    upload_timestamp: str


class ErrorResponse(BaseModel):
    """Standard error response model"""

    error: str
    detail: Optional[str] = None
    error_code: Optional[str] = None


class HealthCheckResponse(BaseModel):
    """Health check response model"""

    status: str
    version: str
    timestamp: str
    components: Dict[str, str]


# Mock data models for simulation
class MockCreditHistory(BaseModel):
    """Mock credit history for testing"""

    user_id: str
    payment_history_score: float = Field(..., ge=0, le=100)
    credit_utilization: float = Field(..., ge=0, le=1)
    length_of_credit_history_months: int = Field(..., ge=0)
    credit_mix_score: float = Field(..., ge=0, le=100)
    recent_inquiries: int = Field(..., ge=0)


class MarketConditions(BaseModel):
    """External market conditions affecting loan decisions"""

    unemployment_rate: float = Field(..., ge=0, le=1)
    interest_rate_environment: float = Field(..., ge=0)
    economic_outlook: str = Field(..., pattern="^(Positive|Neutral|Negative)$")
    industry_risk_multiplier: float = Field(..., ge=0.5, le=2.0)
