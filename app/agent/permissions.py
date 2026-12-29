from uuid import uuid4
from datetime import datetime


class PermissionManager:

    def __init__(self):
        self.pending_actions = {}

    def request_permission(self, action: str, arguments: dict):
        permission_id = str(uuid4())

        self.pending_actions[permission_id] = {
            "action": action,
            "arguments": arguments,
            "created_at": datetime.now().isoformat(),
            "status": "pending",
        }

        return {
            "permission_id": permission_id,
            "status": "confirmation_required",
            "action": action,
            "arguments": arguments,
            "message": "Daichi membutuhkan persetujuan sebelum menjalankan tindakan ini.",
        }

    def approve(self, permission_id: str):
        request = self.pending_actions.get(permission_id)

        if not request or request["status"] != "pending":
            return False

        request["status"] = "approved"
        return True

    def reject(self, permission_id: str):
        request = self.pending_actions.get(permission_id)

        if not request or request["status"] != "pending":
            return False

        request["status"] = "rejected"
        return True

    def get_request(self, permission_id: str):
        return self.pending_actions.get(permission_id)
