from app.security.permissions import PermissionEngine
from app.security.audit import AuditLogger
from app.security.approval import ApprovalManager
from app.tools.registry import ToolRegistry


class ToolExecutor:
    def __init__(
        self,
        registry: ToolRegistry,
        security: PermissionEngine,
        audit: AuditLogger,
        approval: ApprovalManager
    ):
        self.registry = registry
        self.security = security
        self.audit = audit
        self.approval = approval

    def execute(
        self,
        tool_name: str,
        requester_id: str | None = None,
        **kwargs
    ):

        # --------------------------------
        # Find tool
        # --------------------------------

        # IMPORTANT:
        # ToolExecutor uses internal registry access because
        # public registry access does not expose executable functions.
        tool = self.registry.get_internal(tool_name)

        if not tool:
            self.audit.log(
                "TOOL_NOT_FOUND",
                {
                    "tool": tool_name,
                    "status": "FAILED"
                }
            )

            return {
                "success": False,
                "status": "TOOL_NOT_FOUND",
                "tool": tool_name,
                "error": f"Tool '{tool_name}' not found."
            }

        # --------------------------------
        # Check permission
        # --------------------------------

        permission = self.security.check_permission(
            tool["risk_level"]
        )

        # --------------------------------
        # Blocked
        # --------------------------------

        if permission["status"] == "BLOCKED":

            self.audit.log(
                "TOOL_BLOCKED",
                {
                    "tool": tool_name,
                    "risk_level": permission["risk_level"],
                    "status": "BLOCKED",
                    "reason": permission["reason"]
                }
            )

            return {
                "success": False,
                "status": "BLOCKED",
                "tool": tool_name,
                "risk_level": permission["risk_level"],
                "reason": permission["reason"]
            }

        # --------------------------------
        # Approval required
        # --------------------------------

        if permission["status"] == "APPROVAL_REQUIRED":

            approval_request = self.approval.create_request(
                tool_name=tool_name,
                risk_level=permission["risk_level"],
                reason=permission["reason"],
                parameters=kwargs,
                requester_id=requester_id
            )

            self.audit.log(
                "TOOL_APPROVAL_REQUIRED",
                {
                    "tool": tool_name,
                    "risk_level": permission["risk_level"],
                    "status": "APPROVAL_REQUIRED",
                    "approval_id": approval_request["approval_id"],
                    "reason": permission["reason"]
                }
            )

            return {
                "success": False,
                "status": "APPROVAL_REQUIRED",
                "tool": tool_name,
                "risk_level": permission["risk_level"],
                "approval_id": approval_request["approval_id"],
                "approval_status": approval_request["status"],
                "reason": permission["reason"]
            }

        # --------------------------------
        # Fail closed
        # --------------------------------

        if permission["status"] != "ALLOWED":

            self.audit.log(
                "SECURITY_DENIED",
                {
                    "tool": tool_name,
                    "risk_level": permission.get("risk_level"),
                    "status": "SECURITY_DENIED",
                    "reason": (
                        "Security engine did not explicitly "
                        "allow execution."
                    )
                }
            )

            return {
                "success": False,
                "status": "SECURITY_DENIED",
                "tool": tool_name,
                "risk_level": permission["risk_level"],
                "reason": (
                    "Security engine did not explicitly "
                    "allow execution."
                )
            }

        # --------------------------------
        # Execute LOW/MEDIUM-risk tool
        #
        # IMPORTANT:
        # ToolRegistry only stores tools.
        # ToolExecutor is responsible for execution.
        # --------------------------------

        try:

            function = tool["function"]

            if not callable(function):
                raise TypeError(
                    f"Tool '{tool_name}' function is not callable."
                )

            result = function(**kwargs)

            self.audit.log(
                "TOOL_EXECUTED",
                {
                    "tool": tool_name,
                    "risk_level": permission["risk_level"],
                    "status": "EXECUTED"
                }
            )

            return {
                "success": True,
                "status": "EXECUTED",
                "tool": tool_name,
                "risk_level": permission["risk_level"],
                "result": result
            }

        except Exception as error:

            self.audit.log(
                "TOOL_EXECUTION_FAILED",
                {
                    "tool": tool_name,
                    "risk_level": permission["risk_level"],
                    "status": "EXECUTION_FAILED",
                    "error": str(error)
                }
            )

            return {
                "success": False,
                "status": "EXECUTION_FAILED",
                "tool": tool_name,
                "risk_level": permission["risk_level"],
                "error": str(error)
            }

    def execute_approved(
        self,
        approval_id: str,
        tool_name: str,
        requester_id: str,
        **kwargs
    ):

        # --------------------------------
        # Find approval request
        # --------------------------------

        request = self.approval.get_request(
            approval_id
        )

        if not request:

            self.audit.log(
                "APPROVAL_NOT_FOUND",
                {
                    "approval_id": approval_id,
                    "status": "FAILED"
                }
            )

            return {
                "success": False,
                "status": "APPROVAL_NOT_FOUND",
                "approval_id": approval_id
            }

        # --------------------------------
        # Block consumed approval
        # --------------------------------

        if request["status"] == "CONSUMED":

            self.audit.log(
                "APPROVAL_ALREADY_CONSUMED",
                {
                    "approval_id": approval_id,
                    "tool": request["tool"],
                    "status": "BLOCKED",
                    "reason": "Approval has already been used."
                }
            )

            return {
                "success": False,
                "status": "APPROVAL_ALREADY_CONSUMED",
                "approval_id": approval_id,
                "tool": request["tool"],
                "reason": "Approval has already been used."
            }

        # --------------------------------
        # Approval must be APPROVED
        # --------------------------------

        if request["status"] != "APPROVED":

            self.audit.log(
                "APPROVAL_NOT_GRANTED",
                {
                    "approval_id": approval_id,
                    "tool": request["tool"],
                    "status": request["status"]
                }
            )

            return {
                "success": False,
                "status": "APPROVAL_NOT_GRANTED",
                "approval_id": approval_id,
                "approval_status": request["status"]
            }

        # --------------------------------
        # Verify exact tool binding
        # --------------------------------

        approved_tool = request["tool"]

        if approved_tool != tool_name:

            self.audit.log(
                "APPROVAL_TOOL_MISMATCH",
                {
                    "approval_id": approval_id,
                    "approved_tool": approved_tool,
                    "requested_tool": tool_name,
                    "status": "BLOCKED"
                }
            )

            return {
                "success": False,
                "status": "APPROVAL_TOOL_MISMATCH",
                "approval_id": approval_id,
                "approved_tool": approved_tool,
                "requested_tool": tool_name
            }

        # --------------------------------
        # Verify exact requester identity
        # --------------------------------

        approved_requester = request.get(
            "requester_id"
        )

        if approved_requester != requester_id:

            self.audit.log(
                "APPROVAL_IDENTITY_MISMATCH",
                {
                    "approval_id": approval_id,
                    "tool": tool_name,
                    "approved_requester": approved_requester,
                    "requested_requester": requester_id,
                    "status": "BLOCKED"
                }
            )

            return {
                "success": False,
                "status": "APPROVAL_IDENTITY_MISMATCH",
                "approval_id": approval_id,
                "tool": tool_name,
                "approved_requester": approved_requester,
                "requested_requester": requester_id
            }

        # --------------------------------
        # Verify exact parameters
        # --------------------------------

        approved_parameters = request.get(
            "parameters",
            {}
        )

        if approved_parameters != kwargs:

            self.audit.log(
                "APPROVAL_PARAMETER_MISMATCH",
                {
                    "approval_id": approval_id,
                    "tool": tool_name,
                    "approved_parameters": approved_parameters,
                    "requested_parameters": kwargs,
                    "status": "BLOCKED"
                }
            )

            return {
                "success": False,
                "status": "APPROVAL_PARAMETER_MISMATCH",
                "approval_id": approval_id,
                "tool": tool_name,
                "approved_parameters": approved_parameters,
                "requested_parameters": kwargs
            }

        # --------------------------------
        # Check approval expiration
        # --------------------------------

        expiration = self.approval.check_expiration(
            approval_id
        )

        if expiration["status"] == "EXPIRED":

            self.audit.log(
                "APPROVAL_EXPIRED",
                {
                    "approval_id": approval_id,
                    "tool": request["tool"],
                    "risk_level": request["risk_level"],
                    "status": "BLOCKED",
                    "reason": expiration.get(
                        "reason",
                        "Approval has expired."
                    )
                }
            )

            return {
                "success": False,
                "status": "APPROVAL_EXPIRED",
                "approval_id": approval_id,
                "tool": request["tool"],
                "risk_level": request["risk_level"],
                "reason": expiration.get(
                    "reason",
                    "Approval has expired."
                )
            }

        if expiration["status"] != "APPROVED":

            self.audit.log(
                "APPROVAL_EXPIRATION_CHECK_FAILED",
                {
                    "approval_id": approval_id,
                    "tool": request["tool"],
                    "risk_level": request["risk_level"],
                    "status": "BLOCKED",
                    "reason": (
                        "Approval expiration could not "
                        "be verified."
                    )
                }
            )

            return {
                "success": False,
                "status": "APPROVAL_EXPIRATION_CHECK_FAILED",
                "approval_id": approval_id,
                "tool": request["tool"],
                "risk_level": request["risk_level"],
                "reason": (
                    "Approval expiration could not "
                    "be verified."
                )
            }

        # --------------------------------
        # Find approved tool
        # --------------------------------

        # IMPORTANT:
        # Public registry access does not expose the function.
        # ToolExecutor uses controlled internal access here.
        tool = self.registry.get_internal(
            tool_name
        )

        if not tool:

            self.audit.log(
                "APPROVED_TOOL_NOT_FOUND",
                {
                    "approval_id": approval_id,
                    "tool": tool_name,
                    "status": "FAILED"
                }
            )

            return {
                "success": False,
                "status": "APPROVED_TOOL_NOT_FOUND",
                "approval_id": approval_id,
                "tool": tool_name
            }

        # --------------------------------
        # Verify risk level has not changed
        # --------------------------------

        if tool["risk_level"] != request["risk_level"]:

            self.audit.log(
                "APPROVAL_RISK_MISMATCH",
                {
                    "approval_id": approval_id,
                    "tool": tool_name,
                    "approved_risk_level": request["risk_level"],
                    "current_risk_level": tool["risk_level"],
                    "status": "BLOCKED"
                }
            )

            return {
                "success": False,
                "status": "APPROVAL_RISK_MISMATCH",
                "approval_id": approval_id,
                "tool": tool_name
            }

        # --------------------------------
        # Verify permission again
        # --------------------------------

        permission = self.security.check_permission(
            tool["risk_level"]
        )

        if permission["status"] != "APPROVAL_REQUIRED":

            self.audit.log(
                "APPROVED_EXECUTION_SECURITY_DENIED",
                {
                    "approval_id": approval_id,
                    "tool": tool_name,
                    "risk_level": tool["risk_level"],
                    "status": "SECURITY_DENIED",
                    "reason": (
                        "Current security policy does not "
                        "require approval for this action."
                    )
                }
            )

            return {
                "success": False,
                "status": "SECURITY_DENIED",
                "approval_id": approval_id,
                "tool": tool_name,
                "reason": (
                    "Current security policy does not allow "
                    "this approved execution path."
                )
            }

        # --------------------------------
        # Execute approved tool
        #
        # IMPORTANT:
        # The function is executed directly by ToolExecutor
        # only after every approval/security check above passes.
        # --------------------------------

        try:

            function = tool["function"]

            if not callable(function):
                raise TypeError(
                    f"Tool '{tool_name}' function is not callable."
                )

            result = function(**kwargs)

            # --------------------------------
            # Consume approval after success
            # --------------------------------

            consumed = self.approval.consume(
                approval_id
            )

            if not consumed["success"]:

                self.audit.log(
                    "APPROVAL_CONSUMPTION_FAILED",
                    {
                        "approval_id": approval_id,
                        "tool": tool_name,
                        "risk_level": tool["risk_level"],
                        "status": "SECURITY_DENIED",
                        "reason": (
                            "Approval could not be marked "
                            "as consumed."
                        )
                    }
                )

                return {
                    "success": False,
                    "status": "APPROVAL_CONSUMPTION_FAILED",
                    "approval_id": approval_id,
                    "tool": tool_name,
                    "risk_level": tool["risk_level"]
                }

            self.audit.log(
                "APPROVED_TOOL_EXECUTED",
                {
                    "approval_id": approval_id,
                    "tool": tool_name,
                    "risk_level": tool["risk_level"],
                    "status": "EXECUTED"
                }
            )

            return {
                "success": True,
                "status": "EXECUTED",
                "approval_id": approval_id,
                "tool": tool_name,
                "risk_level": tool["risk_level"],
                "result": result
            }

        except Exception as error:

            self.audit.log(
                "APPROVED_TOOL_EXECUTION_FAILED",
                {
                    "approval_id": approval_id,
                    "tool": tool_name,
                    "risk_level": tool["risk_level"],
                    "status": "EXECUTION_FAILED",
                    "error": str(error)
                }
            )

            return {
                "success": False,
                "status": "EXECUTION_FAILED",
                "approval_id": approval_id,
                "tool": tool_name,
                "risk_level": tool["risk_level"],
                "error": str(error)
            }
