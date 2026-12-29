
import re

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.agent.executor import ActionExecutor
from app.database import create_chat, save_message, get_chat_messages

router = APIRouter(prefix="/api/agent", tags=["Agent"])

executor = ActionExecutor()

# Menghubungkan permintaan izin dengan percakapan.
permission_chats = {}


class ActionRequest(BaseModel):
    action: str
    arguments: dict = Field(default_factory=dict)


class PermissionRequest(BaseModel):
    permission_id: str


class CommandRequest(BaseModel):
    command: str
    chat_id: int | None = None


APP_ALIASES = {
    "brave": ["brave", "browser", "peramban"],
    "vscode": ["vscode", "vs code", "visual studio code"],
    "files": ["file manager", "nautilus"],
    "terminal": ["terminal", "ghostty"],
    "calculator": ["kalkulator", "calculator"],
}


@router.get("/actions")
async def available_actions():
    return {
        "success": True,
        "actions": executor.controller.get_available_actions()
    }


@router.post("/command")
async def recognize_command(data: CommandRequest):
    command = data.command.strip().lower()

    if not command:
        raise HTTPException(
            status_code=400,
            detail="Perintah tidak boleh kosong."
        )

    match = re.search(
        r"\b(buka|jalankan|open)\b\s+(.+)",
        command
    )

    if not match:
        return {
            "success": True,
            "recognized": False
        }

    target = match.group(2).strip(" .!?")

    app_name = None

    for name, aliases in APP_ALIASES.items():
        if target in aliases:
            app_name = name
            break

    if not app_name:
        return {
            "success": True,
            "recognized": False
        }

    # Gunakan chat lama atau buat percakapan baru.
    if data.chat_id is not None:
        existing_chat = get_chat_messages(data.chat_id)

        if existing_chat is None:
            raise HTTPException(
                status_code=404,
                detail="Percakapan tidak ditemukan."
            )

        chat_id = data.chat_id
    else:
        chat_id = create_chat(command[:40])

    save_message(chat_id, "user", data.command)

    permission = executor.request_action(
        "open_application",
        {"app_name": app_name}
    )

    permission_id = permission["permission_id"]

    permission_chats[permission_id] = chat_id

    assistant_message = (
        f"Daichi meminta izin untuk membuka aplikasi {app_name}."
    )

    save_message(chat_id, "assistant", assistant_message)

    return {
        "success": True,
        "recognized": True,
        "chat_id": chat_id,
        "permission": permission
    }


@router.post("/request")
async def request_action(data: ActionRequest):
    return executor.request_action(
        data.action,
        data.arguments
    )


@router.post("/approve")
async def approve_action(data: PermissionRequest):
    approved = executor.permissions.approve(data.permission_id)

    if not approved:
        raise HTTPException(
            status_code=404,
            detail="Permintaan izin tidak ditemukan atau sudah diproses."
        )

    chat_id = permission_chats.get(data.permission_id)

    if chat_id:
        save_message(chat_id, "assistant", "Izin diberikan.")

    return {
        "success": True,
        "message": "Izin diberikan."
    }


@router.post("/reject")
async def reject_action(data: PermissionRequest):
    rejected = executor.permissions.reject(data.permission_id)

    if not rejected:
        raise HTTPException(
            status_code=404,
            detail="Permintaan izin tidak ditemukan atau sudah diproses."
        )

    chat_id = permission_chats.get(data.permission_id)

    if chat_id:
        save_message(
            chat_id,
            "assistant",
            "Tindakan ditolak. Tidak ada aplikasi yang dibuka."
        )

        permission_chats.pop(data.permission_id, None)

    return {
        "success": True,
        "message": "Tindakan ditolak."
    }


@router.post("/execute")
async def execute_action(data: PermissionRequest):
    result = executor.execute_approved(data.permission_id)

    if not result["success"]:
        raise HTTPException(
            status_code=400,
            detail=result["message"]
        )

    chat_id = permission_chats.pop(data.permission_id, None)

    if chat_id:
        message = result["result"].get(
            "message",
            "Tindakan berhasil dijalankan."
        )

        save_message(chat_id, "assistant", message)

    return result

