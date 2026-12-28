from enum import Enum


class RiskLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class PermissionEngine:

    def __init__(self):

        # Defines which risk levels require administrator approval.
        self.approval_required = {
            RiskLevel.LOW: False,
            RiskLevel.MEDIUM: False,
            RiskLevel.HIGH: True,
            RiskLevel.CRITICAL: True
        }

        # Risk levels that JARVIS is never allowed
        # to execute automatically.
        self.blocked_risk_levels = {
            RiskLevel.CRITICAL
        }

    def check_permission(self, risk_level: str) -> dict:

        # -----------------------------------
        # 1. Validate risk level
        # -----------------------------------

        try:
            risk = RiskLevel(risk_level.upper())

        except (ValueError, AttributeError):

            return {
                "allowed": False,
                "requires_approval": False,
                "status": "BLOCKED",
                "risk_level": str(risk_level),
                "reason": "Invalid risk level."
            }

        # -----------------------------------
        # 2. Critical actions
        # -----------------------------------

        if risk in self.blocked_risk_levels:

            return {
                "allowed": False,
                "requires_approval": True,
                "status": "BLOCKED",
                "risk_level": risk.value,
                "reason": (
                    "Critical-risk actions are blocked "
                    "by the security policy."
                )
            }

        # -----------------------------------
        # 3. Approval-required actions
        # -----------------------------------

        if self.approval_required[risk]:

            return {
                "allowed": False,
                "requires_approval": True,
                "status": "APPROVAL_REQUIRED",
                "risk_level": risk.value,
                "reason": (
                    "Administrator approval is required "
                    "before this action can execute."
                )
            }

        # -----------------------------------
        # 4. Automatically allowed actions
        # -----------------------------------

        return {
            "allowed": True,
            "requires_approval": False,
            "status": "ALLOWED",
            "risk_level": risk.value,
            "reason": "Action is permitted by the security policy."
        }

