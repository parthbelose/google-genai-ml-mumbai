"""Real PDF extraction system."""

import pdfplumber
import PyPDF2
import re
from pathlib import Path
from typing import Dict, List, Optional
import json
from datetime import datetime
import hashlib
from .change_detector import DocumentVersionManager, ChangeDetector

class RealPDFExtractor:
    """Extract content from actual PDF files."""
    
    def __init__(self):
        self.data_dir = Path("data/pdfs")
        self.extracts_dir = Path("data/extracts")
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.extracts_dir.mkdir(parents=True, exist_ok=True)
        self.version_manager = DocumentVersionManager()
        self.change_detector = ChangeDetector()
    
    def process_pdf(self, pdf_path: Path) -> Optional[Dict]:
        """Process a PDF file and extract all information."""
        
        if not pdf_path.exists():
            print(f"❌ PDF not found: {pdf_path}")
            return None
        
        print(f"\n{'='*80}")
        print(f"📄 Processing PDF: {pdf_path.name}")
        print(f"{'='*80}")
        
        # Generate doc ID from filename
        doc_id = self._generate_doc_id(pdf_path)
        
        # Extract text
        full_text = self._extract_text_pdfplumber(pdf_path)
        
        if not full_text:
            print("⚠️  Trying alternate extraction method...")
            full_text = self._extract_text_pypdf2(pdf_path)
        
        if not full_text:
            print("❌ Could not extract text from PDF")
            return None
        
        print(f"✅ Extracted {len(full_text)} characters from {self._count_pages(pdf_path)} pages")
        
        # Extract metadata
        metadata = self._extract_metadata(full_text, pdf_path)
        
        # Classify framework
        framework = self._classify_framework(full_text, metadata)
        
        # Build regulation object
        regulation = {
            "doc_id": doc_id,
            "title": metadata.get("title", pdf_path.stem),
            "framework": framework,
            "issue_date": metadata.get("issue_date", datetime.now().strftime("%Y-%m-%d")),
            "effective_date": metadata.get("effective_date", "TBD"),
            "url": f"file://{pdf_path.absolute()}",
            "summary": metadata.get("summary", ""),
            "key_changes": metadata.get("key_changes", []),
            "circular_number": metadata.get("circular_number", "N/A"),
            "full_text": full_text,
            "is_new": True
        }
        
        print(f"\n{'─'*80}")
        print("🔍 CHECKING FOR PREVIOUS VERSIONS")
        print(f"{'─'*80}")
        previous_version = self.version_manager.get_previous_version(regulation)
        
        if previous_version:
            # DETECT CHANGES
            changes = self.change_detector.detect_changes(previous_version, regulation)
            regulation['change_analysis'] = changes
            regulation['is_update'] = True
            regulation['replaces'] = previous_version['doc_id']
            
            print(f"\n📋 Change Summary:")
            print(f"   {changes['summary']}")
            
        else:
            regulation['is_update'] = False
            print(f"\n   ℹ️  First version - no comparison available")
        
        # SAVE AS NEW VERSION
        self._save_extraction(doc_id, regulation)
        self.version_manager.save_version(regulation)
        
        return regulation

    
    def _extract_text_pdfplumber(self, pdf_path: Path) -> str:
        """Extract text using pdfplumber (better for tables)."""
        try:
            full_text = ""
            with pdfplumber.open(pdf_path) as pdf:
                for page in pdf.pages:
                    text = page.extract_text()
                    if text:
                        full_text += text + "\n\n"
            return full_text.strip()
        except Exception as e:
            print(f"   ⚠️  pdfplumber failed: {e}")
            return ""
    
    def _extract_text_pypdf2(self, pdf_path: Path) -> str:
        """Fallback extraction using PyPDF2."""
        try:
            full_text = ""
            with open(pdf_path, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                for page in reader.pages:
                    text = page.extract_text()
                    if text:
                        full_text += text + "\n\n"
            return full_text.strip()
        except Exception as e:
            print(f"   ⚠️  PyPDF2 failed: {e}")
            return ""
    
    def _count_pages(self, pdf_path: Path) -> int:
        """Count pages in PDF."""
        try:
            with open(pdf_path, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                return len(reader.pages)
        except:
            return 0
    
    def _generate_doc_id(self, pdf_path: Path) -> str:
        """Generate unique document ID."""
        file_hash = hashlib.md5(pdf_path.name.encode()).hexdigest()[:8]
        return f"PDF_{file_hash}_{datetime.now().strftime('%Y%m%d')}"
    
    def _extract_metadata(self, full_text: str, pdf_path: Path) -> Dict:
        """Extract metadata from text."""
        metadata = {
            "title": None,
            "issue_date": None,
            "effective_date": None,
            "circular_number": None,
            "summary": None,
            "key_changes": []
        }
        
        lines = [l.strip() for l in full_text.split('\n') if l.strip()]
        
        # Extract circular number
        for line in lines[:15]:
            # RBI format
            if match := re.search(r'RBI/\d{4}-?\d{0,2}/\d+', line):
                metadata["circular_number"] = match.group()
            # DBR format
            elif match := re.search(r'DBR\.\w+\.\d+/\d+', line):
                metadata["circular_number"] = match.group()
            # Generic circular
            elif 'circular' in line.lower() and re.search(r'\d+', line):
                metadata["circular_number"] = line
        
        # Extract title/subject
        for i, line in enumerate(lines[:25]):
            if any(keyword in line.lower() for keyword in ['subject:', 'subject –', 'master direction', 'guidelines on']):
                # Take next line or current line
                if ':' in line:
                    metadata["title"] = line.split(':', 1)[1].strip()
                elif i+1 < len(lines):
                    metadata["title"] = lines[i+1]
                break
        
        if not metadata["title"]:
            # Use filename
            metadata["title"] = pdf_path.stem.replace('_', ' ').replace('-', ' ')
        
        # Extract dates
        date_patterns = [
            (r'(?:effective|effect)\s+(?:from|date)[\s:]+(\d{1,2}[-/\s]\w+[-/\s]\d{4})', 'effective'),
            (r'(?:date|dated)[\s:]+(\d{1,2}[-/\s]\w+[-/\s]\d{4})', 'issue'),
            (r'(\d{1,2}[-/\s]\w+[-/\s]\d{4})', 'general')
        ]
        
        for pattern, date_type in date_patterns:
            for match in re.finditer(pattern, full_text, re.IGNORECASE):
                date_str = match.group(1)
                parsed_date = self._parse_date(date_str)
                
                if date_type == 'effective' and not metadata["effective_date"]:
                    metadata["effective_date"] = parsed_date
                elif date_type == 'issue' and not metadata["issue_date"]:
                    metadata["issue_date"] = parsed_date
                elif not metadata["issue_date"]:
                    metadata["issue_date"] = parsed_date
        
        # Extract summary (first meaningful paragraph)
        summary_lines = []
        started = False
        for line in lines:
            if len(line) > 50 and not line.isupper():
                started = True
                summary_lines.append(line)
                if len(' '.join(summary_lines)) > 300:
                    break
            elif started and len(summary_lines) > 0:
                break
        
        metadata["summary"] = ' '.join(summary_lines[:3]) if summary_lines else metadata["title"]
        
        # Extract key changes
        metadata["key_changes"] = self._extract_key_changes(full_text)
        
        return metadata
    
    def _parse_date(self, date_str: str) -> str:
        """Parse date from various formats."""
        from dateutil import parser
        try:
            dt = parser.parse(date_str, fuzzy=True)
            return dt.strftime("%Y-%m-%d")
        except:
            return date_str
    
    def _extract_key_changes(self, text: str) -> List[str]:
        """Extract key changes/points from text."""
        changes = []
        
        # Method 1: Numbered points (1., 2., etc.)
        numbered = re.findall(r'^\s*(\d+)\.\s+(.+?)(?=\n\s*\d+\.|$)', text, re.MULTILINE | re.DOTALL)
        for num, content in numbered[:10]:
            clean = ' '.join(content.split())[:250]
            if len(clean) > 30:
                changes.append(clean)
        
        # Method 2: Bullet points
        if not changes:
            bullets = re.findall(r'^\s*[•●○▪▫■□\-\*]\s+(.+?)(?=\n\s*[•●○▪▫■□\-\*]|$)', text, re.MULTILINE)
            changes = [b.strip()[:250] for b in bullets[:10] if len(b.strip()) > 30]
        
        # Method 3: Paragraphs with strong indicators
        if not changes:
            indicators = ['shall', 'must', 'required', 'mandatory', 'prohibited', 'allowed']
            paragraphs = text.split('\n\n')
            for para in paragraphs[:15]:
                if any(ind in para.lower() for ind in indicators) and len(para) > 50:
                    clean = ' '.join(para.split())[:250]
                    changes.append(clean)
                    if len(changes) >= 5:
                        break
        
        return changes[:10]  # Limit to 10 key changes
    
    def _classify_framework(self, text: str, metadata: Dict) -> str:
        """Classify document into regulatory framework."""
        text_lower = text.lower()
        title_lower = (metadata.get("title") or "").lower()
        combined = text_lower + " " + title_lower
        
        # KYC
        if any(k in combined for k in ['kyc', 'know your customer', 'customer due diligence', 'cdd', 'customer identification']):
            return "KYC"
        
        # AML
        if any(k in combined for k in ['aml', 'anti-money laundering', 'money laundering', 'suspicious transaction', 'terrorist financing']):
            return "AML"
        
        # Payments
        if any(k in combined for k in ['payment', 'upi', 'neft', 'rtgs', 'digital payment', 'prepaid', 'wallet', 'ppi']):
            return "Payments"
        
        # Lending
        if any(k in combined for k in ['lending', 'loan', 'credit', 'borrower', 'nbfc', 'digital lending']):
            return "Lending"
        
        # Securities
        if any(k in combined for k in ['securities', 'investment', 'mutual fund', 'stock exchange']):
            return "Securities"
        
        return "General"
    
    def _save_extraction(self, doc_id: str, regulation: Dict):
        """Save extracted data to JSON."""
        output_file = self.extracts_dir / f"{doc_id}.json"
        
        save_data = regulation.copy()
        # Don't save full text in main file (too large)
        full_text = save_data.pop('full_text')
        
        # Save main data
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(save_data, f, indent=2, ensure_ascii=False)
        
        # Save full text separately
        text_file = self.extracts_dir / f"{doc_id}_fulltext.txt"
        with open(text_file, 'w', encoding='utf-8') as f:
            f.write(full_text)
        
        print(f"\n💾 Saved extraction:")
        print(f"   • Data: {output_file}")
        print(f"   • Text: {text_file}")
    
    def list_available_pdfs(self) -> List[Path]:
        """List all PDFs in the data directory."""
        return list(self.data_dir.glob("*.pdf"))
