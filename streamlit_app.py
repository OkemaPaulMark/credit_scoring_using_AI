"""
Streamlit Frontend for AI Credit Scoring System
"""
import streamlit as st
import requests
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import json
from typing import Dict, List, Any, Optional
import time

from config import Config

# Page configuration
st.set_page_config(
    page_title="AI Credit Scoring System",
    page_icon="🏦",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        text-align: center;
        color: #1f77b4;
        margin-bottom: 2rem;
    }
    
    .score-container {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 10px;
        text-align: center;
        color: white;
        margin: 1rem 0;
    }
    
    .score-number {
        font-size: 4rem;
        font-weight: bold;
        margin: 0;
    }
    
    .score-category {
        font-size: 1.5rem;
        margin-top: 0.5rem;
    }
    
    .metric-card {
        background: white;
        padding: 1rem;
        border-radius: 8px;
        border-left: 4px solid #1f77b4;
        margin: 0.5rem 0;
    }
    
    .success-alert {
        background-color: #d4edda;
        border-left: 4px solid #28a745;
        padding: 1rem;
        border-radius: 4px;
        margin: 1rem 0;
    }
    
    .error-alert {
        background-color: #f8d7da;
        border-left: 4px solid #dc3545;
        padding: 1rem;
        border-radius: 4px;
        margin: 1rem 0;
    }
    
    .info-box {
        background-color: #f8f9fa;
        border: 1px solid #dee2e6;
        border-radius: 8px;
        padding: 1rem;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)


def main():
    """Main application function"""
    
    # Title
    st.markdown('<h1 class="main-header">🏦 AI Credit Scoring System</h1>', unsafe_allow_html=True)
    st.markdown("**Advanced credit assessment using the 5Cs of credit with AI-powered explanations**")
    
    # Sidebar for navigation
    st.sidebar.title("Navigation")
    page = st.sidebar.selectbox(
        "Choose a section:",
        ["📋 Loan Application", "📊 System Information", "❓ About"]
    )
    
    if page == "📋 Loan Application":
        loan_application_page()
    elif page == "📊 System Information":
        system_info_page()
    elif page == "❓ About":
        about_page()


def loan_application_page():
    """Main loan application form and results page"""
    
    # Check backend connection
    backend_status = check_backend_connection()
    
    if not backend_status['connected']:
        st.error(f"❌ Cannot connect to backend server: {backend_status['error']}")
        st.info(f"Please make sure the backend server is running at {Config.BACKEND_URL}")
        return
    
    # Application form
    st.header("📝 Loan Application Form")
    
    with st.form("loan_application"):
        # Personal Information
        st.subheader("👤 Personal Information")
        col1, col2 = st.columns(2)
        
        with col1:
            name = st.text_input("Full Name", value="John Doe")
            age = st.number_input("Age", min_value=18, max_value=100, value=35)
        
        with col2:
            employment_types = get_employment_types()
            employment_type = st.selectbox(
                "Employment Type",
                options=[et['value'] for et in employment_types],
                format_func=lambda x: next(et['label'] for et in employment_types if et['value'] == x)
            )
            years_of_employment = st.number_input(
                "Years of Employment", min_value=0, max_value=50, value=5, step=1
            )
        
        # Financial Information
        st.subheader("💰 Financial Information")
        col3, col4 = st.columns(2)
        
        with col3:
            annual_income = st.number_input(
                "Annual Income ($)", min_value=0, value=75000, step=1000
            )
            monthly_expenses = st.number_input(
                "Monthly Expenses ($)", min_value=0, value=3000, step=100
            )
        
        with col4:
            savings = st.number_input(
                "Current Savings ($)", min_value=0, value=25000, step=1000
            )
            existing_debt = st.number_input(
                "Existing Debt ($)", min_value=0, value=5000, step=500
            )
        
        # Loan Details
        st.subheader("🏠 Loan Details")
        col5, col6 = st.columns(2)
        
        with col5:
            requested_amount = st.number_input(
                "Requested Loan Amount ($)", min_value=1000, value=200000, step=5000
            )
            loan_purposes = get_loan_purposes()
            loan_purpose = st.selectbox(
                "Loan Purpose",
                options=[lp['value'] for lp in loan_purposes],
                format_func=lambda x: next(lp['label'] for lp in loan_purposes if lp['value'] == x)
            )
        
        with col6:
            collateral_value = st.number_input(
                "Collateral Value ($) - Optional", min_value=0, value=0, step=5000
            )
        
        # Additional Information
        st.subheader("📋 Additional Information")
        col7, col8 = st.columns(2)
        
        with col7:
            previous_loans = st.number_input(
                "Number of Previous Loans", min_value=0, value=1, step=1
            )
        
        with col8:
            credit_card_count = st.number_input(
                "Number of Credit Cards", min_value=0, value=2, step=1
            )
        
        # Document Upload
        st.subheader("📄 Supporting Documents (Optional)")
        uploaded_files = st.file_uploader(
            "Upload supporting documents (payslips, bank statements, etc.)",
            accept_multiple_files=True,
            type=['pdf', 'txt', 'docx'],
            help="Upload documents to verify your financial information and improve your score"
        )
        
        # Submit button
        submitted = st.form_submit_button("🔍 Analyze Credit Score", use_container_width=True)
        
        if submitted:
            # Validate inputs
            validation_errors = validate_application_inputs(
                annual_income, monthly_expenses, requested_amount, age
            )
            
            if validation_errors:
                for error in validation_errors:
                    st.error(error)
                return
            
            # Show loading spinner
            with st.spinner("🔄 Analyzing your credit application..."):
                # Submit application
                result = submit_loan_application(
                    name, age, employment_type, annual_income, monthly_expenses,
                    savings, existing_debt, requested_amount, loan_purpose,
                    collateral_value, years_of_employment, previous_loans,
                    credit_card_count, uploaded_files
                )
            
            if result['success']:
                # Display results
                display_credit_score_results(result['data'])
            else:
                st.error(f"❌ Error processing application: {result['error']}")


