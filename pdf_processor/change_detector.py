"""Detect changes between document versions."""

import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from datetime import datetime
from difflib import SequenceMatcher, unified_diff
import re


class DocumentVersionManager:
    """Manage document versions for change detection."""
    
    def __init__(self):
        self.versions_dir = Path("data/versions")
        self.extracts_dir = Path("data/extracts")
        self.versions_dir.mkdir(parents=True, exist_ok=True)
        self.extracts_dir.mkdir(parents=True, exist_ok=True)
    
    def get_previous_version(self, regulation: Dict) -> Optional[Dict]:
        """Get the most recent previous version of this regulation type."""
        
        framework = regulation['framework']
        title_keywords = self._extract_keywords(regulation['title'])
        
        print(f"\n🔍 Searching for previous versions...")
        print(f"   Framework: {framework}")
        print(f"   Keywords: {', '.join(title_keywords[:3])}")
        
        # Load version index
        version_index = self._load_version_index()
        
        # Search for matching previous documents
        matches = []
        for doc_id, doc_info in version_index.items():
            if doc_info['framework'] == framework:
                # Check title similarity
                stored_keywords = set(self._extract_keywords(doc_info['title']))
                query_keywords = set(title_keywords)
                
                overlap = len(stored_keywords & query_keywords)
                if overlap >= 2:  # At least 2 keywords match
                    matches.append({
                        'doc_id': doc_id,
                        'info': doc_info,
                        'overlap': overlap
                    })
        
        if matches:
            # Sort by overlap and date
            matches.sort(key=lambda x: (x['overlap'], x['info']['timestamp']), reverse=True)
            best_match = matches[0]
            
            print(f"   ✅ Found previous version: {best_match['doc_id']}")
            print(f"      Date: {best_match['info']['timestamp']}")
            print(f"      Title: {best_match['info']['title'][:60]}...")
            
            # Load full previous document
            return self._load_document(best_match['doc_id'])
        
        print(f"   ℹ️  No previous version found (first time seeing this regulation)")
        return None
    
    def save_version(self, regulation: Dict):
        """Save this regulation as a version for future comparison."""
        
        doc_id = regulation['doc_id']
        
        # Update version index
        version_index = self._load_version_index()
        version_index[doc_id] = {
            'framework': regulation['framework'],
            'title': regulation['title'],
            'timestamp': regulation['issue_date'],
            'circular_number': regulation.get('circular_number', 'N/A')
        }
        self._save_version_index(version_index)
        
        print(f"\n💾 Saved as version: {doc_id}")
    
    def _extract_keywords(self, text: str) -> List[str]:
        """Extract meaningful keywords from text."""
        # Remove common words
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
                     'of', 'with', 'by', 'from', 'as', 'is', 'was', 'are', 'been', 'be',
                     'master', 'direction', 'guidelines', 'circular', 'notification'}
        
        # Extract words
        words = re.findall(r'\b[a-z]{3,}\b', text.lower())
        keywords = [w for w in words if w not in stop_words]
        
        return keywords[:10]  # Top 10 keywords
    
    def _load_version_index(self) -> Dict:
        """Load version index."""
        index_file = self.versions_dir / "index.json"
        if index_file.exists():
            with open(index_file, 'r') as f:
                return json.load(f)
        return {}
    
    def _save_version_index(self, index: Dict):
        """Save version index."""
        index_file = self.versions_dir / "index.json"
        with open(index_file, 'w') as f:
            json.dump(index, f, indent=2)
    
    def _load_document(self, doc_id: str) -> Dict:
        """Load a previously saved document."""
        json_file = self.extracts_dir / f"{doc_id}.json"
        text_file = self.extracts_dir / f"{doc_id}_fulltext.txt"
        
        if not json_file.exists():
            return None
        
        with open(json_file, 'r') as f:
            doc = json.load(f)
        
        if text_file.exists():
            with open(text_file, 'r') as f:
                doc['full_text'] = f.read()
        
        return doc


