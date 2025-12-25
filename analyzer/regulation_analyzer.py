"""Regulation analyzer with multi-agent workflow."""

from typing import Dict, Tuple
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))

from agents.agent_orchestrator import AgentOrchestrator


class RegulationAnalyzer:
    """Analyzes regulations using multi-agent system."""
    
    def __init__(self):
        self.orchestrator = AgentOrchestrator()
        
    def analyze_for_user(self, regulation: Dict, user: Dict) -> Tuple[Dict, str]:
        """
        Analyze regulation for specific user.
        
        Returns:
            (analysis_dict, audit_report_str)
        """
        print(f"\n      🤖 Running personalized analysis...")
        
        # Run multi-agent workflow
        analysis, audit_report = self.orchestrator.analyze_regulation(regulation, user)
        
        # Ensure required fields for email
        if 'key_changes' not in analysis:
            analysis['key_changes'] = [
                change 
                for module in analysis.get('affected_modules', [])
                for change in module.get('changes_required', [])
            ]
        
        if 'recommendations' not in analysis:
            analysis['recommendations'] = [
                f"Update {m['module_name']}: {', '.join(m.get('changes_required', []))}"
                for m in analysis.get('affected_modules', [])[:3]
            ]
        
        if 'deadline' not in analysis:
            analysis['deadline'] = regulation.get('effective_date', 'TBD')
        
        return analysis, audit_report
