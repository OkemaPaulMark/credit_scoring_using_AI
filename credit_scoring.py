"""
Core credit scoring logic implementing the 5Cs of credit
"""
import random
import math
from typing import Dict, List, Tuple, Optional
from datetime import datetime

from models import (
    LoanApplicationRequest, FiveCScores, MockCreditHistory, 
    MarketConditions, LoanPurpose, EmploymentType
)
from config import Config


class CreditScoringEngine:
    """Main engine for calculating credit scores based on the 5Cs"""
    
    def __init__(self):
        self.weights = Config.WEIGHTS
        self.mock_credit_data = self._generate_mock_credit_data()
        self.market_conditions = self._get_current_market_conditions()
    
    def calculate_five_c_scores(
        self, 
        application: LoanApplicationRequest,
        document_data: Optional[Dict] = None
    ) -> FiveCScores:
        """Calculate individual scores for each of the 5Cs"""
        
        character_score = self._calculate_character_score(application, document_data)
        capacity_score = self._calculate_capacity_score(application, document_data)
        capital_score = self._calculate_capital_score(application)
        collateral_score = self._calculate_collateral_score(application)
        conditions_score = self._calculate_conditions_score(application)
        
        return FiveCScores(
            character=character_score,
            capacity=capacity_score,
            capital=capital_score,
            collateral=collateral_score,
            conditions=conditions_score
        )
    
    def calculate_overall_score(self, five_c_scores: FiveCScores) -> float:
        """Calculate weighted overall credit score"""
        overall_score = (
            five_c_scores.character * self.weights["character"] / 100 +
            five_c_scores.capacity * self.weights["capacity"] / 100 +
            five_c_scores.capital * self.weights["capital"] / 100 +
            five_c_scores.collateral * self.weights["collateral"] / 100 +
            five_c_scores.conditions * self.weights["conditions"] / 100
        )
        return round(overall_score, 2)
    
    def _calculate_character_score(
        self, 
        application: LoanApplicationRequest,
        document_data: Optional[Dict] = None
    ) -> float:
        """
        Character: Payment history, creditworthiness, reliability
        Based on mock credit history and application consistency
        """
        base_score = 70  # Start with neutral score
        
        # Simulate credit history lookup
        mock_history = self._get_mock_credit_history(application.name)
        
        # Payment history (most important factor)
        payment_score = mock_history.payment_history_score
        base_score = base_score * 0.3 + payment_score * 0.7
        
        # Credit utilization impact
        utilization_penalty = mock_history.credit_utilization * 20
        base_score -= utilization_penalty
        
        # Length of credit history
        history_months = mock_history.length_of_credit_history_months
        if history_months > 60:  # 5+ years
            base_score += 10
        elif history_months > 24:  # 2+ years
            base_score += 5
        elif history_months < 12:  # Less than 1 year
            base_score -= 10
        
        # Recent credit inquiries (too many suggests financial stress)
        if mock_history.recent_inquiries > 5:
            base_score -= 15
        elif mock_history.recent_inquiries > 3:
            base_score -= 8
        
        # Document verification impact
        if document_data:
            verification_bonus = self._calculate_document_verification_bonus(document_data)
            base_score += verification_bonus
        
        # Employment stability
        if application.years_of_employment:
            if application.years_of_employment > 5:
                base_score += 8
            elif application.years_of_employment > 2:
                base_score += 4
        
        # Previous loans track record
        if application.previous_loans and application.previous_loans > 0:
            # Having previous loans can be positive if payment history is good
            if mock_history.payment_history_score > 80:
                base_score += 5
            else:
                base_score -= 3
        
        return max(0, min(100, base_score))
    
    def _calculate_capacity_score(
        self, 
        application: LoanApplicationRequest,
        document_data: Optional[Dict] = None
    ) -> float:
        """
        Capacity: Ability to repay based on income vs expenses
        """
        # Calculate debt-to-income ratio
        annual_expenses = application.monthly_expenses * 12
        total_debt = application.existing_debt
        
        # Include requested loan in debt calculation
        estimated_monthly_payment = self._estimate_monthly_payment(
            application.requested_amount, 
            Config.DEFAULT_INTEREST_RATE, 
            360  # 30 years default
        )
        annual_payment = estimated_monthly_payment * 12
        
        total_annual_obligations = annual_expenses + total_debt + annual_payment
        debt_to_income = total_annual_obligations / application.annual_income if application.annual_income > 0 else 999
        
        # Score based on debt-to-income ratio
        if debt_to_income <= 0.28:  # Excellent
            base_score = 95
        elif debt_to_income <= 0.36:  # Good
            base_score = 80
        elif debt_to_income <= 0.43:  # Fair
            base_score = 65
        elif debt_to_income <= 0.50:  # Poor
            base_score = 45
        else:  # Very Poor
            base_score = 20
        
        # Employment type impact
        employment_multipliers = {
            EmploymentType.FULL_TIME: 1.0,
            EmploymentType.PART_TIME: 0.85,
            EmploymentType.SELF_EMPLOYED: 0.8,
            EmploymentType.CONTRACT: 0.75,
            EmploymentType.UNEMPLOYED: 0.3,
            EmploymentType.RETIRED: 0.9
        }
        base_score *= employment_multipliers.get(application.employment_type, 0.7)
        
        # Income level adjustment
        if application.annual_income > 100000:
            base_score += 10
        elif application.annual_income > 75000:
            base_score += 5
        elif application.annual_income < 30000:
            base_score -= 10
        
        # Document verification for income
        if document_data and document_data.get('income_verified'):
            base_score += 5
        elif document_data and document_data.get('income_discrepancy'):
            base_score -= 15
        
        return max(0, min(100, base_score))
    
    def _calculate_capital_score(self, application: LoanApplicationRequest) -> float:
        """
        Capital: Available assets and savings
        """
        # Calculate savings as percentage of annual income
        savings_ratio = application.savings / application.annual_income if application.annual_income > 0 else 0
        
        # Base score from savings ratio
        if savings_ratio >= 0.5:  # 6+ months expenses
            base_score = 95
        elif savings_ratio >= 0.25:  # 3-6 months
            base_score = 80
        elif savings_ratio >= 0.15:  # 2-3 months
            base_score = 65
        elif savings_ratio >= 0.08:  # 1 month
            base_score = 50
        else:  # Less than 1 month
            base_score = 30
        
        # Loan amount vs savings ratio
        loan_to_savings = application.requested_amount / application.savings if application.savings > 0 else 999
        if loan_to_savings > 10:  # Requesting much more than they have
            base_score -= 20
        elif loan_to_savings > 5:
            base_score -= 10
        elif loan_to_savings < 2:  # Conservative request
            base_score += 10
        
        # Age factor (older people expected to have more capital)
        if application.age > 50 and savings_ratio < 0.2:
            base_score -= 10
        elif application.age < 30 and savings_ratio > 0.3:
            base_score += 10
        
        return max(0, min(100, base_score))
    
    def _calculate_collateral_score(self, application: LoanApplicationRequest) -> float:
        """
        Collateral: Security offered for the loan
        """
        if application.collateral_value <= 0:
            return 40  # Unsecured loans get lower score
        
        # Loan-to-value ratio
        ltv_ratio = application.requested_amount / application.collateral_value
        
        if ltv_ratio <= 0.5:  # Very secure
            base_score = 95
        elif ltv_ratio <= 0.7:  # Good
            base_score = 85
        elif ltv_ratio <= 0.8:  # Fair
            base_score = 70
        elif ltv_ratio <= 0.9:  # Risky
            base_score = 55
        else:  # Very risky
            base_score = 35
        
        # Collateral type adjustment (simplified)
        collateral_types = {
            LoanPurpose.HOME_PURCHASE: 1.0,  # Real estate is stable
            LoanPurpose.AUTO_LOAN: 0.85,    # Cars depreciate
            LoanPurpose.BUSINESS: 0.75,     # Business assets vary
            LoanPurpose.PERSONAL: 0.6       # Personal assets less reliable
        }
        
        multiplier = collateral_types.get(application.loan_purpose, 0.7)
        base_score *= multiplier
        
        return max(0, min(100, base_score))
    
    def _calculate_conditions_score(self, application: LoanApplicationRequest) -> float:
        """
        Conditions: External factors affecting the loan
        """
        base_score = 70  # Start neutral
        
        # Loan purpose risk assessment
        purpose_scores = {
            LoanPurpose.HOME_PURCHASE: 85,      # Lowest risk
            LoanPurpose.HOME_IMPROVEMENT: 80,   # Adds property value
            LoanPurpose.EDUCATION: 75,          # Investment in future
            LoanPurpose.AUTO_LOAN: 70,          # Necessary transport
            LoanPurpose.DEBT_CONSOLIDATION: 60, # Existing debt issues
            LoanPurpose.BUSINESS: 55,           # Higher risk/reward
            LoanPurpose.PERSONAL: 45,           # Highest risk
            LoanPurpose.OTHER: 40               # Unknown purpose
        }
        
        base_score = purpose_scores.get(application.loan_purpose, 50)
        
        # Market conditions impact
        market_adjustment = self._get_market_conditions_adjustment()
        base_score += market_adjustment
        
        # Loan amount reasonableness
        income_multiple = application.requested_amount / application.annual_income if application.annual_income > 0 else 999
        if income_multiple > 8:  # Very high multiple
            base_score -= 25
        elif income_multiple > 5:  # High multiple
            base_score -= 15
        elif income_multiple < 2:  # Conservative request
            base_score += 10
        
        return max(0, min(100, base_score))
    
    def _get_mock_credit_history(self, name: str) -> MockCreditHistory:
        """Get mock credit history for a user (simulated lookup)"""
        # Use name hash for consistent "lookup" results
        seed = hash(name) % Config.MOCK_CREDIT_HISTORY_SIZE
        random.seed(seed)
        
        return MockCreditHistory(
            user_id=name.lower().replace(" ", "_"),
            payment_history_score=random.uniform(60, 95),
            credit_utilization=random.uniform(0.1, 0.8),
            length_of_credit_history_months=random.randint(6, 300),
            credit_mix_score=random.uniform(50, 90),
            recent_inquiries=random.randint(0, 8)
        )
    
    def _generate_mock_credit_data(self) -> Dict:
        """Generate mock credit bureau data"""
        return {
            "average_payment_score": 78.5,
            "market_default_rate": 0.034,
            "industry_averages": {
                "debt_to_income": 0.36,
                "savings_rate": 0.13
            }
        }
    
    def _get_current_market_conditions(self) -> MarketConditions:
        """Get current market conditions (simulated)"""
        return MarketConditions(
            unemployment_rate=0.045,  # 4.5%
            interest_rate_environment=0.065,  # 6.5%
            economic_outlook="Neutral",
            industry_risk_multiplier=1.1
        )
    
    def _get_market_conditions_adjustment(self) -> float:
        """Calculate market conditions adjustment to score"""
        conditions = self.market_conditions
        adjustment = 0
        
        # Economic outlook impact
        if conditions.economic_outlook == "Positive":
            adjustment += 5
        elif conditions.economic_outlook == "Negative":
            adjustment -= 8
        
        # Unemployment rate impact
        if conditions.unemployment_rate > 0.08:  # High unemployment
            adjustment -= 10
        elif conditions.unemployment_rate < 0.04:  # Low unemployment
            adjustment += 5
        
        # Interest rate environment (higher rates = tighter lending)
        if conditions.interest_rate_environment > 0.08:
            adjustment -= 5
        elif conditions.interest_rate_environment < 0.04:
            adjustment += 3
        
        return adjustment * conditions.industry_risk_multiplier
    
    def _calculate_document_verification_bonus(self, document_data: Dict) -> float:
        """Calculate bonus/penalty based on document verification"""
        bonus = 0
        
        if document_data.get('all_documents_verified', False):
            bonus += 10
        
        if document_data.get('income_verified', False):
            bonus += 5
        elif document_data.get('income_discrepancy', False):
            bonus -= 15
        
        if document_data.get('identity_verified', False):
            bonus += 3
        
        confidence = document_data.get('overall_confidence', 0.5)
        if confidence > 0.8:
            bonus += 5
        elif confidence < 0.3:
            bonus -= 10
        
        return bonus
    
    def _estimate_monthly_payment(self, principal: float, annual_rate: float, months: int) -> float:
        """Calculate estimated monthly payment for a loan"""
        if annual_rate == 0:
            return principal / months
        
        monthly_rate = annual_rate / 12
        payment = principal * (monthly_rate * (1 + monthly_rate) ** months) / ((1 + monthly_rate) ** months - 1)
        return payment
    
    def get_score_category(self, score: float) -> str:
        """Convert numeric score to category"""
        if score >= Config.EXCELLENT_SCORE:
            return "Excellent"
        elif score >= Config.GOOD_SCORE:
            return "Good"
        elif score >= Config.FAIR_SCORE:
            return "Fair"
        elif score >= Config.POOR_SCORE:
            return "Poor"
        else:
            return "Very Poor"
    
    def calculate_recommended_loan_amount(
        self, 
        application: LoanApplicationRequest, 
        overall_score: float
    ) -> Tuple[float, bool]:
        """Calculate recommended loan amount based on score and financials"""
        
        # Maximum based on income
        max_income_based = application.annual_income * Config.MAX_LOAN_MULTIPLIER
        
        # Maximum based on collateral (if any)
        max_collateral_based = application.collateral_value * 0.8 if application.collateral_value > 0 else float('inf')
        
        # Score-based approval and amount adjustment
        if overall_score >= Config.EXCELLENT_SCORE:
            approval_rate = 1.0
            amount_multiplier = 1.0
        elif overall_score >= Config.GOOD_SCORE:
            approval_rate = 0.95
            amount_multiplier = 0.9
        elif overall_score >= Config.FAIR_SCORE:
            approval_rate = 0.8
            amount_multiplier = 0.7
        elif overall_score >= Config.POOR_SCORE:
            approval_rate = 0.4
            amount_multiplier = 0.5
        else:
            approval_rate = 0.1
            amount_multiplier = 0.3
        
        # Determine approval
        approved = random.random() < approval_rate
        
        if not approved:
            return 0, False
        
        # Calculate recommended amount
        base_amount = min(max_income_based, max_collateral_based) * amount_multiplier
        recommended_amount = min(application.requested_amount, base_amount)
        recommended_amount = max(Config.MIN_LOAN_AMOUNT, 
                               min(recommended_amount, Config.MAX_LOAN_AMOUNT))
        
        return recommended_amount, approved
