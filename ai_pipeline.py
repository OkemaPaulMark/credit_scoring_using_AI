"""
AI Pipeline using LangChain and LangGraph for credit scoring explanations
"""

import json
from typing import Dict, List, Any, Optional
from datetime import datetime

from langchain.schema import BaseMessage, HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.tools import BaseTool, tool
from langchain.prompts import (
    ChatPromptTemplate,
    SystemMessagePromptTemplate,
    HumanMessagePromptTemplate,
)
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import create_react_agent
from pydantic import BaseModel, Field

from models import (
    LoanApplicationRequest,
    FiveCScores,
    CreditScoringResponse,
    LoanRecommendation,
)
from credit_scoring import CreditScoringEngine
from config import Config


class CreditAnalysisState(BaseModel):
    """State for the credit analysis workflow"""

    application: LoanApplicationRequest
    five_c_scores: Optional[FiveCScores] = None
    overall_score: Optional[float] = None
    loan_recommendation: Optional[LoanRecommendation] = None
    document_data: Optional[Dict[str, Any]] = None
    score_explanation: Optional[str] = None
    improvement_suggestions: Optional[List[str]] = None
    processing_time_ms: Optional[float] = None
    errors: List[str] = Field(default_factory=list)


class CreditScoringTool(BaseTool):
    """Tool for calculating credit scores"""

    name: str = "credit_scoring_calculator"
    description: str = (
        "Calculate credit scores based on the 5Cs of credit (Character, Capacity, Capital, Collateral, Conditions)"
    )
    scoring_engine: CreditScoringEngine = Field(default_factory=CreditScoringEngine)

    def __init__(self):
        super().__init__()
        # The scoring_engine is now initialized via Field(default_factory=...) if not provided
        # self.scoring_engine = CreditScoringEngine() # This line is no longer needed

    def _run(self, application_data: str, document_data: str = None) -> str:
        """Execute credit scoring calculation"""
        try:
            # Parse input data
            app_dict = json.loads(application_data)
            doc_dict = json.loads(document_data) if document_data else None

            # Create application object
            application = LoanApplicationRequest(**app_dict)

            # Calculate scores
            five_c_scores = self.scoring_engine.calculate_five_c_scores(
                application, doc_dict
            )
            overall_score = self.scoring_engine.calculate_overall_score(five_c_scores)
            recommended_amount, approved = (
                self.scoring_engine.calculate_recommended_loan_amount(
                    application, overall_score
                )
            )

            # Calculate loan terms
            interest_rate = self._calculate_interest_rate(overall_score)
            max_term_months = self._calculate_max_term(
                overall_score, application.loan_purpose
            )
            monthly_payment = self.scoring_engine._estimate_monthly_payment(
                recommended_amount, interest_rate, max_term_months
            )
            risk_level = self._determine_risk_level(overall_score)

            result = {
                "five_c_scores": five_c_scores.dict(),
                "overall_score": overall_score,
                "approved": approved,
                "recommended_amount": recommended_amount,
                "interest_rate": interest_rate,
                "max_term_months": max_term_months,
                "monthly_payment": monthly_payment,
                "risk_level": risk_level,
                "score_category": self.scoring_engine.get_score_category(overall_score),
            }

            return json.dumps(result, indent=2)

        except Exception as e:
            return f"Error in credit scoring: {str(e)}"

    def _calculate_interest_rate(self, score: float) -> float:
        """Calculate interest rate based on credit score"""
        base_rate = Config.DEFAULT_INTEREST_RATE

        if score >= Config.EXCELLENT_SCORE:
            return base_rate - 0.02  # 2% discount
        elif score >= Config.GOOD_SCORE:
            return base_rate - 0.01  # 1% discount
        elif score >= Config.FAIR_SCORE:
            return base_rate
        elif score >= Config.POOR_SCORE:
            return base_rate + 0.02  # 2% premium
        else:
            return base_rate + 0.04  # 4% premium

    def _calculate_max_term(self, score: float, loan_purpose) -> int:
        """Calculate maximum loan term based on score and purpose"""
        base_terms = {
            "home_purchase": 360,  # 30 years
            "home_improvement": 240,  # 20 years
            "auto_loan": 84,  # 7 years
            "business": 120,  # 10 years
            "education": 240,  # 20 years
            "debt_consolidation": 120,  # 10 years
            "personal": 60,  # 5 years
            "other": 60,  # 5 years
        }

        base_term = base_terms.get(loan_purpose.value, 60)

        # Adjust based on credit score
        if score >= Config.EXCELLENT_SCORE:
            return base_term
        elif score >= Config.GOOD_SCORE:
            return int(base_term * 0.9)
        elif score >= Config.FAIR_SCORE:
            return int(base_term * 0.8)
        else:
            return int(base_term * 0.6)

    def _determine_risk_level(self, score: float) -> str:
        """Determine risk level based on credit score"""
        if score >= Config.EXCELLENT_SCORE:
            return "Low"
        elif score >= Config.GOOD_SCORE:
            return "Medium"
        elif score >= Config.FAIR_SCORE:
            return "Medium"
        elif score >= Config.POOR_SCORE:
            return "High"
        else:
            return "Very High"


