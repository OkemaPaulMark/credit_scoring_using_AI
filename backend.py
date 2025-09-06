"""
FastAPI Backend for AI Credit Scoring System
"""

import os
import json
import time
from typing import List, Optional, Dict, Any
from datetime import datetime

import uvicorn
from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from models import (
    LoanApplicationRequest,
    CreditScoringResponse,
    ErrorResponse,
    HealthCheckResponse,
    DocumentUpload,
    LoanPurpose,
    EmploymentType,
    FiveCScores,
    LoanRecommendation,
)
from credit_scoring import CreditScoringEngine
from document_processor import DocumentProcessor
from ai_pipeline import AIExplanationPipeline
from config import Config


# Initialize FastAPI app
app = FastAPI(
    title="AI Credit Scoring System",
    description="Advanced credit scoring system using the 5Cs of credit with AI explanations",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, replace with specific origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize components
scoring_engine = CreditScoringEngine()
document_processor = DocumentProcessor()

# Initialize AI pipeline (with error handling for missing API key)
ai_pipeline = None
try:
    ai_pipeline = AIExplanationPipeline()
except Exception as e:
    print(f"Warning: AI Pipeline initialization failed: {e}")
    print("The system will work without AI explanations.")


@app.get("/", response_model=Dict[str, str])
async def root():
    """Root endpoint with basic information"""
    return {
        "message": "AI Credit Scoring System API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health", response_model=HealthCheckResponse)
async def health_check():
    """Health check endpoint"""
    components = {
        "scoring_engine": "operational",
        "document_processor": "operational",
        "ai_pipeline": "operational" if ai_pipeline else "unavailable",
    }

    # Test AI pipeline if available
    if ai_pipeline:
        try:
            status = ai_pipeline.get_pipeline_status()
            if not status.get("ready", False):
                components["ai_pipeline"] = (
                    f"error: {status.get('llm_status', 'unknown')}"
                )
        except Exception as e:
            components["ai_pipeline"] = f"error: {str(e)}"

    return HealthCheckResponse(
        status="healthy",
        version="1.0.0",
        timestamp=datetime.now().isoformat(),
        components=components,
    )


@app.post("/score", response_model=CreditScoringResponse)
async def score_credit_application(
    # Form data for the application
    name: str = Form(...),
    age: int = Form(...),
    employment_type: str = Form(...),
    annual_income: float = Form(...),
    monthly_expenses: float = Form(...),
    savings: float = Form(...),
    existing_debt: float = Form(0),
    requested_amount: float = Form(...),
    loan_purpose: str = Form(...),
    collateral_value: float = Form(0),
    years_of_employment: Optional[int] = Form(None),
    previous_loans: Optional[int] = Form(0),
    credit_card_count: Optional[int] = Form(0),
    # Optional file uploads
    files: List[UploadFile] = File(None),
):
    """
    Main endpoint for credit scoring
    Accepts form data and optional file uploads
    """
    start_time = time.time()

    try:
        # Validate and convert employment type and loan purpose
        try:
            employment_type_enum = EmploymentType(employment_type)
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid employment type: {employment_type}. Must be one of: {[e.value for e in EmploymentType]}",
            )

        try:
            loan_purpose_enum = LoanPurpose(loan_purpose)
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid loan purpose: {loan_purpose}. Must be one of: {[p.value for p in LoanPurpose]}",
            )

        # Create loan application object
        application = LoanApplicationRequest(
            name=name,
            age=age,
            employment_type=employment_type_enum,
            annual_income=annual_income,
            monthly_expenses=monthly_expenses,
            savings=savings,
            existing_debt=existing_debt,
            requested_amount=requested_amount,
            loan_purpose=loan_purpose_enum,
            collateral_value=collateral_value,
            years_of_employment=years_of_employment,
            previous_loans=previous_loans,
            credit_card_count=credit_card_count,
        )

        # Process uploaded documents if any
        document_analyses = []
        document_data = None

        if files and files[0].filename:  # Check if files were actually uploaded
            try:
                processed_files = []

                for file in files:
                    if file.filename:  # Skip empty file uploads
                        # Read file content
                        content = await file.read()

                        # Validate file
                        is_valid, message = document_processor.validate_file(
                            file.filename, content, Config.MAX_FILE_SIZE_MB
                        )

                        if not is_valid:
                            raise HTTPException(
                                status_code=400,
                                detail=f"File {file.filename}: {message}",
                            )

                        processed_files.append(
                            {
                                "filename": file.filename,
                                "content": content,
                                "content_type": file.content_type
                                or "application/octet-stream",
                            }
                        )

                # Process documents
                if processed_files:
                    document_analyses, document_data = (
                        document_processor.process_documents(
                            processed_files, application
                        )
                    )

            except Exception as e:
                raise HTTPException(
                    status_code=400, detail=f"Document processing error: {str(e)}"
                )

        # Use AI pipeline if available, otherwise fall back to basic scoring
        if ai_pipeline:
            try:
                response = ai_pipeline.process_credit_application(
                    application, document_data
                )

                # Add document analysis to response if available
                if document_analyses:
                    response.document_analysis = document_analyses

                return response

            except Exception as e:
                # Fall back to basic scoring if AI pipeline fails
                print(f"AI pipeline failed, falling back to basic scoring: {e}")
                return await _basic_credit_scoring(
                    application, document_data, document_analyses, start_time
                )
        else:
            # Use basic scoring without AI explanations
            return await _basic_credit_scoring(
                application, document_data, document_analyses, start_time
            )

    except ValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


