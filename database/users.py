"""User/Organization database with group membership."""

from typing import Dict, List

USERS = {
    "paytm": {
        "org_id": "ORG001",
        "name": "Paytm Payments Bank",
        "email": "compliance@paytm.com",
        "compliance_officer": "Rajesh Kumar",
        "group_membership": ["payment_service_providers"],
        "subscribed_frameworks": ["KYC", "AML", "Payments"],
        "modules": {
            "KYC": ["kyc_service", "video_kyc_module", "aadhaar_verification"],
            "AML": ["transaction_monitoring", "alert_system"],
            "Payments": ["payment_gateway", "upi_service", "wallet_system"]
        }
    },
    
    "phonepe": {
        "org_id": "ORG002",
        "name": "PhonePe Private Limited",
        "email": "compliance@phonepe.com",
        "compliance_officer": "Priya Sharma",
        "group_membership": ["payment_service_providers"],
        "subscribed_frameworks": ["KYC", "Payments"],
        "modules": {
            "KYC": ["identity_verification", "document_upload", "pan_verification"],
            "Payments": ["payment_gateway", "transaction_limits", "settlement_engine"]
        }
    },
    
    "googlepay": {
        "org_id": "ORG003",
        "name": "Google Pay India",
        "email": "compliance@googlepay.com",
        "compliance_officer": "Amit Verma",
        "group_membership": ["payment_service_providers"],
        "subscribed_frameworks": ["KYC", "Payments"],
        "modules": {
            "KYC": ["kyc_service", "identity_check"],
            "Payments": ["payment_engine", "upi_integration"]
        }
    },
    
    "creditwise": {
        "org_id": "ORG004",
        "name": "CreditWise Digital Lending",
        "email": "compliance@creditwise.in",
        "compliance_officer": "Sneha Patel",
        "group_membership": ["digital_lenders"],
        "subscribed_frameworks": ["KYC", "Lending", "AML"],
        "modules": {
            "KYC": ["kyc_service", "identity_verification"],
            "Lending": ["loan_origination", "credit_scoring", "disbursement"],
            "AML": ["transaction_monitoring", "risk_assessment"]
        }
    },
    
    "hdfc": {
        "org_id": "ORG005",
        "name": "HDFC Bank",
        "email": "compliance@hdfcbank.com",
        "compliance_officer": "Ramesh Kumar",
        "group_membership": ["traditional_banks"],
        "subscribed_frameworks": ["KYC", "AML", "Payments", "Lending"],
        "modules": {
            "KYC": ["kyc_platform", "video_kyc", "ckyc_integration"],
            "AML": ["transaction_monitoring", "suspicious_activity_reports", "risk_engine"],
            "Payments": ["core_banking", "payment_gateway", "rtgs_neft"],
            "Lending": ["loan_management", "credit_assessment", "collections"]
        }
    }
}


def get_user(user_key: str) -> Dict:
    """Get specific user."""
    return USERS.get(user_key)


def get_users_in_group(group_key: str) -> List[Dict]:
    """Get all users that are members of a specific group."""
    users_in_group = []
    
    for user_key, user_data in USERS.items():
        if group_key in user_data.get("group_membership", []):
            users_in_group.append({
                "user_key": user_key,
                **user_data
            })
    
    return users_in_group


def get_all_users() -> Dict:
    """Get all users."""
    return USERS