class AIExplanationPipeline:
    """Main AI pipeline for credit scoring explanations"""

    def __init__(self):
        if not Config.GEMINI_API_KEY:
            raise ValueError(
                "GEMINI_API_KEY not found. Please set it in your .env file."
            )

        self.llm = ChatGoogleGenerativeAI(
            model=Config.LLM_MODEL,
            temperature=Config.LLM_TEMPERATURE,
            api_key=Config.GEMINI_API_KEY,
        )

        self.credit_tool = CreditScoringTool()
        self.graph = self._build_workflow_graph()

    def _build_workflow_graph(self) -> StateGraph:
        """Build the LangGraph workflow"""

        def calculate_scores_node(state: Dict[str, Any]) -> Dict[str, Any]:
            """Node to calculate credit scores"""
            try:
                app_json = json.dumps(state["application"].dict())
                doc_json = (
                    json.dumps(state.get("document_data", {}))
                    if state.get("document_data")
                    else None
                )

                result_str = self.credit_tool._run(app_json, doc_json)
                result = json.loads(result_str)

                # Update state with results
                state["five_c_scores"] = FiveCScores(**result["five_c_scores"])
                state["overall_score"] = result["overall_score"]
                state["loan_recommendation"] = LoanRecommendation(
                    approved=result["approved"],
                    recommended_amount=result["recommended_amount"],
                    interest_rate=result["interest_rate"],
                    max_loan_term_months=result["max_term_months"],
                    monthly_payment=result["monthly_payment"],
                    risk_level=result["risk_level"],
                    confidence_score=min(1.0, result["overall_score"] / 100),
                )

            except Exception as e:
                state["errors"].append(f"Score calculation error: {str(e)}")

            return state

        def generate_explanation_node(state: Dict[str, Any]) -> Dict[str, Any]:
            """Node to generate AI explanation"""
            try:
                explanation = self._generate_score_explanation(
                    state["application"],
                    state["five_c_scores"],
                    state["overall_score"],
                    state["loan_recommendation"],
                    state.get("document_data"),
                )
                state["score_explanation"] = explanation

            except Exception as e:
                state["errors"].append(f"Explanation generation error: {str(e)}")
                state["score_explanation"] = (
                    "Unable to generate explanation due to technical issues."
                )

            return state

        def generate_suggestions_node(state: Dict[str, Any]) -> Dict[str, Any]:
            """Node to generate improvement suggestions"""
            try:
                suggestions = self._generate_improvement_suggestions(
                    state["application"], state["five_c_scores"], state["overall_score"]
                )
                state["improvement_suggestions"] = suggestions

            except Exception as e:
                state["errors"].append(f"Suggestion generation error: {str(e)}")
                state["improvement_suggestions"] = [
                    "Unable to generate suggestions at this time."
                ]

            return state

        # Create the workflow graph
        workflow = StateGraph(dict)

        # Add nodes
        workflow.add_node("calculate_scores", calculate_scores_node)
        workflow.add_node("generate_explanation", generate_explanation_node)
        workflow.add_node("generate_suggestions", generate_suggestions_node)

        # Define the workflow flow
        workflow.set_entry_point("calculate_scores")
        workflow.add_edge("calculate_scores", "generate_explanation")
        workflow.add_edge("generate_explanation", "generate_suggestions")
        workflow.add_edge("generate_suggestions", END)

        return workflow.compile()

    def process_credit_application(
        self,
        application: LoanApplicationRequest,
        document_data: Optional[Dict[str, Any]] = None,
    ) -> CreditScoringResponse:
        """Process a complete credit application with AI explanations"""
        start_time = datetime.now()

        # Initialize state
        initial_state = {
            "application": application,
            "document_data": document_data,
            "errors": [],
        }

        try:
            # Run the workflow
            final_state = self.graph.invoke(initial_state)

            # Calculate processing time
            processing_time = (datetime.now() - start_time).total_seconds() * 1000

            # Build response
            response = CreditScoringResponse(
                overall_score=final_state.get("overall_score", 0),
                five_c_scores=final_state.get(
                    "five_c_scores",
                    FiveCScores(
                        character=0, capacity=0, capital=0, collateral=0, conditions=0
                    ),
                ),
                loan_recommendation=final_state.get(
                    "loan_recommendation",
                    LoanRecommendation(
                        approved=False,
                        recommended_amount=0,
                        interest_rate=Config.DEFAULT_INTEREST_RATE,
                        max_loan_term_months=60,
                        monthly_payment=0,
                        risk_level="Very High",
                        confidence_score=0,
                    ),
                ),
                score_explanation=final_state.get(
                    "score_explanation", "Unable to generate explanation"
                ),
                improvement_suggestions=final_state.get("improvement_suggestions", []),
                processing_time_ms=processing_time,
            )

            return response

        except Exception as e:
            # Return error response
            processing_time = (datetime.now() - start_time).total_seconds() * 1000

            return CreditScoringResponse(
                overall_score=0,
                five_c_scores=FiveCScores(
                    character=0, capacity=0, capital=0, collateral=0, conditions=0
                ),
                loan_recommendation=LoanRecommendation(
                    approved=False,
                    recommended_amount=0,
                    interest_rate=Config.DEFAULT_INTEREST_RATE,
                    max_loan_term_months=60,
                    monthly_payment=0,
                    risk_level="Very High",
                    confidence_score=0,
                ),
                score_explanation=f"Error processing application: {str(e)}",
                improvement_suggestions=["Please contact support for assistance"],
                processing_time_ms=processing_time,
            )

    def _generate_score_explanation(
        self,
        application: LoanApplicationRequest,
        five_c_scores: FiveCScores,
        overall_score: float,
        loan_recommendation: LoanRecommendation,
        document_data: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Generate AI explanation for the credit score"""

        # Create detailed prompt
        system_prompt = SystemMessagePromptTemplate.from_template(
            """
You are an expert credit analyst explaining credit scores to loan applicants. 
Provide a clear, professional, and helpful explanation of their credit assessment.

Guidelines:
- Use simple, non-technical language
- Be encouraging while being honest
- Focus on the most important factors affecting their score
- Explain the reasoning behind the decision
- Keep the explanation concise (3-4 sentences)
"""
        )

        human_prompt = HumanMessagePromptTemplate.from_template(
            """
Explain this credit scoring result to the applicant:

Application Details:
- Name: {name}
- Annual Income: ${income:,.2f}
- Monthly Expenses: ${expenses:,.2f}
- Savings: ${savings:,.2f}
- Requested Amount: ${requested_amount:,.2f}
- Loan Purpose: {loan_purpose}

Credit Score Breakdown (0-100 scale):
- Overall Score: {overall_score}/100
- Character (25%): {character}/100
- Capacity (30%): {capacity}/100  
- Capital (20%): {capital}/100
- Collateral (15%): {collateral}/100
- Conditions (10%): {conditions}/100

Loan Decision:
- Approved: {approved}
- Recommended Amount: ${recommended_amount:,.2f}
- Interest Rate: {interest_rate:.2%}
- Monthly Payment: ${monthly_payment:,.2f}
- Risk Level: {risk_level}

{document_analysis}
"""
        )

        # Prepare document analysis text
        doc_text = ""
        if document_data and document_data.get("overall_verification_rate", 0) > 0:
            verification_rate = document_data.get("overall_verification_rate", 0)
            if verification_rate >= 0.8:
                doc_text = "Document verification: All submitted documents were successfully verified, which positively impacted your score."
            elif verification_rate >= 0.5:
                doc_text = "Document verification: Some documents were verified, with minor discrepancies noted."
            else:
                doc_text = "Document verification: Significant discrepancies were found between submitted documents and application data, which negatively affected your score."

        # Create the full prompt
        chat_prompt = ChatPromptTemplate.from_messages([system_prompt, human_prompt])

        # Generate explanation
        response = self.llm.invoke(
            chat_prompt.format_messages(
                name=application.name,
                income=application.annual_income,
                expenses=application.monthly_expenses,
                savings=application.savings,
                requested_amount=application.requested_amount,
                loan_purpose=application.loan_purpose.value.replace("_", " ").title(),
                overall_score=overall_score,
                character=five_c_scores.character,
                capacity=five_c_scores.capacity,
                capital=five_c_scores.capital,
                collateral=five_c_scores.collateral,
                conditions=five_c_scores.conditions,
                approved="Yes" if loan_recommendation.approved else "No",
                recommended_amount=loan_recommendation.recommended_amount,
                interest_rate=loan_recommendation.interest_rate,
                monthly_payment=loan_recommendation.monthly_payment,
                risk_level=loan_recommendation.risk_level,
                document_analysis=doc_text,
            )
        )

        return response.content

    def _generate_improvement_suggestions(
        self,
        application: LoanApplicationRequest,
        five_c_scores: FiveCScores,
        overall_score: float,
    ) -> List[str]:
        """Generate specific suggestions for improving credit score"""

        system_prompt = SystemMessagePromptTemplate.from_template(
            """
You are a credit counselor providing specific, actionable advice to help someone improve their credit score.
Provide 3-5"""
        )