def display_credit_score_results(response: Dict[str, Any]):
    """Display credit scoring results"""
    
    st.header("🎯 Credit Score Analysis Results")
    
    # Overall Score Display
    st.markdown(f"""
    <div class="score-container" style="background: linear-gradient(90deg, {score_color} 0%, {score_color}AA 100%);">
        <div class="score-number">{overall_score}</div>
        <div class="score-category">{score_category}</div>
        <div>Out of 100</div>
    </div>
    """, unsafe_allow_html=True)
    
    # Loan Decision
    loan_rec = response['loan_recommendation']
    
    col1, col2 = st.columns(2)
    
    with col1:
        if loan_rec['approved']:
            st.markdown("""
            <div class="success-alert">
                <h3>✅ Loan Approved!</h3>
                <p>Congratulations! Your loan application has been approved.</p>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown("""
            <div class="error-alert">
                <h3>❌ Loan Not Approved</h3>
                <p>Unfortunately, your application was not approved at this time.</p>
            </div>
            """, unsafe_allow_html=True)
        
        # Loan Details
        st.subheader("💼 Loan Details")
        
        col_a, col_b = st.columns(2)
        with col_a:
            st.metric("Recommended Amount", f"${loan_rec['recommended_amount']:,.2f}")
            st.metric("Interest Rate", f"{loan_rec['interest_rate']:.2%}")
        
        with col_b:
            st.metric("Monthly Payment", f"${loan_rec['monthly_payment']:,.2f}")
            st.metric("Risk Level", loan_rec['risk_level'])
        
        st.metric("Max Loan Term", f"{loan_rec['max_loan_term_months']} months")
    
    with col2:
        # 5Cs Breakdown Chart
        st.subheader("📊 5Cs Credit Analysis")
        
        five_c_scores = response['five_c_scores']
        
        # Create bar chart
        categories = ['Character', 'Capacity', 'Capital', 'Collateral', 'Conditions']
        scores = [
            five_c_scores['character'],
            five_c_scores['capacity'],
            five_c_scores['capital'],
            five_c_scores['collateral'],
            five_c_scores['conditions']
        ]
        weights = [25, 30, 20, 15, 10]  # From config
        
        # Create DataFrame for plotting
        df = pd.DataFrame({
            'Category': categories,
            'Score': scores,
            'Weight': weights,
            'Weighted_Score': [s * w / 100 for s, w in zip(scores, weights)]
        })
        
        # Plotly bar chart
        fig = px.bar(
            df, 
            x='Category', 
            y='Score',
            title='5Cs Credit Score Breakdown',
            color='Score',
            color_continuous_scale=['red', 'orange', 'yellow', 'lightgreen', 'green'],
            range_color=[0, 100]
        )
        
        fig.update_layout(
            yaxis_title="Score (0-100)",
            xaxis_title="Credit Categories",
            showlegend=False,
            height=400
        )
        
        # Add weight annotations
        for i, (cat, weight) in enumerate(zip(categories, weights)):
            fig.add_annotation(
                x=cat,
                y=scores[i] + 3,
                text=f"{weight}% weight",
                showarrow=False,
                font=dict(size=10)
            )
        
        st.plotly_chart(fig, use_container_width=True)
    
    # Detailed Scores Table
    st.subheader("📈 Detailed Score Breakdown")
    
    score_details = pd.DataFrame({
        'Category': categories,
        'Score': scores,
        'Weight (%)': weights,
        'Weighted Score': [f"{s * w / 100:.1f}" for s, w in zip(scores, weights)],
        'Description': [
            'Payment history and creditworthiness',
            'Income vs expenses, ability to repay',
            'Savings and available assets', 
            'Security/collateral for the loan',
            'Loan purpose and market conditions'
        ]
    })
    
    st.dataframe(score_details, use_container_width=True, hide_index=True)
    
    # AI Explanation
    st.subheader("🤖 AI Analysis & Explanation")
    
    explanation = response.get('score_explanation', 'No explanation available')
    st.markdown(f"""
    <div class="info-box">
        <h4>📝 Score Explanation</h4>
        <p>{explanation}</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Improvement Suggestions
    suggestions = response.get('improvement_suggestions', [])
    if suggestions:
        st.subheader("💡 Improvement Recommendations")
        
        for i, suggestion in enumerate(suggestions, 1):
            st.markdown(f"""
            <div class="metric-card">
                <strong>{i}.</strong> {suggestion}
            </div>
            """, unsafe_allow_html=True)
    
    # Document Analysis (if available)
    document_analysis = response.get('document_analysis')
    if document_analysis:
        st.subheader("📄 Document Verification Results")
        
        for doc in document_analysis:
            with st.expander(f"📎 {doc['filename']} - Confidence: {doc['confidence_score']:.1%}"):
                st.json(doc['verification_status'])
                
                if doc['extracted_data']:
                    st.write("**Extracted Information:**")
                    for key, value in doc['extracted_data'].items():
                        if value and key != 'error':
                            st.write(f"- **{key.replace('_', ' ').title()}**: {value}")
    
    # Processing Time
    processing_time = response.get('processing_time_ms', 0)
    st.caption(f"⏱️ Analysis completed in {processing_time:.0f}ms")


def submit_loan_application(
    name, age, employment_type, annual_income, monthly_expenses,
    savings, existing_debt, requested_amount, loan_purpose,
    collateral_value, years_of_employment, previous_loans,
    credit_card_count, uploaded_files
) -> Dict[str, Any]:
    """Submit loan application to backend"""
    
    try:
        # Prepare form data
        form_data = {
            'name': name,
            'age': age,
            'employment_type': employment_type,
            'annual_income': annual_income,
            'monthly_expenses': monthly_expenses,
            'savings': savings,
            'existing_debt': existing_debt,
            'requested_amount': requested_amount,
            'loan_purpose': loan_purpose,
            'collateral_value': collateral_value,
            'previous_loans': previous_loans,
            'credit_card_count': credit_card_count
        }
        
        # Add optional fields
        if years_of_employment is not None:
            form_data['years_of_employment'] = years_of_employment
        
        # Prepare files
        files = []
        if uploaded_files:
            for uploaded_file in uploaded_files:
                files.append(
                    ('files', (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type))
                )
        
        # Make request to backend
        response = requests.post(
            f"{Config.BACKEND_URL}/score",
            data=form_data,
            files=files if files else None,
            timeout=30
        )
        
        if response.status_code == 200:
            return {'success': True, 'data': response.json()}
        else:
            error_detail = "Unknown error"
            try:
                error_data = response.json()
                error_detail = error_data.get('detail', error_data.get('error', str(error_data)))
            except:
                error_detail = response.text or f"HTTP {response.status_code}"
            
            return {'success': False, 'error': error_detail}
            
    except requests.exceptions.ConnectionError:
        return {'success': False, 'error': 'Cannot connect to backend server. Please check if it\'s running.'}
    except requests.exceptions.Timeout:
        return {'success': False, 'error': 'Request timed out. Please try again.'}
    except Exception as e:
        return {'success': False, 'error': str(e)}


def check_backend_connection() -> Dict[str, Any]:
    """Check if backend server is accessible"""
    try:
        response = requests.get(f"{Config.BACKEND_URL}/health", timeout=5)
        if response.status_code == 200:
            return {'connected': True, 'data': response.json()}
        else:
            return {'connected': False, 'error': f"Server returned {response.status_code}"}
    except requests.exceptions.ConnectionError:
        return {'connected': False, 'error': 'Connection refused'}
    except requests.exceptions.Timeout:
        return {'connected': False, 'error': 'Connection timeout'}
    except Exception as e:
        return {'connected': False, 'error': str(e)}


def get_employment_types() -> List[Dict[str, str]]:
    """Get employment types from backend or return defaults"""
    try:
        response = requests.get(f"{Config.BACKEND_URL}/employment-types", timeout=5)
        if response.status_code == 200:
            return response.json()
    except:
        pass
    
    # Fallback defaults
    return [
        {'value': 'full_time', 'label': 'Full Time'},
        {'value': 'part_time', 'label': 'Part Time'},
        {'value': 'self_employed', 'label': 'Self Employed'},
        {'value': 'contract', 'label': 'Contract'},
        {'value': 'unemployed', 'label': 'Unemployed'},
        {'value': 'retired', 'label': 'Retired'}
    ]


def get_loan_purposes() -> List[Dict[str, str]]:
    """Get loan purposes from backend or return defaults"""
    try:
        response = requests.get(f"{Config.BACKEND_URL}/loan-purposes", timeout=5)
        if response.status_code == 200:
            return response.json()
    except:
        pass
    
    # Fallback defaults
    return [
        {'value': 'home_purchase', 'label': 'Home Purchase'},
        {'value': 'home_improvement', 'label': 'Home Improvement'},
        {'value': 'auto_loan', 'label': 'Auto Loan'},
        {'value': 'business', 'label': 'Business'},
        {'value': 'education', 'label': 'Education'},
        {'value': 'debt_consolidation', 'label': 'Debt Consolidation'},
        {'value': 'personal', 'label': 'Personal'},
        {'value': 'other', 'label': 'Other'}
    ]


def validate_application_inputs(annual_income, monthly_expenses, requested_amount, age) -> List[str]:
    """Validate application inputs"""
    errors = []
    
    if annual_income <= 0:
        errors.append("Annual income must be greater than 0")
    
    if monthly_expenses < 0:
        errors.append("Monthly expenses cannot be negative")
    
    if requested_amount < 1000:
        errors.append("Requested loan amount must be at least $1,000")
    
    if age < 18:
        errors.append("Applicant must be at least 18 years old")
    
    # Check if monthly expenses are reasonable vs income
    if annual_income > 0 and (monthly_expenses * 12) > (annual_income * 2):
        errors.append("Monthly expenses seem unusually high compared to income")
    
    return errors


def get_score_category(score: float) -> str:
    """Convert numeric score to category"""
    if score >= 80:
        return "Excellent"
    elif score >= 65:
        return "Good"
    elif score >= 50:
        return "Fair"
    elif score >= 35:
        return "Poor"
    else:
        return "Very Poor"


def system_info_page():
    """Display system information and status"""
    st.header("📊 System Information")
    
    # Backend Status
    st.subheader("🔧 Backend Status")
    backend_status = check_backend_connection()
    
    if backend_status['connected']:
        st.success("✅ Backend server is connected and operational")
        
        health_data = backend_status.get('data', {})
        
        # System components status
        components = health_data.get('components', {})
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric(
                "Scoring Engine", 
                "🟢 Operational" if components.get('scoring_engine') == 'operational' else "🔴 Error"
            )
        
        with col2:
            st.metric(
                "Document Processor",
                "🟢 Operational" if components.get('document_processor') == 'operational' else "🔴 Error"
            )
        
        with col3:
            ai_status = components.get('ai_pipeline', 'unavailable')
            if ai_status == 'operational':
                st.metric("AI Pipeline", "🟢 Operational")
            elif 'error' in ai_status:
                st.metric("AI Pipeline", "🔴 Error")
            else:
                st.metric("AI Pipeline", "🟡 Unavailable")
        
        # Display detailed health info
        if health_data:
            with st.expander("🔍 Detailed System Information"):
                st.json(health_data)
    else:
        st.error(f"❌ Backend server is not accessible: {backend_status['error']}")
        st.info(f"Expected backend URL: {Config.BACKEND_URL}")
    
    # Configuration
    st.subheader("⚙️ System Configuration")
    
    config_info = {
        "Backend URL": Config.BACKEND_URL,
        "LLM Model": Config.LLM_MODEL,
        "LLM Temperature": Config.LLM_TEMPERATURE,
        "GEMINI API Key Configured": "Yes" if Config.GEMINI_API_KEY else "No",
        "Max File Size": f"{Config.MAX_FILE_SIZE_MB} MB",
        "Supported File Types": ", ".join(Config.ALLOWED_FILE_TYPES)
    }
    
    for key, value in config_info.items():
        st.write(f"**{key}**: {value}")
    
    # Scoring Weights
    st.subheader("⚖️ Credit Scoring Weights")
    
    try:
        response = requests.get(f"{Config.BACKEND_URL}/scoring-weights", timeout=5)
        if response.status_code == 200:
            weights = response.json()
            
            # Create pie chart
            fig = px.pie(
                values=list(weights.values()),
                names=list(weights.keys()),
                title="5Cs Credit Scoring Weights"
            )
            st.plotly_chart(fig, use_container_width=True)
            
            # Display as table
            weights_df = pd.DataFrame([
                {"Category": k.title(), "Weight (%)": v} 
                for k, v in weights.items()
            ])
            st.dataframe(weights_df, hide_index=True)
        else:
            st.error("Could not fetch scoring weights from backend")
    except Exception as e:
        st.error(f"Error fetching scoring weights: {e}")


def about_page():
    """Display information about the system"""
    st.header("❓ About the AI Credit Scoring System")
    
    st.markdown("""
    ### 🎯 Overview
    
    This AI-powered credit scoring system evaluates loan applications using the traditional **5Cs of Credit** framework, 
    enhanced with modern AI explanations and document verification capabilities.
    
    ### 🏗️ The 5Cs of Credit
    
    Our system evaluates applicants across five key dimensions:
    
    1. **Character (25% weight)** - Payment history, creditworthiness, and reliability
    2. **Capacity (30% weight)** - Income vs expenses ratio, ability to repay the loan
    3. **Capital (20% weight)** - Available savings and assets 
    4. **Collateral (15% weight)** - Security or assets pledged for the loan
    5. **Conditions (10% weight)** - Loan purpose, external market conditions
    
    ### 🤖 AI Features
    
    - **Smart Document Processing**: Automatically extracts and verifies financial information from uploaded documents
    - **Intelligent Explanations**: AI-generated explanations help applicants understand their scores
    - **Personalized Recommendations**: Tailored suggestions for improving credit profiles
    - **Real-time Analysis**: Fast processing with detailed breakdowns
    
    ### 🛠️ Technology Stack
    
    - **Backend**: FastAPI with Python
    - **Frontend**: Streamlit for interactive web interface
    - **AI/ML**: LangChain + LangGraph for intelligent processing
    - **LLM**: GEMINI GPT models for explanations and insights
    - **Document Processing**: Advanced text extraction and verification
    
    ### 📊 Scoring Methodology
    
    Credit scores range from 0-100 and are categorized as:
    - **Excellent**: 80-100 (Low risk, best terms)
    - **Good**: 65-79 (Medium-low risk, good terms)
    - **Fair**: 50-64 (Medium risk, standard terms)  
    - **Poor**: 35-49 (High risk, limited approval)
    - **Very Poor**: 0-34 (Very high risk, likely denial)
    
    ### 🔒 Data Privacy
    
    This is a demonstration system. In production:
    - All data should be encrypted in transit and at rest
    - Personal information should be handled according to privacy regulations
    - Document uploads should be processed securely and deleted after analysis
    
    ### 👨‍💻 For Developers
    
    This system showcases:
    - Production-ready FastAPI backend architecture
    - Interactive Streamlit frontend development
    - LangChain/LangGraph integration for AI workflows
    - Document processing and verification pipelines
    - Comprehensive error handling and validation
    
    Perfect for hackathons, portfolios, or learning modern AI application development!
    """)
    
    # System Statistics (if backend is available)
    st.subheader("📈 System Statistics")
    
    try:
        # Try to get some basic stats
        backend_status = check_backend_connection()
        if backend_status['connected']:
            st.success("System is operational and ready to process applications!")
            
            # Mock statistics for demo
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("Applications Processed", "1,247", "+23")
            
            with col2:
                st.metric("Average Score", "72.3", "+1.2")
            
            with col3:
                st.metric("Approval Rate", "68.4%", "+2.1%")
            
            with col4:
                st.metric("Processing Time", "1.2s", "-0.3s")
        else:
            st.warning("Backend not available for statistics")
    
    except Exception as e:
        st.info("Statistics unavailable - this is expected in demo mode")


if __name__ == "__main__":
    main()