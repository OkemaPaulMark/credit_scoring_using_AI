# 🏦 AI-Powered Credit Scoring System

A production-ready prototype of an AI-powered credit scoring and loan recommendation system built with **FastAPI**, **Streamlit**, **LangChain/LangGraph**, and **OpenAI GPT models**.

## 🌟 Features

### Core Functionality
- **5Cs Credit Analysis**: Character, Capacity, Capital, Collateral, Conditions
- **AI-Powered Explanations**: Natural language explanations of credit decisions
- **Document Verification**: Upload and verify supporting documents (PDFs, DOCX, TXT)
- **Real-time Scoring**: Fast credit assessment with detailed breakdowns
- **Interactive Dashboard**: Beautiful Streamlit frontend with visualizations

### AI Capabilities
- **LangChain Integration**: Structured AI workflows for credit analysis
- **LangGraph Orchestration**: Multi-step reasoning and explanation generation
- **Document Processing**: Automatic extraction and cross-verification of financial data
- **Personalized Recommendations**: Tailored suggestions for credit improvement

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Streamlit     │◄──►│    FastAPI      │◄──►│   LangChain     │
│   Frontend      │    │    Backend      │    │   AI Pipeline   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         │              ┌─────────────────┐              │
         │              │  Document       │              │
         │              │  Processor      │              │
         │              └─────────────────┘              │
         │                       │                       │
         │              ┌─────────────────┐              │
         └─────────────►│  Credit Scoring │◄─────────────┘
                        │  Engine         │
                        └─────────────────┘
```

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- OpenAI API Key (for AI explanations)
- Git

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd ai-credit-scoring-system
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Setup environment variables**
   ```bash
   cp .env.template .env
   # Edit .env and add your OpenAI API key
   ```

5. **Start the backend server**
   ```bash
   python backend.py
   ```

6. **Start the frontend (in a new terminal)**
   ```bash
   streamlit run app.py
   ```

7. **Open your browser**
   - Frontend: http://localhost:8501
   - Backend API docs: http://localhost:8000/docs

## 📊 The 5Cs of Credit

Our system evaluates loan applications across five key dimensions:

| Category | Weight | Description |
|----------|--------|-------------|
| **Character** | 25% | Payment history, creditworthiness, reliability |
| **Capacity** | 30% | Income vs expenses, ability to repay |
| **Capital** | 20% | Available savings and assets |
| **Collateral** | 15% | Security/assets pledged for the loan |
| **Conditions** | 10% | Loan purpose, market conditions |

### Scoring Scale
- **Excellent (80-100)**: Low risk, best loan terms
- **Good (65-79)**: Medium-low risk, favorable terms
- **Fair (50-64)**: Medium risk, standard terms
- **Poor (35-49)**: High risk, limited approval
- **Very Poor (0-34)**: Very high risk, likely denial

## 🤖 AI Pipeline

The system uses **LangGraph** to orchestrate a multi-step AI workflow:

1. **Score Calculation**: Compute 5Cs scores using traditional credit metrics
2. **AI Analysis**: Generate natural language explanations using GPT
3. **Recommendations**: Provide personalized improvement suggestions
4. **Document Verification**: Cross-check uploaded documents with application data

## 📋 API Endpoints

### Main Endpoints
- `POST /score` - Submit loan application and get credit score
- `GET /health` - System health check
- `GET /loan-purposes` - Available loan purposes
- `GET /employment-types` - Available employment types
- `GET /scoring-weights` - Current 5Cs weights

### Example Request
```python
import requests

response = requests.post('http://localhost:8000/score', data={
    'name': 'John Doe',
    'age': 35,
    'employment_type': 'full_time',
    'annual_income': 75000,
    'monthly_expenses': 3000,
    'savings': 25000,
    'requested_amount': 200000,
    'loan_purpose': 'home_purchase',
    # ... other fields
})
```

## 📄 Document Processing

The system supports automatic document processing and verification:

### Supported Formats
- **PDF**: Bank statements, pay stubs
- **DOCX**: Employment letters, financial documents  
- **TXT**: Plain text financial records

### Verification Features
- Income verification against pay stubs
- Cross-checking declared vs document values
- Confidence scoring for document authenticity
- Automatic penalty for discrepancies

## 🔧 Configuration

Key configuration options in `config.py`:

```python
# Scoring weights (must sum to 100)
WEIGHTS = {
    "character": 25,
    "capacity": 30, 
    "capital": 20,
    "collateral": 15,
    "conditions": 10
}

# Score thresholds
EXCELLENT_SCORE = 80
GOOD_SCORE = 65
FAIR_SCORE = 50
POOR_SCORE = 35
```

## 🧪 Testing

### Manual Testing
1. Start both backend and frontend
2. Use the Streamlit interface to submit test applications
3. Try uploading sample documents (provided in `/test_documents/`)

### Sample Test Data
The system includes realistic test scenarios:
- High-income, excellent credit applicant
- Self-employed with variable income  
- First-time borrower with limited history
- Applicant with high debt-to-income ratio

## 🎯 Hackathon Demo Tips

### Quick Demo Flow
1. **Show the architecture** - Explain the 5Cs framework
2. **Live application** - Fill out a loan application
3. **Upload documents** - Demonstrate document verification
4. **Review results** - Show AI explanations and visualizations
5. **Modify inputs** - Show how scores change dynamically

### Key Selling Points
- ✅ Production-ready code architecture
- ✅ Modern AI integration (LangChain/LangGraph)
- ✅ Comprehensive document processing
- ✅ Beautiful, interactive frontend
- ✅ Explainable AI decisions
- ✅ Modular, extensible design

## 🔐 Security & Production Notes

### Current Limitations (Demo Mode)
- Mock credit history data
- Simplified document verification
- No database persistence
- Basic error handling

### Production Considerations
- Add database integration (PostgreSQL, MongoDB)
- Implement proper authentication/authorization
- Add comprehensive logging and monitoring
- Encrypt sensitive data at rest and in transit
- Add rate limiting and input sanitization
- Implement proper document storage (S3, etc.)
- Add comprehensive test suite

## 📚 Tech Stack

### Backend
- **FastAPI**: High-performance async API framework
- **Pydantic**: Data validation and serialization
- **LangChain**: LLM application framework
- **LangGraph**: AI workflow orchestration

### Frontend  
- **Streamlit**: Interactive web application framework
- **Plotly**: Interactive data visualizations
- **Pandas**: Data manipulation and analysis

### AI/ML
- **OpenAI GPT**: Language model for explanations
- **LangSmith**: Observability (optional)
- **PyPDF2**: PDF document processing

## 🤝 Contributing

This is a hackathon/demo project, but contributions are welcome:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

MIT License - feel free to use this code for learning, portfolios, or building your own credit scoring systems!

## 🙋‍♂️ Support

For questions or issues:
- Check the `/docs` endpoint for API documentation
- Review the code comments for implementation details
- Open an issue for bugs or feature requests

---

**Built with ❤️ for the AI/ML community**

Perfect for hackathons, portfolios, and learning modern AI application development!