async def _basic_credit_scoring(
    application: LoanApplicationRequest,
    document_data: Optional[Dict[str, Any]],
    document_analyses: List[Any],
    start_time: float,
) -> CreditScoringResponse:
    """Fallback credit scoring without AI explanations"""

    # Calculate scores
    five_c_scores = scoring_engine.calculate_five_c_scores(application, document_data)
    overall_score = scoring_engine.calculate_overall_score(five_c_scores)

    # Calculate loan recommendation
    recommended_amount, approved = scoring_engine.calculate_recommended_loan_amount(
        application, overall_score
    )

    # Calculate loan terms
    interest_rate = Config.DEFAULT_INTEREST_RATE
    if overall_score >= Config.EXCELLENT_SCORE:
        interest_rate -= 0.02
    elif overall_score >= Config.GOOD_SCORE:
        interest_rate -= 0.01
    elif overall_score < Config.POOR_SCORE:
        interest_rate += 0.02

    # Determine loan term and monthly payment
    max_term_months = 240  # 20 years default
    if application.loan_purpose == LoanPurpose.HOME_PURCHASE:
        max_term_months = 360  # 30 years for home purchase
    elif application.loan_purpose == LoanPurpose.AUTO_LOAN:
        max_term_months = 84  # 7 years for auto

    monthly_payment = scoring_engine._estimate_monthly_payment(
        recommended_amount, interest_rate, max_term_months
    )

    # Determine risk level
    if overall_score >= Config.EXCELLENT_SCORE:
        risk_level = "Low"
    elif overall_score >= Config.GOOD_SCORE:
        risk_level = "Medium"
    elif overall_score >= Config.FAIR_SCORE:
        risk_level = "Medium"
    else:
        risk_level = "High"

    # Create loan recommendation

    loan_recommendation = LoanRecommendation(
        approved=approved,
        recommended_amount=recommended_amount,
        interest_rate=interest_rate,
        max_loan_term_months=max_term_months,
        monthly_payment=monthly_payment,
        risk_level=risk_level,
        confidence_score=min(1.0, overall_score / 100),
    )

    # Generate basic explanations
    score_explanation = _generate_basic_explanation(
        application, five_c_scores, overall_score, loan_recommendation
    )

    improvement_suggestions = _generate_basic_suggestions(five_c_scores)

    # Calculate processing time
    processing_time = (time.time() - start_time) * 1000

    # Create response
    response = CreditScoringResponse(
        overall_score=overall_score,
        five_c_scores=five_c_scores,
        loan_recommendation=loan_recommendation,
        score_explanation=score_explanation,
        improvement_suggestions=improvement_suggestions,
        document_analysis=document_analyses if document_analyses else None,
        processing_time_ms=processing_time,
    )

    return response


