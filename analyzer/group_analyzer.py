"""Group-level impact analyzer."""

from typing import Dict, List


class GroupImpactAnalyzer:
    """Analyzes impact at group level."""
    
    def analyze_group_impact(self, regulation: Dict, group: Dict) -> Dict:
        """Quick group-level impact check."""
        framework = regulation["framework"]
        
        if framework not in group["subscribed_frameworks"]:
            return {
                "is_affected": False,
                "reason": f"Group doesn't subscribe to {framework}"
            }
        
        impact = {
            "is_affected": True,
            "group_name": group["name"],
            "framework": framework,
            "member_count": len(group["members"]),
            "notification_priority": group["notification_priority"],
            "sla_hours": group["sla_hours"]
        }
        
        print(f"\n📢 '{group['name']}' is AFFECTED")
        print(f"   Framework: {framework}")
        print(f"   Members: {impact['member_count']}")
        print(f"   Priority: {impact['notification_priority']}")
        
        return impact
