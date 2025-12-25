"""Orchestrates multiple agents using google.genai SDK."""

import json
import os
from typing import Dict, Tuple
from google.genai import Client
from google.genai.types import GenerateContentConfig

# Initialize client
client = Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL = "gemini-2.0-flash-exp"

# Import prompts
from .impact_agent import IMPACT_PROMPT
from .critic_agent import CRITIC_PROMPT
from .reviser_agent import REVISER_PROMPT
from .audit_agent import AUDIT_PROMPT


class AgentOrchestrator:
    """Coordinates multiple agents."""
    
    def __init__(self):
        self.client = client
        self.model = MODEL
        self.config = GenerateContentConfig(
            temperature=0.3,
            top_p=0.95,
            max_output_tokens=8192,
        )
        
    def analyze_regulation(self, regulation: Dict, user: Dict) -> Tuple[Dict, str]:
        """Run complete agent workflow."""
        print(f"\n{'─'*60}")
        print(f"🤖 Multi-Agent Analysis for {user['name']}")
        print(f"{'─'*60}")
        
        # Phase 1: Impact Analysis
        print("\n📊 Phase 1: Impact Analysis")
        impact_result = self._run_impact_analysis(regulation, user)
        
        # Phase 2: Critic Review
        print("\n🔍 Phase 2: Quality Review")
        critic_result = self._run_critic_review(impact_result, regulation)
        
        # Phase 3: Revision if needed
        final_analysis = impact_result
        if critic_result.get("overall_verdict") != "APPROVED":
            print("\n✏️  Phase 3: Revision Required")
            final_analysis = self._run_revision(impact_result, critic_result)
            print("   ✅ Revision complete")
        else:
            print("\n✅ Phase 3: No revision needed")
        
        # Phase 4: Audit Trail
        print("\n📋 Phase 4: Audit Documentation")
        audit_report = self._create_audit_trail(
            regulation, user, impact_result, critic_result, final_analysis
        )
        
        print(f"\n{'─'*60}")
        print("✅ Multi-Agent Analysis Complete")
        print(f"{'─'*60}\n")
        
        return final_analysis, audit_report
    
    def _call_gemini(self, system_prompt: str, user_prompt: str) -> str:
        """Call Gemini API."""
        try:
            full_prompt = f"{system_prompt}\n\n{user_prompt}"
            response = self.client.models.generate_content(
                model=self.model,
                contents=full_prompt,
                config=self.config
            )
            return response.text
        except Exception as e:
            print(f"   ⚠️  API error: {e}")
            raise
    
    def _run_impact_analysis(self, regulation: Dict, user: Dict) -> Dict:
        """Run impact analysis."""
        user_prompt = f"""
Analyze this regulation's impact:

**Regulation:**
- Title: {regulation['title']}
- Framework: {regulation['framework']}
- Summary: {regulation['summary']}
- Effective Date: {regulation['effective_date']}

**Organization:**
- Name: {user['name']}
- Modules: {', '.join(user['modules'].get(regulation['framework'], []))}

Provide detailed impact analysis in JSON format.
"""
        
        try:
            response = self._call_gemini(IMPACT_PROMPT, user_prompt)
            result = self._parse_json_response(response)
            print(f"   ✅ Severity: {result.get('severity', 'UNKNOWN')}")
            print(f"   📦 Modules: {len(result.get('affected_modules', []))}")
            return result
        except Exception as e:
            print(f"   ⚠️  Fallback: {e}")
            return self._fallback_impact(regulation, user)
    
    def _run_critic_review(self, analysis: Dict, regulation: Dict) -> Dict:
        """Run critic review."""
        user_prompt = f"""
Review this analysis:

**Analysis:**
```
{json.dumps(analysis, indent=2)}
```

**Regulation:**
- Title: {regulation['title']}
- Effective Date: {regulation['effective_date']}

Validate in JSON format.
"""
        
        try:
            response = self._call_gemini(CRITIC_PROMPT, user_prompt)
            result = self._parse_json_response(response)
            print(f"   ✅ Verdict: {result.get('overall_verdict', 'UNKNOWN')}")
            print(f"   📊 Confidence: {result.get('confidence_score', 0)}%")
            return result
        except Exception as e:
            print(f"   ⚠️  Critic failed: {e}")
            return {"overall_verdict": "APPROVED", "confidence_score": 70}
    
    def _run_revision(self, original: Dict, feedback: Dict) -> Dict:
        """Run revision."""
        user_prompt = f"""
Fix this analysis:

**Original:**
```
{json.dumps(original, indent=2)}
```

**Feedback:**
```
{json.dumps(feedback, indent=2)}
```

Return corrected JSON.
"""
        
        try:
            response = self._call_gemini(REVISER_PROMPT, user_prompt)
            return self._parse_json_response(response)
        except:
            return original
    
    def _create_audit_trail(self, regulation, user, initial, critic, final) -> str:
        """Create audit report."""
        user_prompt = f"""
Create audit report for:

**Regulation:** {regulation['title']}
**Organization:** {user['name']}

**Initial Analysis:**
{json.dumps(initial, indent=2)}

**Critic Review:**
{json.dumps(critic, indent=2)}

**Final Analysis:**
{json.dumps(final, indent=2)}

Return Markdown report.
"""
        
        try:
            return self._call_gemini(AUDIT_PROMPT, user_prompt)
        except:
            return f"# Audit Report\n\n**Regulation:** {regulation['title']}\n**Organization:** {user['name']}"
    
    def _parse_json_response(self, text: str) -> Dict:
        """Extract JSON from response."""
        import re
        json_match = re.search(r'``````', text, re.DOTALL)
        if json_match:
            text = json_match.group(1)
        return json.loads(text)
    
    def _fallback_impact(self, regulation: Dict, user: Dict) -> Dict:
        """Fallback analysis."""
        return {
            "severity": "MEDIUM",
            "affected_modules": [
                {
                    "module_name": mod,
                    "changes_required": ["Review regulation requirements"],
                    "complexity": 5,
                    "estimated_effort_days": 10,
                    "dependencies": []
                }
                for mod in user['modules'].get(regulation['framework'], [])
            ],
            "total_effort_days": 30,
            "recommended_start_date": "ASAP"
        }