def _generate_basic_explanation(
    application: LoanApplicationRequest,
    five_c_scores: FiveCScores,
    overall_score: float,
    loan_recommendation: LoanRecommendation,
) -> str:
    """Generate basic explanation without AI"""
    from models import LoanRecommendation  # Temporary fix

    score_category = scoring_engine.get_score_category(overall_score)

    explanation = f"Your credit score is {overall_score}/100, which falls in the '{score_category}' category. "

    if loan_recommendation.approved:
        explanation += f"Based on this assessment, you've been approved for ${loan_recommendation.recommended_amount:,.2f} "
        explanation += (
            f"at an interest rate of {loan_recommendation.interest_rate:.2%}. "
        )
    else:
        explanation += "Unfortunately, your application was not approved at this time. "

    # Identify strongest and weakest areas
    scores_dict = {
        "Character": five_c_scores.character,
        "Capacity": five_c_scores.capacity,
        "Capital": five_c_scores.capital,
        "Collateral": five_c_scores.collateral,
        "Conditions": five_c_scores.conditions,
    }

    strongest = max(scores_dict, key=scores_dict.get)
    weakest = min(scores_dict, key=scores_dict.get)

    explanation += (
        f"Your strongest area is {strongest} ({scores_dict[strongest]}/100), "
    )
    explanation += (
        f"while {weakest} ({scores_dict[weakest]}/100) could use improvement."
    )

    return explanation


def _generate_basic_suggestions(five_c_scores: FiveCScores) -> List[str]:
    """Generate basic improvement suggestions"""
    suggestions = []

    scores_dict = {
        "character": five_c_scores.character,
        "capacity": five_c_scores.capacity,
        "capital": five_c_scores.capital,
        "collateral": five_c_scores.collateral,
        "conditions": five_c_scores.conditions,
    }

    # Sort by score to prioritize lowest areas
    sorted_scores = sorted(scores_dict.items(), key=lambda x: x[1])

    for area, score in sorted_scores[:3]:  # Focus on 3 weakest areas
        if area == "character" and score < 70:
            suggestions.append(
                "Build a stronger payment history by making all payments on time and reducing credit utilization below 30%."
            )

        elif area == "capacity" and score < 70:
            suggestions.append(
                "Improve your debt-to-income ratio by increasing income or reducing monthly expenses and existing debt."
            )

        elif area == "capital" and score < 70:
            suggestions.append(
                "Build your savings to at least 3-6 months of expenses to demonstrate financial stability."
            )

        elif area == "collateral" and score < 70:
            suggestions.append(
                "Consider offering collateral or choosing a secured loan option to reduce lender risk."
            )

        elif area == "conditions" and score < 70:
            suggestions.append(
                "Consider applying for a smaller loan amount or choosing a loan purpose with lower risk profile."
            )

    # Add general suggestions
    if not suggestions:
        suggestions.append(
            "Continue maintaining your current financial habits and consider building additional savings."
        )

    suggestions.append(
        "Check your credit report for errors and dispute any inaccuracies you find."
    )

    return suggestions


@app.get("/loan-purposes", response_model=List[Dict[str, str]])
async def get_loan_purposes():
    """Get available loan purposes"""
    return [
        {"value": purpose.value, "label": purpose.value.replace("_", " ").title()}
        for purpose in LoanPurpose
    ]


@app.get("/employment-types", response_model=List[Dict[str, str]])
async def get_employment_types():
    """Get available employment types"""
    return [
        {"value": emp_type.value, "label": emp_type.value.replace("_", " ").title()}
        for emp_type in EmploymentType
    ]


@app.get("/scoring-weights", response_model=Dict[str, int])
async def get_scoring_weights():
    """Get the current scoring weights for the 5Cs"""
    return Config.WEIGHTS


@app.exception_handler(ValidationError)
async def validation_exception_handler(request, exc):
    """Handle validation errors"""
    return JSONResponse(
        status_code=422,
        content=ErrorResponse(
            error="Validation Error", detail=str(exc), error_code="VALIDATION_ERROR"
        ).dict(),
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Handle HTTP exceptions"""
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(error=exc.detail, error_code="HTTP_ERROR").dict(),
    )


if __name__ == "__main__":
    print(f"Starting AI Credit Scoring API server...")
    print(f"Backend URL: {Config.BACKEND_URL}")
    print(f"Gemini API Key configured: {'Yes' if Config.GEMINI_API_KEY else 'No'}")
    print(f"AI Pipeline available: {'Yes' if ai_pipeline else 'No'}")

    uvicorn.run(
        "backend:app",
        host=Config.BACKEND_HOST,
        port=Config.BACKEND_PORT,
        reload=True,
        log_level="info",
    )
