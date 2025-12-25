"""Group-based organization management."""

from typing import List, Dict

# Define compliance groups
GROUPS = {
    "payment_service_providers": {
        "group_id": "GRP001",
        "name": "Payment Service Providers",
        "description": "Digital payment platforms and wallets",
        "subscribed_frameworks": ["KYC", "AML", "Payments"],
        "members": ["paytm", "phonepe", "googlepay"],
        "notification_priority": "HIGH",
        "sla_hours": 4  # Notify within 4 hours
    },
    
    "digital_lenders": {
        "group_id": "GRP002",
        "name": "Digital Lending Platforms",
        "description": "NBFCs and digital lending companies",
        "subscribed_frameworks": ["KYC", "Lending", "AML"],
        "members": ["creditwise", "moneyview", "cashe"],
        "notification_priority": "HIGH",
        "sla_hours": 6
    },
    
    "traditional_banks": {
        "group_id": "GRP003",
        "name": "Traditional Banks",
        "description": "Licensed commercial banks",
        "subscribed_frameworks": ["KYC", "AML", "Payments", "Lending", "Securities"],
        "members": ["hdfc", "icici", "axis"],
        "notification_priority": "MEDIUM",
        "sla_hours": 24
    },
    
    "crypto_exchanges": {
        "group_id": "GRP004",
        "name": "Cryptocurrency Exchanges",
        "description": "Digital asset trading platforms",
        "subscribed_frameworks": ["AML", "Securities"],
        "members": ["wazirx", "coinswitch", "coindcx"],
        "notification_priority": "CRITICAL",
        "sla_hours": 2
    }
}


def get_groups_for_framework(framework: str) -> List[Dict]:
    """
    Find all groups that subscribe to a specific framework.
    
    Args:
        framework: Regulatory framework (KYC, AML, etc.)
        
    Returns:
        List of group dictionaries
    """
    affected_groups = []
    
    for group_key, group_data in GROUPS.items():
        if framework in group_data["subscribed_frameworks"]:
            affected_groups.append({
                "group_key": group_key,
                **group_data
            })
    
    return affected_groups


def get_group(group_key: str) -> Dict:
    """Get specific group details."""
    return GROUPS.get(group_key)


def get_all_groups() -> Dict:
    """Get all groups."""
    return GROUPS
