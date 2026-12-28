from app.agents.agent import JarvisAgent
from app.execution.executor import ToolExecutor
from app.security.permissions import PermissionEngine
from app.security.audit import AuditLogger
from app.security.approval import ApprovalManager
from app.tools.registry import ToolRegistry
from app.tools.basic import get_current_time


class JarvisCore:

    def __init__(self):

        # -------------------------------
        # Tool Registry
        # -------------------------------

        self.registry = ToolRegistry()

        self.registry.register(
            name="get_current_time",
            description="Returns the current local time.",
            function=get_current_time,
            risk_level="LOW",
            requires_approval=False
        )

        # -------------------------------
        # Security
        # -------------------------------

        self.security = PermissionEngine()

        # -------------------------------
        # Audit Logging
        # -------------------------------

        self.audit = AuditLogger()

        # -------------------------------
        # Human Approval
        # -------------------------------

        self.approval = ApprovalManager()

        # -------------------------------
        # Executor
        # -------------------------------

        self.executor = ToolExecutor(
            registry=self.registry,
            security=self.security,
            audit=self.audit,
            approval=self.approval
        )

        # -------------------------------
        # Agent
        # -------------------------------

        self.agent = JarvisAgent(
            registry=self.registry,
            executor=self.executor
        )

    def process(
       self,
       user_message: str,
       requester_id: str
):
     return self.agent.process(
        user_message,
        requester_id
    )