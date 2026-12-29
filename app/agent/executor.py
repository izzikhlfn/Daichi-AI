from app.agent.controller import AgentController
from app.agent.permissions import PermissionManager


class ActionExecutor:

    def __init__(self):
        self.controller = AgentController()
        self.permissions = PermissionManager()

    def request_action(self, action: str, arguments: dict | None = None):
        arguments = arguments or {}

        if action not in self.controller.available_actions:
            return {
                "success": False,
                "message": "Tindakan tidak tersedia."
            }

        return self.permissions.request_permission(action, arguments)

    def execute_approved(self, permission_id: str):
        request = self.permissions.get_request(permission_id)

        if not request or request["status"] != "approved":
            return {
                "success": False,
                "message": "Tindakan belum mendapat persetujuan."
            }

        action = request["action"]

        if action not in self.controller.available_actions:
            return {
                "success": False,
                "message": "Tindakan tidak diizinkan."
            }

        function = self.controller.available_actions[action]

        try:
            result = function(**request["arguments"])

            request["status"] = "executed"

            return {
                "success": True,
                "result": result
            }

        except Exception as error:
            request["status"] = "failed"

            return {
                "success": False,
                "message": str(error)
            }
