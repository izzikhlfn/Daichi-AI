
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
import httpx

from app.services.ai import (
    ask_daichi,
    get_openrouter_limits,
    get_free_models,
    get_current_model
)
from app.services.provider_manager import get_active_provider_id

from app.database import (
    create_chat,
    save_message,
    save_usage,
    get_all_chats,
    get_chat_messages,
    get_usage_stats,
    get_setting,
    save_setting,
    delete_chat,
)

router = APIRouter(prefix="/api", tags=["Chat"])


class ChatRequest(BaseModel):
    chat_id: int | None = None
    messages: list[dict] = Field(min_length=1, max_length=20)

class ModelRequest(BaseModel):
    model: str = Field(min_length=1, max_length=200)

@router.get("/chats")
async def list_chats():
    return {
        "success": True,
        "chats": get_all_chats()
    }

@router.delete("/chats/{chat_id}")
async def remove_chat(chat_id: int):
    deleted = delete_chat(chat_id)

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Percakapan tidak ditemukan."
        )

    return {
        "success": True,
        "message": "Percakapan berhasil dihapus."
    }

@router.get("/chats/{chat_id}")
async def read_chat(chat_id: int):
    chat = get_chat_messages(chat_id)

    if chat is None:
        raise HTTPException(
            status_code=404,
            detail="Percakapan tidak ditemukan."
        )

    return {
        "success": True,
        "chat": chat
    }


@router.get("/usage")
async def read_usage():
    return {
        "success": True,
        "usage": get_usage_stats()
    }

@router.get("/limits")
async def read_limits():
    try:
        limits = await get_openrouter_limits()

        return {
            "success": True,
            "limits": limits
        }

    except httpx.HTTPStatusError as error:
        print("OpenRouter limits error:", error.response.text[:1000])
        raise HTTPException(
            status_code=502,
            detail="Gagal mengambil informasi kuota OpenRouter."
        )

    except httpx.RequestError:
        raise HTTPException(
            status_code=503,
            detail="Tidak dapat terhubung ke OpenRouter."
        )

@router.get("/models")
async def list_models():
    provider_id = get_active_provider_id()

    try:
        models = await get_free_models(provider_id)

        try:
            selected_model = get_current_model(provider_id)
        except RuntimeError as error:
            if provider_id != "groq":
                raise

            selected_model = ""

        if provider_id == "groq":
            allowed_models = {model["id"] for model in models}

            if selected_model not in allowed_models:
                if not models:
                    raise RuntimeError("Tidak ada model chat Groq yang tersedia.")

                selected_model = models[0]["id"]
                save_setting("model:groq", selected_model)

        return {
            "success": True,
            "provider": provider_id,
            "models": models,
            "selected_model": selected_model
        }

    except httpx.HTTPStatusError:
        raise HTTPException(
            status_code=502,
            detail="Gagal mengambil daftar model provider."
        )

    except httpx.RequestError:
        raise HTTPException(
            status_code=503,
            detail="Tidak dapat terhubung ke provider AI."
        )


@router.post("/models")
async def select_model(request: ModelRequest):
    provider_id = get_active_provider_id()

    try:
        models = await get_free_models(provider_id)

        allowed_models = [
            model["id"] for model in models
        ]

        if request.model not in allowed_models:
            raise HTTPException(
                status_code=400,
                detail="Model tidak tersedia atau tidak diizinkan."
            )

        setting_key = {
            "gemini": "model:gemini",
            "groq": "model:groq",
            "openrouter": "model",
        }.get(provider_id)

        if not setting_key:
            raise HTTPException(
                status_code=400,
                detail="Provider tidak didukung."
            )

        save_setting(setting_key, request.model)

        return {
            "success": True,
            "message": "Model berhasil diperbarui.",
            "provider": provider_id,
            "selected_model": request.model
        }

    except httpx.HTTPStatusError:
        raise HTTPException(
            status_code=502,
            detail="Gagal memverifikasi model provider."
        )

    except httpx.RequestError:
        raise HTTPException(
            status_code=503,
            detail="Tidak dapat terhubung ke provider AI."
        )

@router.post("/chat")
async def chat(request: ChatRequest):
    try:
        user_messages = [
            message for message in request.messages
            if message.get("role") == "user"
            and isinstance(message.get("content"), str)
            and message.get("content").strip()
        ]

        if not user_messages:
            raise HTTPException(
                status_code=400,
                detail="Pesan pengguna tidak ditemukan."
            )

        last_user_message = user_messages[-1]["content"].strip()

        if request.chat_id is None:
            chat_id = create_chat(last_user_message[:60])
        else:
            chat_id = request.chat_id

            if get_chat_messages(chat_id) is None:
                raise HTTPException(
                    status_code=404,
                    detail="Percakapan tidak ditemukan."
                )

        save_message(
            chat_id,
            "user",
            last_user_message
        )

        answer, usage = await ask_daichi(request.messages)

        if not isinstance(answer, str) or not answer.strip():
            raise HTTPException(
                status_code=502,
                detail="Model OpenRouter mengembalikan jawaban kosong. Coba pilih model gratis lainnya."
            )

        save_message(
            chat_id,
            "assistant",
            answer
        )

        save_usage(chat_id, usage)

        return {
            "success": True,
            "chat_id": chat_id,
            "reply": answer,
            "usage": usage
        }

    except httpx.HTTPStatusError as error:
        error_message = error.response.text[:1000]

        print("OpenRouter error:", error_message)

        raise HTTPException(
            status_code=502,
            detail=f"OpenRouter error: {error_message}"
        )

    except httpx.RequestError:
        raise HTTPException(
            status_code=503,
            detail="Tidak dapat terhubung ke OpenRouter."
        )

    except RuntimeError as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )

    except (KeyError, IndexError, TypeError):
        raise HTTPException(
            status_code=502,
            detail="Format jawaban AI tidak valid."
        )

    except httpx.RequestError:
        raise HTTPException(
            status_code=503,
            detail="Tidak dapat terhubung ke OpenRouter."
        )

    except RuntimeError as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )

    except (KeyError, IndexError, TypeError):
        raise HTTPException(
            status_code=502,
            detail="Format jawaban AI tidak valid."
        )