class ChangeDetector:
    """Detect and analyze changes between document versions."""
    
    def __init__(self):
        self.version_manager = DocumentVersionManager()
    
    def detect_changes(self, old_doc: Dict, new_doc: Dict) -> Dict:
        """Detect all changes between two document versions."""
        
        print(f"\n{'='*80}")
        print("🔍 CHANGE DETECTION ANALYSIS")
        print(f"{'='*80}")
        
        old_text = old_doc.get('full_text', '')
        new_text = new_doc.get('full_text', '')
        
        if not old_text or not new_text:
            return {"error": "Missing text for comparison"}
        
        # Calculate similarity
        similarity = SequenceMatcher(None, old_text, new_text).ratio()
        print(f"\n📊 Text Similarity: {similarity*100:.1f}%")
        
        # Line-by-line differences
        text_changes = self._detect_text_changes(old_text, new_text)
        
        # Semantic changes (amounts, dates, requirements)
        semantic_changes = self._detect_semantic_changes(old_doc, new_doc)
        
        # Key changes comparison
        key_changes_diff = self._compare_key_changes(
            old_doc.get('key_changes', []),
            new_doc.get('key_changes', [])
        )
        
        # Generate summary
        summary = self._generate_summary(text_changes, semantic_changes, key_changes_diff)
        
        changes = {
            "has_changes": similarity < 0.95,
            "similarity_score": similarity,
            "text_changes": text_changes,
            "semantic_changes": semantic_changes,
            "key_changes_diff": key_changes_diff,
            "summary": summary,
            "old_version": {
                "doc_id": old_doc['doc_id'],
                "date": old_doc.get('issue_date', 'Unknown')
            },
            "new_version": {
                "doc_id": new_doc['doc_id'],
                "date": new_doc.get('issue_date', 'Unknown')
            }
        }
        
        print(f"\n✅ Change detection complete")
        print(f"   Significant changes: {'YES' if changes['has_changes'] else 'NO'}")
        
        return changes
    
    def _detect_text_changes(self, old_text: str, new_text: str) -> Dict:
        """Detect line-by-line text changes."""
        old_lines = old_text.split('\n')
        new_lines = new_text.split('\n')
        
        diff = list(unified_diff(old_lines, new_lines, lineterm=''))
        
        additions = []
        removals = []
        
        for line in diff:
            if line.startswith('+ ') and not line.startswith('+++'):
                clean = line[2:].strip()
                if len(clean) > 10:  # Ignore very short lines
                    additions.append(clean)
            elif line.startswith('- ') and not line.startswith('---'):
                clean = line[2:].strip()
                if len(clean) > 10:
                    removals.append(clean)
        
        return {
            "additions": additions[:20],
            "removals": removals[:20],
            "addition_count": len(additions),
            "removal_count": len(removals)
        }
    
    def _detect_semantic_changes(self, old_doc: Dict, new_doc: Dict) -> List[Dict]:
        """Detect semantic changes (amounts, requirements, etc.)."""
        changes = []
        
        old_text = old_doc.get('full_text', '').lower()
        new_text = new_doc.get('full_text', '').lower()
        
        # 1. Amount/Limit Changes
        amount_changes = self._detect_amount_changes(old_text, new_text)
        if amount_changes:
            changes.append({
                "type": "AMOUNT_LIMIT_CHANGE",
                "description": "Transaction limits or amounts have been modified",
                "details": amount_changes
            })
        
        # 2. Date Changes
        if old_doc.get('effective_date') != new_doc.get('effective_date'):
            changes.append({
                "type": "EFFECTIVE_DATE_CHANGE",
                "description": "Effective date has changed",
                "old_date": old_doc.get('effective_date'),
                "new_date": new_doc.get('effective_date')
            })
        
        # 3. Requirement Changes
        requirement_changes = self._detect_requirement_changes(old_text, new_text)
        if requirement_changes:
            changes.extend(requirement_changes)
        
        return changes
    
    def _detect_amount_changes(self, old_text: str, new_text: str) -> List[Dict]:
        """Detect changes in monetary amounts."""
        # Pattern for Indian currency
        amount_pattern = r'₹?\s*(\d+(?:,\d+)*(?:\.\d+)?)\s*(lakh|crore|thousand)?'
        
        old_amounts = set(re.findall(amount_pattern, old_text))
        new_amounts = set(re.findall(amount_pattern, new_text))
        
        added_amounts = new_amounts - old_amounts
        removed_amounts = old_amounts - new_amounts
        
        if added_amounts or removed_amounts:
            return [{
                "added": [f"₹{a[0]} {a[1]}" for a in list(added_amounts)[:5]],
                "removed": [f"₹{r[0]} {r[1]}" for r in list(removed_amounts)[:5]]
            }]
        
        return []
    
    def _detect_requirement_changes(self, old_text: str, new_text: str) -> List[Dict]:
        """Detect changes in requirements."""
        changes = []
        
        keywords = {
            'mandatory': 'Mandatory requirements',
            'required': 'Required actions',
            'prohibited': 'Prohibited activities',
            'must': 'Must-do actions',
            'shall': 'Shall requirements'
        }
        
        for keyword, description in keywords.items():
            old_count = old_text.count(keyword)
            new_count = new_text.count(keyword)
            
            if abs(old_count - new_count) >= 2:
                changes.append({
                    "type": "REQUIREMENT_CHANGE",
                    "description": f"{description} changed",
                    "keyword": keyword,
                    "old_occurrences": old_count,
                    "new_occurrences": new_count,
                    "change": "increased" if new_count > old_count else "decreased"
                })
        
        return changes
    
    def _compare_key_changes(self, old_changes: List[str], new_changes: List[str]) -> Dict:
        """Compare key changes lists."""
        return {
            "old_count": len(old_changes),
            "new_count": len(new_changes),
            "new_points": [c for c in new_changes if c not in old_changes][:5],
            "removed_points": [c for c in old_changes if c not in new_changes][:5]
        }
    
    def _generate_summary(self, text_changes: Dict, semantic_changes: List, 
                         key_changes_diff: Dict) -> str:
        """Generate human-readable summary."""
        parts = []
        
        if text_changes['addition_count'] > 10:
            parts.append(f"{text_changes['addition_count']} new sections added")
        
        if text_changes['removal_count'] > 10:
            parts.append(f"{text_changes['removal_count']} sections removed")
        
        for change in semantic_changes:
            if change['type'] == 'AMOUNT_LIMIT_CHANGE':
                parts.append("Transaction limits modified")
            elif change['type'] == 'REQUIREMENT_CHANGE':
                parts.append(f"{change['description']}")
        
        if key_changes_diff['new_count'] > key_changes_diff['old_count']:
            parts.append(f"{key_changes_diff['new_count'] - key_changes_diff['old_count']} new key points")
        
        return "; ".join(parts) if parts else "Minor textual updates"
