from fastapi import APIRouter, Depends, HTTPException, status
from typing import Any, Dict

from ....core.security import get_current_user, get_current_admin_user
from ....models.user import User

router = APIRouter()

@router.get("/usage", response_model=Dict[str, Any])
async def get_user_usage(
    current_user: User = Depends(get_current_user)
):
    """
    Get billing usage information for the current user
    """
    # In a real system, this would query a billing service or database
    # For demo purposes, we'll return mock data
    
    return {
        "current_month": {
            "scans_count": 15,
            "scans_limit": 100,
            "usage_percentage": 15
        },
        "subscription": {
            "plan": "Professional",
            "price": 49.99,
            "billing_cycle": "monthly",
            "next_billing_date": "2025-07-01"
        },
        "usage_history": [
            {"month": "January", "scans_count": 8},
            {"month": "February", "scans_count": 12},
            {"month": "March", "scans_count": 10},
            {"month": "April", "scans_count": 14},
            {"month": "May", "scans_count": 18},
            {"month": "June", "scans_count": 15}
        ]
    }

@router.get("/admin", response_model=Dict[str, Any])
async def get_billing_admin(
    current_user: User = Depends(get_current_admin_user)
):
    """
    Get billing administration information (admin only)
    """
    # In a real system, this would query a billing service or database
    # For demo purposes, we'll return mock data
    
    return {
        "total_revenue": {
            "current_month": 4950,
            "previous_month": 4500,
            "growth_percentage": 10
        },
        "active_subscriptions": {
            "basic": 45,
            "professional": 85,
            "enterprise": 12
        },
        "subscription_metrics": {
            "total_active": 142,
            "new_this_month": 8,
            "churn_rate": 1.2
        },
        "top_users": [
            {"user_id": "user123", "name": "Memorial Hospital", "plan": "Enterprise", "usage": 350},
            {"user_id": "user456", "name": "City Medical Center", "plan": "Enterprise", "usage": 280},
            {"user_id": "user789", "name": "University Clinic", "plan": "Professional", "usage": 120}
        ]
    }

@router.post("/subscribe", status_code=status.HTTP_200_OK)
async def subscribe_to_plan(
    plan_id: str,
    current_user: User = Depends(get_current_user)
):
    """
    Subscribe user to a billing plan
    """
    # In a real system, this would interact with a payment processor
    # For demo purposes, we'll just return a success message
    
    return {"message": f"Successfully subscribed to plan: {plan_id}"}

@router.post("/update-payment", status_code=status.HTTP_200_OK)
async def update_payment_method(
    payment_info: Dict[str, Any],
    current_user: User = Depends(get_current_user)
):
    """
    Update user payment method
    """
    # In a real system, this would interact with a payment processor
    # For demo purposes, we'll just return a success message
    
    return {"message": "Payment method updated successfully"}
