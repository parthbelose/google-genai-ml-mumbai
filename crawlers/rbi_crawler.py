"""Production RBI crawler with real scraping."""

import requests
from bs4 import BeautifulSoup
from datetime import datetime
from typing import List, Dict
import hashlib
import time
from .base_crawler import BaseCrawler


class RBICrawler(BaseCrawler):
    """Real RBI website crawler."""
    
    def __init__(self):
        super().__init__("RBI")
        self.base_url = "https://www.rbi.org.in"
        self.circulars_url = f"{self.base_url}/Scripts/BS_CircularIndexDisplay.aspx"
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Compliance Bot) AppleWebKit/537.36'
        })
        
        # Store seen document hashes to detect new ones
        self.seen_docs = self._load_seen_docs()
    
    def check_for_updates(self) -> List[Dict]:
        """Scrape RBI website for new circulars."""
        print(f"\n🔍 [{datetime.now().strftime('%H:%M:%S')}] Crawling RBI website...")
        
        try:
            response = self.session.get(self.circulars_url, timeout=30)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            new_regulations = []
            
            # Parse the circulars table
            circular_table = soup.find('table', {'class': 'tablebg'})
            
            if circular_table:
                rows = circular_table.find_all('tr')[1:]  # Skip header
                
                for row in rows[:10]:  # Check last 10 circulars
                    cols = row.find_all('td')
                    
                    if len(cols) >= 3:
                        date_str = cols[0].get_text(strip=True)
                        title = cols[1].get_text(strip=True)
                        link_tag = cols[1].find('a')
                        
                        if link_tag and 'href' in link_tag.attrs:
                            url = self.base_url + link_tag['href']
                            doc_hash = hashlib.md5(url.encode()).hexdigest()
                            
                            # Check if this is a new document
                            if doc_hash not in self.seen_docs:
                                framework = self._classify_framework(title)
                                
                                regulation = {
                                    "doc_id": f"RBI_{doc_hash[:12]}",
                                    "title": title,
                                    "framework": framework,
                                    "issue_date": self._parse_date(date_str),
                                    "effective_date": None,  # Parse from PDF
                                    "url": url,
                                    "summary": None,  # Extract from PDF
                                    "is_new": True
                                }
                                
                                # Download and parse PDF
                                self._enrich_regulation_data(regulation)
                                
                                new_regulations.append(regulation)
                                self.seen_docs.add(doc_hash)
                
                self._save_seen_docs()
            
            print(f"✅ Found {len(new_regulations)} new regulation(s)")
            self.last_check = datetime.now()
            return new_regulations
            
        except Exception as e:
            print(f"❌ Crawling failed: {e}")
            return []
    
    def _classify_framework(self, title: str) -> str:
        """Classify regulation into framework based on title."""
        title_lower = title.lower()
        
        if any(word in title_lower for word in ['kyc', 'know your customer', 'customer identification']):
            return "KYC"
        elif any(word in title_lower for word in ['aml', 'anti-money laundering', 'suspicious']):
            return "AML"
        elif any(word in title_lower for word in ['payment', 'upi', 'neft', 'rtgs']):
            return "Payments"
        elif any(word in title_lower for word in ['lending', 'loan', 'credit']):
            return "Lending"
        else:
            return "General"
    
    def _parse_date(self, date_str: str) -> str:
        """Parse date from RBI format."""
        try:
            # RBI uses format: "Jan 10, 2025"
            dt = datetime.strptime(date_str, "%b %d, %Y")
            return dt.strftime("%Y-%m-%d")
        except:
            return datetime.now().strftime("%Y-%m-%d")
    
    def _enrich_regulation_data(self, regulation: Dict):
        """Download PDF and extract summary, effective date."""
        try:
            import pdfplumber
            
            # Download PDF
            pdf_response = self.session.get(regulation['url'], timeout=60)
            pdf_path = f"/tmp/{regulation['doc_id']}.pdf"
            
            with open(pdf_path, 'wb') as f:
                f.write(pdf_response.content)
            
            # Extract text
            with pdfplumber.open(pdf_path) as pdf:
                full_text = ""
                for page in pdf.pages[:3]:  # First 3 pages
                    full_text += page.extract_text()
                
                # Extract summary (first few lines)
                lines = full_text.split('\n')
                regulation['summary'] = ' '.join(lines[:5])
                
                # Try to find effective date
                import re
                date_patterns = [
                    r'effective from\s+(\d{1,2}\s+\w+\s+\d{4})',
                    r'with effect from\s+(\d{1,2}\s+\w+\s+\d{4})',
                    r'from\s+(\d{1,2}\s+\w+\s+\d{4})'
                ]
                
                for pattern in date_patterns:
                    match = re.search(pattern, full_text, re.IGNORECASE)
                    if match:
                        regulation['effective_date'] = self._parse_date(match.group(1))
                        break
            
        except Exception as e:
            print(f"   ⚠️  PDF extraction failed: {e}")
            regulation['summary'] = regulation['title']
    
    def _load_seen_docs(self) -> set:
        """Load previously seen document hashes."""
        import json
        from pathlib import Path
        
        cache_file = Path("data/seen_docs.json")
        if cache_file.exists():
            with open(cache_file, 'r') as f:
                return set(json.load(f))
        return set()
    
    def _save_seen_docs(self):
        """Save seen document hashes."""
        import json
        from pathlib import Path
        
        cache_dir = Path("data")
        cache_dir.mkdir(exist_ok=True)
        
        with open(cache_dir / "seen_docs.json", 'w') as f:
            json.dump(list(self.seen_docs), f)
