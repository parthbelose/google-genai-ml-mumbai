"""Generate HTML emails with PDF insights."""

from datetime import datetime
from typing import Dict


def generate_email(regulation: Dict, user: Dict, analysis: Dict, audit_report: str = None) -> str:
    """Generate HTML email with PDF extraction details."""
    
    severity_colors = {"HIGH": "#ff4444", "MEDIUM": "#ffaa00", "LOW": "#44ff44"}
    severity_emojis = {"HIGH": "🔴", "MEDIUM": "🟡", "LOW": "🟢"}
    
    severity = analysis.get("severity", "MEDIUM")
    color = severity_colors.get(severity, "#999")
    emoji = severity_emojis.get(severity, "⚪")
    total_effort = analysis.get('total_effort_days', 'TBD')
    
    # PDF-specific information
    circular_number = regulation.get('circular_number', 'N/A')
    pdf_key_changes = regulation.get('key_changes', [])
    
    html = f"""
<!DOCTYPE html>
<html>
<head>
    <style>
        body {{ font-family: Arial, sans-serif; line-height: 1.6; margin: 0; padding: 0; }}
        .header {{ background: #1a73e8; color: white; padding: 20px; text-align: center; }}
        .content {{ padding: 20px; max-width: 800px; margin: 0 auto; }}
        .severity-badge {{ background: {color}; color: white; padding: 10px 20px; 
                          border-radius: 5px; display: inline-block; font-weight: bold; }}
        .pdf-section {{ background: #e3f2fd; padding: 15px; margin: 15px 0; 
                        border-left: 4px solid #1976d2; border-radius: 4px; }}
        .module {{ background: #f8f9fa; padding: 15px; margin: 10px 0; 
                   border-left: 4px solid #1a73e8; border-radius: 4px; }}
        .module-header {{ font-weight: bold; color: #1a73e8; margin-bottom: 8px; }}
        .change {{ background: #e8f4f8; padding: 8px; margin: 4px 0; 
                   border-radius: 3px; font-size: 14px; }}
        .key-change {{ background: #fff3e0; padding: 10px; margin: 8px 0; 
                       border-left: 3px solid #ff9800; border-radius: 3px; }}
        .effort-box {{ background: #fff3e0; padding: 15px; margin: 15px 0; 
                       border-left: 4px solid #ff9800; border-radius: 4px; }}
        .footer {{ background: #f5f5f5; padding: 15px; text-align: center; color: #666; }}
        .button {{ background: #1a73e8; color: white; padding: 12px 24px; 
                   text-decoration: none; border-radius: 5px; display: inline-block; margin: 10px 5px; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>🔔 New Regulatory Update</h1>
        <p>AI-Powered Compliance Monitoring</p>
    </div>
    
    <div class="content">
        <h2>Hello {user['compliance_officer']},</h2>
        <p>A new regulation affects <strong>{user['name']}</strong>.</p>
        
        <hr>
        
        <h3>{emoji} {regulation['title']}</h3>
        <p><strong>Framework:</strong> {regulation['framework']}</p>
        <p><strong>Circular Number:</strong> {circular_number}</p>
        <p><strong>Issue Date:</strong> {regulation['issue_date']}</p>
        <p><strong>Effective Date:</strong> {regulation['effective_date']}</p>
        <p><strong>Impact Severity:</strong> <span class="severity-badge">{severity}</span></p>
        
        <h3>📋 Regulation Summary</h3>
        <p>{regulation['summary']}</p>
"""
    
    # Add PDF key changes if available
    change_analysis = regulation.get('change_analysis', {})
    
    if change_analysis and change_analysis.get('has_changes'):
        html += f"""
        <div style="background: #fff3cd; padding: 20px; margin: 20px 0; 
                    border-left: 4px solid #ff9800; border-radius: 4px;">
            <h3>🔄 Changes from Previous Version</h3>
            <p><strong>Previous Version:</strong> {change_analysis['old_version']['doc_id']} 
               (dated {change_analysis['old_version']['date']})</p>
            <p><strong>Similarity:</strong> {change_analysis['similarity_score']*100:.1f}%</p>
            
            <h4>📝 What Changed:</h4>
            <p>{change_analysis['summary']}</p>
"""
        
        # Show semantic changes
        if change_analysis.get('semantic_changes'):
            html += "<h4>🔍 Key Changes:</h4><ul>"
            for change in change_analysis['semantic_changes'][:5]:
                html += f"<li><strong>{change['type']}:</strong> {change['description']}</li>"
            html += "</ul>"
        
        html += "</div>"
    if pdf_key_changes:
        html += """
        <div class="pdf-section">
            <h4>📄 Key Changes from PDF Document</h4>
"""
        for i, change in enumerate(pdf_key_changes[:5], 1):
            html += f'            <div class="key-change">{i}. {change}</div>\n'
        
        html += """
        </div>
"""
    
    html += f"""
        <div class="effort-box">
            <strong>⏱️ Implementation Effort:</strong> {total_effort} days<br>
            <strong>🎯 Recommended Start:</strong> {analysis.get('recommended_start_date', 'Immediate')}
        </div>
        
        <h3>💼 Affected Modules</h3>
"""
    
    for module in analysis.get("affected_modules", []):
        html += f"""
        <div class="module">
            <div class="module-header">📦 {module['module_name']}</div>
            <p><strong>Complexity:</strong> {module.get('complexity', 'N/A')}/10 | 
               <strong>Effort:</strong> {module.get('estimated_effort_days', 'N/A')} days</p>
            <p><strong>Required Changes:</strong></p>
"""
        for change in module.get('changes_required', []):
            html += f'            <div class="change">• {change}</div>\n'
        html += '        </div>\n'
    
    html += f"""
        <h3>✅ Recommended Actions</h3>
        <ol>
"""
    for rec in analysis.get("recommendations", []):
        html += f'            <li>{rec}</li>\n'
    
    html += f"""
        </ol>
        
        <div style="background: #fff3cd; padding: 15px; margin: 20px 0; border-left: 4px solid #ff9800;">
            <strong>⏰ Action Required:</strong> Implement before <strong>{analysis.get('deadline', 'TBD')}</strong>
        </div>
        
        <div style="text-align: center;">
            <a href="{regulation['url']}" class="button">View Regulation</a>
        </div>
    </div>
    
    <div class="footer">
        <p><strong>ComplianceIQ AI Platform</strong></p>
        <p>Processed with PDF Intelligence</p>
        <p>{datetime.now().strftime("%B %d, %Y at %H:%M IST")}</p>
    </div>
</body>
</html>
"""
    return html
