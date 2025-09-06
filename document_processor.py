"""
Document processing and verification using LangChain
"""
import io
import re
import mimetypes
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path

import pypdf
from docx import Document as DocxDocument
from langchain.schema import Document
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import TextLoader, PyPDFLoader

from models import DocumentAnalysis, LoanApplicationRequest


class DocumentProcessor:
    """Handles document upload, parsing, and verification"""
    
    def __init__(self):
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            length_function=len,
            separators=["\n\n", "\n", " ", ""]
        )
        
        # Patterns for extracting financial information
        self.patterns = {
            'income': [
                r'annual\s+income[:\s]+\$?([0-9,]+(?:\.[0-9]{2})?)',
                r'yearly\s+salary[:\s]+\$?([0-9,]+(?:\.[0-9]{2})?)',
                r'gross\s+income[:\s]+\$?([0-9,]+(?:\.[0-9]{2})?)',
                r'salary[:\s]+\$?([0-9,]+(?:\.[0-9]{2})?)',
                r'\$([0-9,]+(?:\.[0-9]{2})?)\s+per\s+year',
            ],
            'monthly_income': [
                r'monthly\s+income[:\s]+\$?([0-9,]+(?:\.[0-9]{2})?)',
                r'monthly\s+salary[:\s]+\$?([0-9,]+(?:\.[0-9]{2})?)',
                r'\$([0-9,]+(?:\.[0-9]{2})?)\s+per\s+month',
            ],
            'expenses': [
                r'monthly\s+expenses[:\s]+\$?([0-9,]+(?:\.[0-9]{2})?)',
                r'total\s+expenses[:\s]+\$?([0-9,]+(?:\.[0-9]{2})?)',
                r'monthly\s+bills[:\s]+\$?([0-9,]+(?:\.[0-9]{2})?)',
            ],
            'employer': [
                r'employer[:\s]+([A-Za-z0-9\s&.,]+)',
                r'company[:\s]+([A-Za-z0-9\s&.,]+)',
                r'works?\s+at[:\s]+([A-Za-z0-9\s&.,]+)',
            ],
            'employment_duration': [
                r'employed\s+for[:\s]+([0-9]+)\s+years?',
                r'years?\s+of\s+employment[:\s]+([0-9]+)',
                r'tenure[:\s]+([0-9]+)\s+years?',
            ],
            'name': [
                r'name[:\s]+([A-Za-z\s]+)',
                r'full\s+name[:\s]+([A-Za-z\s]+)',
                r'employee[:\s]+([A-Za-z\s]+)',
            ]
        }
    
    def process_documents(
        self, 
        files: List[Dict[str, Any]], 
        application: LoanApplicationRequest
    ) -> Tuple[List[DocumentAnalysis], Dict[str, Any]]:
        """
        Process uploaded documents and extract relevant information
        
        Args:
            files: List of uploaded files with content and metadata
            application: The loan application data for cross-verification
            
        Returns:
            Tuple of (document analyses, extracted data summary)
        """
        document_analyses = []
        extracted_data = {}
        verification_results = {}
        
        for file_data in files:
            try:
                # Extract text from document
                text_content = self._extract_text(file_data)
                
                # Parse financial information
                parsed_data = self._parse_financial_data(text_content)
                
                # Verify against application data
                verification = self._verify_against_application(parsed_data, application)
                
                # Calculate confidence score
                confidence = self._calculate_confidence_score(parsed_data, verification)
                
                # Create analysis result
                analysis = DocumentAnalysis(
                    filename=file_data['filename'],
                    file_type=file_data['content_type'],
                    extracted_data=parsed_data,
                    verification_status=verification,
                    confidence_score=confidence
                )
                
                document_analyses.append(analysis)
                
                # Merge extracted data
                for key, value in parsed_data.items():
                    if value is not None:
                        extracted_data[key] = value
                
                # Update overall verification status
                for key, verified in verification.items():
                    if key not in verification_results:
                        verification_results[key] = []
                    verification_results[key].append(verified)
                
            except Exception as e:
                # Handle document processing errors
                error_analysis = DocumentAnalysis(
                    filename=file_data['filename'],
                    file_type=file_data.get('content_type', 'unknown'),
                    extracted_data={'error': str(e)},
                    verification_status={},
                    confidence_score=0.0
                )
                document_analyses.append(error_analysis)
        
        # Calculate overall verification summary
        summary_data = self._create_summary_data(extracted_data, verification_results)
        
        return document_analyses, summary_data
    
    def _extract_text(self, file_data: Dict[str, Any]) -> str:
        """Extract text content from various file types"""
        content = file_data['content']
        filename = file_data['filename']
        content_type = file_data.get('content_type', '')
        
        # Determine file type
        if content_type.startswith('text/') or filename.endswith('.txt'):
            return self._extract_text_from_txt(content)
        elif content_type == 'application/pdf' or filename.endswith('.pdf'):
            return self._extract_text_from_pdf(content)
        elif content_type.startswith('application/vnd.openxmlformats') or filename.endswith('.docx'):
            return self._extract_text_from_docx(content)
        else:
            # Try to decode as text
            try:
                if isinstance(content, bytes):
                    return content.decode('utf-8')
                return str(content)
            except:
                raise ValueError(f"Unsupported file type: {content_type}")
    
    def _extract_text_from_txt(self, content) -> str:
        """Extract text from plain text file"""
        if isinstance(content, bytes):
            return content.decode('utf-8', errors='ignore')
        return str(content)
    
    def _extract_text_from_pdf(self, content) -> str:
        """Extract text from PDF file"""
        try:
            if isinstance(content, bytes):
                pdf_file = io.BytesIO(content)
            else:
                pdf_file = io.StringIO(content)
            
            pdf_reader = pypdf.PdfReader(pdf_file)
            text = ""
            
            for page in pdf_reader.pages:
                text += page.extract_text() + "\n"
            
            return text
        except Exception as e:
            raise ValueError(f"Error extracting PDF text: {str(e)}")
    
    def _extract_text_from_docx(self, content) -> str:
        """Extract text from DOCX file"""
        try:
            if isinstance(content, bytes):
                doc_file = io.BytesIO(content)
            else:
                raise ValueError("DOCX content must be bytes")
            
            doc = DocxDocument(doc_file)
            text = ""
            
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
            
            return text
        except Exception as e:
            raise ValueError(f"Error extracting DOCX text: {str(e)}")
    
    def _parse_financial_data(self, text: str) -> Dict[str, Any]:
        """Parse financial information from text using regex patterns"""
        text_lower = text.lower()
        extracted_data = {}
        
        # Extract different types of financial information
        for data_type, patterns in self.patterns.items():
            values = []
            
            for pattern in patterns:
                matches = re.findall(pattern, text_lower, re.IGNORECASE)
                for match in matches:
                    if isinstance(match, tuple):
                        match = match[0]
                    
                    if data_type in ['income', 'monthly_income', 'expenses']:
                        # Clean and convert numeric values
                        clean_value = self._clean_numeric_value(match)
                        if clean_value is not None:
                            values.append(clean_value)
                    elif data_type in ['employment_duration']:
                        # Extract years as integer
                        try:
                            values.append(int(match))
                        except:
                            pass
                    else:
                        # String values (names, employers)
                        clean_text = self._clean_text_value(match)
                        if clean_text:
                            values.append(clean_text)
            
            # Store the most likely value
            if values:
                if data_type in ['income', 'monthly_income', 'expenses', 'employment_duration']:
                    # For numeric data, take the most common or median value
                    extracted_data[data_type] = max(set(values), key=values.count) if values else None
                else:
                    # For text data, take the first reasonable match
                    extracted_data[data_type] = values[0]
        
        # Convert monthly income to annual if needed
        if 'monthly_income' in extracted_data and 'income' not in extracted_data:
            extracted_data['income'] = extracted_data['monthly_income'] * 12
        
        return extracted_data
    
    def _clean_numeric_value(self, value_str: str) -> Optional[float]:
        """Clean and convert string to numeric value"""
        try:
            # Remove currency symbols, commas, and extra spaces
            clean_str = re.sub(r'[^\d.]', '', str(value_str))
            if clean_str:
                return float(clean_str)
        except:
            pass
        return None
    
    def _clean_text_value(self, text: str) -> Optional[str]:
        """Clean text value by removing extra whitespace and formatting"""
        if not text:
            return None
        
        # Remove extra whitespace and clean up
        clean_text = ' '.join(str(text).strip().split())
        
        # Filter out very short or obviously invalid values
        if len(clean_text) < 2 or clean_text.isdigit():
            return None
        
        return clean_text
    
    def _verify_against_application(
        self, 
        extracted_data: Dict[str, Any], 
        application: LoanApplicationRequest
    ) -> Dict[str, bool]:
        """Verify extracted data against application data"""
        verification = {}
        
        # Verify income
        if 'income' in extracted_data and extracted_data['income']:
            doc_income = extracted_data['income']
            app_income = application.annual_income
            
            # Allow 10% variance
            tolerance = 0.1
            if abs(doc_income - app_income) / app_income <= tolerance:
                verification['income_verified'] = True
                verification['income_discrepancy'] = False
            else:
                verification['income_verified'] = False
                verification['income_discrepancy'] = True
                # Store the discrepancy details
                extracted_data['income_discrepancy_amount'] = abs(doc_income - app_income)
                extracted_data['income_discrepancy_percent'] = abs(doc_income - app_income) / app_income
        
        # Verify name
        if 'name' in extracted_data and extracted_data['name']:
            doc_name = extracted_data['name'].lower()
            app_name = application.name.lower()
            
            # Simple name matching (can be improved with fuzzy matching)
            if doc_name in app_name or app_name in doc_name:
                verification['name_verified'] = True
            else:
                verification['name_verified'] = False
        
        # Verify employment duration
        if 'employment_duration' in extracted_data and application.years_of_employment:
            doc_years = extracted_data['employment_duration']
            app_years = application.years_of_employment
            
            if abs(doc_years - app_years) <= 1:  # Allow 1 year difference
                verification['employment_duration_verified'] = True
            else:
                verification['employment_duration_verified'] = False
        
        return verification
    
    def _calculate_confidence_score(
        self, 
        extracted_data: Dict[str, Any], 
        verification: Dict[str, bool]
    ) -> float:
        """Calculate confidence score for document analysis"""
        base_score = 0.5  # Start with neutral confidence
        
        # Boost confidence for each piece of data extracted
        data_points = ['income', 'name', 'employer', 'employment_duration']
        extracted_points = sum(1 for key in data_points if key in extracted_data and extracted_data[key])
        confidence_boost = (extracted_points / len(data_points)) * 0.3
        base_score += confidence_boost
        
        # Adjust based on verification results
        verified_count = sum(1 for verified in verification.values() if verified)
        total_verifications = len(verification)
        
        if total_verifications > 0:
            verification_ratio = verified_count / total_verifications
            verification_adjustment = (verification_ratio - 0.5) * 0.4  # -0.2 to +0.2
            base_score += verification_adjustment
        
        # Penalty for discrepancies
        if verification.get('income_discrepancy', False):
            base_score -= 0.2
        
        return max(0.0, min(1.0, base_score))
    
    def _create_summary_data(
        self, 
        extracted_data: Dict[str, Any], 
        verification_results: Dict[str, List[bool]]
    ) -> Dict[str, Any]:
        """Create summary of document processing results"""
        summary = {}
        
        # Overall verification status
        all_verifications = []
        for verifications in verification_results.values():
            all_verifications.extend(verifications)
        
        if all_verifications:
            overall_verified_rate = sum(all_verifications) / len(all_verifications)
            summary['overall_verification_rate'] = overall_verified_rate
            summary['all_documents_verified'] = overall_verified_rate >= 0.8
        else:
            summary['overall_verification_rate'] = 0.5
            summary['all_documents_verified'] = False
        
        # Specific verification flags
        summary['income_verified'] = any(verification_results.get('income_verified', [False]))
        summary['income_discrepancy'] = any(verification_results.get('income_discrepancy', [False]))
        summary['name_verified'] = any(verification_results.get('name_verified', [False]))
        summary['identity_verified'] = summary['name_verified']
        
        # Overall confidence
        summary['overall_confidence'] = summary['overall_verification_rate']
        
        # Include any important extracted data
        if 'income' in extracted_data:
            summary['document_income'] = extracted_data['income']
        
        if 'income_discrepancy_percent' in extracted_data:
            summary['income_discrepancy_percent'] = extracted_data['income_discrepancy_percent']
        
        return summary
    
    def get_supported_file_types(self) -> List[str]:
        """Return list of supported file types"""
        return ['.txt', '.pdf', '.docx']
    
    def validate_file(self, filename: str, content: bytes, max_size_mb: int = 10) -> Tuple[bool, str]:
        """Validate uploaded file"""
        # Check file extension
        file_ext = Path(filename).suffix.lower()
        if file_ext not in self.get_supported_file_types():
            return False, f"Unsupported file type: {file_ext}"
        
        # Check file size
        size_mb = len(content) / (1024 * 1024)
        if size_mb > max_size_mb:
            return False, f"File too large: {size_mb:.1f}MB (max {max_size_mb}MB)"
        
        # Basic content validation
        if len(content) == 0:
            return False, "Empty file"
        
        return True, "Valid file"