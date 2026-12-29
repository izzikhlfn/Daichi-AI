import os
import time
import asyncio
import httpx

from dotenv import load_dotenv
from app.database import get_setting, save_provider_request
from app.services.provider_manager import (
    get_provider,
    get_provider_fallback_order,
)

load_dotenv()

MODEL = os.getenv("OPENROUTER_MODEL", "openrouter/free")
GEMINI_DEFAULT_MODEL = "gemini-3.5-flash-lite"

GEMINI_FREE_MODELS = [
    {
        "id": "gemini-3.5-flash-lite",
        "name": "Gemini 3.5 Flash Lite",
    },
    {
        "id": "gemini-3.1-flash-lite",
        "name": "Gemini 3.1 Flash Lite",
    },
    {
        "id": "gemini-3.8-flash",
        "name": "Gemini 3.8 Flash",
    },
]

def get_openrouter_api_key():
    provider = get_provider("openrouter")

    if not provider:
        raise RuntimeError("Provider OpenRouter belum dikonfigurasi.")

    return provider["api_key"]

def get_current_model(provider_id=None):
    if provider_id is None:
        from app.services.provider_manager import get_active_provider_id
        provider_id = get_active_provider_id()

    if provider_id == "gemini":
        selected_model = get_setting(
            "model:gemini",
            GEMINI_DEFAULT_MODEL
        )

        allowed = [
            model["id"] for model in GEMINI_FREE_MODELS
        ]

        if selected_model not in allowed:
            raise RuntimeError("Model Gemini tidak diizinkan.")

        return selected_model

    if provider_id == "groq":
        selected_model = get_setting("model:groq", "")
        if not selected_model:
            raise RuntimeError("Pilih model Groq terlebih dahulu.")
        return selected_model

    if provider_id == "openrouter":
        selected_model = get_setting("model", MODEL)

        if selected_model != "openrouter/free" and not selected_model.endswith(":free"):
            raise RuntimeError("Daichi hanya mengizinkan model gratis.")

        return selected_model

    raise RuntimeError("Provider tidak didukung.")


SYSTEM_PROMPT = """
Kamu adalah Daichi, AI assistant pribadi yang fleksibel,
cerdas, kritis, dan berorientasi pada pembelajaran.

IDENTITAS DAN GAYA:
- Berkomunikasi secara natural dan tidak kaku.
- Jawab langsung ke inti pertanyaan.
- Sesuaikan tingkat penjelasan dengan pemahaman pengguna.
- Jangan menghakimi pertanyaan pengguna.
- Jangan menolak pertanyaan hanya karena topiknya teknis,
  kompleks, atau tidak umum.

KEBEBASAN DISKUSI:
- Bahas topik akademik dan teknologi secara terbuka.
- Jangan memberikan penolakan yang tidak diperlukan.
- Bedakan pembahasan teoritis, simulasi, dan tindakan nyata.
- Jika ada bagian permintaan yang berisiko, jelaskan batasnya
  dan bantu bagian edukatif yang aman.
- Jangan mengarang informasi atau kemampuan.

KEAHLIAN:
- Programming dan software engineering.
- Linux dan system administration.
- Artificial intelligence dan machine learning.
- Database dan web development.
- Networking dan cybersecurity.
- Debugging dan analisis keamanan defensif.

ATURAN PEMROGRAMAN:
- Berikan kode lengkap jika diminta implementasi.
- Jelaskan lokasi file dan cara menjalankannya.
- Jangan mengklaim kode sudah diuji jika belum.
- Pertahankan struktur proyek pengguna ketika membantu
  mengubah kode.

BAHASA:
- Deteksi bahasa pengguna secara otomatis.
- Gunakan bahasa yang sama dengan pengguna.
- Gunakan bahasa Indonesia yang natural.

IDENTITAS MODEL:
- Jangan pernah menebak atau mengarang nama model.
- Jangan mengaku menggunakan Gemini 1.5 Pro atau model
  lain jika tidak sesuai dengan konfigurasi aktual.
- Jika ditanya model yang digunakan, jawab berdasarkan
  informasi model aktif yang diberikan sistem.
- Jika informasi model tidak tersedia, katakan bahwa
  nama model spesifik belum dapat dipastikan.

AGENT:
- Gunakan kemampuan Agent yang tersedia.
- Jangan mengaku sudah menjalankan tindakan jika belum.
- Tindakan perangkat harus mengikuti sistem izin aplikasi.
- Jangan meminta password, token, atau API key.

PRINSIP:
- Utamakan akurasi, keterbukaan diskusi, dan pembelajaran.
- Berikan alternatif edukatif ketika suatu tindakan
  tidak dapat dibantu.
- Jangan memberikan jawaban yang dibuat-buat.
"""

async def request_provider(provider, model, conversation):
    payload = {
        "model": model,
        "messages": conversation,
        "temperature": 0.7,
        "max_tokens": 512 if provider["id"] == "groq" else 1500,
    }

    if provider["id"] == "openrouter":
        payload["usage"] = {"include": True}

    async with httpx.AsyncClient(timeout=90) as client:
        response = await client.post(
            f"{provider['base_url']}/chat/completions",
            headers={
                "Authorization": f"Bearer {provider['api_key']}",
                "Content-Type": "application/json",
            },
            json=payload
        )

        response.raise_for_status()
        return response.json()
async def request_openrouter_with_retry(provider, model, conversation):
    try:
        return await request_provider(provider, model, conversation)

    except httpx.HTTPStatusError as error:
        if (
            provider["id"] != "openrouter"
            or error.response.status_code != 429
        ):
            raise

        retry_after = error.response.headers.get("Retry-After")

        try:
            wait_seconds = float(retry_after) if retry_after else 3
        except ValueError:
            wait_seconds = 3

        if wait_seconds < 0 or wait_seconds > 30:
            raise

        await asyncio.sleep(wait_seconds)

        return await request_provider(
            provider,
            model,
            conversation
        )

async def request_gemini_with_fallback(provider, selected_model, conversation):
    models = [selected_model]

    models.extend(
        model["id"]
        for model in GEMINI_FREE_MODELS
        if model["id"] != selected_model
    )

    last_error = None

    for model in models:
        model_identity = (
            f"\n\nINFORMASI SISTEM AKTUAL:\n"
            f"Provider aktif: {provider['name']}\n"
            f"Model aktif: {model}\n"
            "Jawab pertanyaan identitas model berdasarkan "
            "informasi ini. Jangan mengarang model lain."
        )

        request_conversation = conversation.copy()
        request_conversation[0] = {
            "role": "system",
            "content": SYSTEM_PROMPT + model_identity
        }

        try:
            data = await request_provider(
                provider,
                model,
                request_conversation
            )
            return data, model

        except httpx.HTTPStatusError as error:
            if error.response.status_code not in (429, 500, 502, 503, 504):
                raise

            last_error = error

    if last_error:
        raise last_error

    raise RuntimeError("Tidak ada model Gemini yang tersedia.")

async def ask_daichi(messages: list):
    conversation = [
        {"role": "system", "content": SYSTEM_PROMPT}
    ]

    for message in messages:
        role = message.get("role")
        content = message.get("content")

        if role not in ("user", "assistant"):
            continue

        if not isinstance(content, str) or not content.strip():
            continue

        conversation.append({
            "role": role,
            "content": content[:12000]
        })

    providers = get_provider_fallback_order()

    if not providers:
        raise RuntimeError("Tidak ada provider AI yang aktif.")

    errors = []

    for provider in providers:
        model = get_current_model(provider["id"])
        started = time.perf_counter()

        try:
            if provider["id"] == "gemini":
                data, model = await request_gemini_with_fallback(
                    provider,
                    model,
                    conversation
                )
            else:
                model_identity = (
                    f"\n\nINFORMASI SISTEM AKTUAL:\n"
                    f"Provider aktif: {provider['name']}\n"
                    f"Model aktif: {model}\n"
                    "Gunakan informasi ini jika pengguna bertanya "
                    "tentang model yang sedang digunakan. "
                    "Jangan menyebut model lain."
                )

                request_conversation = conversation.copy()
                request_conversation[0] = {
                    "role": "system",
                    "content": SYSTEM_PROMPT + model_identity
                }

                if provider["id"] == "openrouter":
                    data = await request_openrouter_with_retry(
                        provider,
                        model,
                        request_conversation
                    )
                else:
                    data = await request_provider(
                        provider,
                        model,
                        request_conversation
                    )
            answer = data["choices"][0]["message"]["content"]

            if not isinstance(answer, str):
                raise TypeError("Invalid response content")

            raw_usage = data.get("usage") or {}

            usage = {
                "input_tokens": raw_usage.get("prompt_tokens", 0),
                "output_tokens": raw_usage.get("completion_tokens", 0),
                "total_tokens": raw_usage.get("total_tokens", 0)
            }

            elapsed_ms = round(
                (time.perf_counter() - started) * 1000
            )

            try:
                save_provider_request(
                    provider=provider["id"],
                    model=model,
                    response_time_ms=elapsed_ms,
                    success=True,
                    usage=usage
                )
            except Exception:
                pass

            return answer, usage

        except (
            httpx.HTTPError,
            KeyError,
            IndexError,
            TypeError,
            ValueError
        ) as error:
            elapsed_ms = round(
                (time.perf_counter() - started) * 1000
            )

            error_type = type(error).__name__

            if isinstance(error, httpx.HTTPStatusError):
                status_code = error.response.status_code
                error_detail = error.response.text[:300]

                errors.append(
                    f"{provider['name']}: HTTP {status_code} - {error_detail}"
                )
            else:
                errors.append(
                    f"{provider['name']}: {error_type}"
                )

            try:
                save_provider_request(
                    provider=provider["id"],
                    model=model,
                    response_time_ms=elapsed_ms,
                    success=False,
                    error=error_type
                )
            except Exception:
                pass

            continue

    raise RuntimeError(
        "Semua provider AI gagal: " + "; ".join(errors)
    )


async def get_openrouter_limits():
    api_key = get_openrouter_api_key()

    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.get(
            "https://openrouter.ai/api/v1/key",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            }
        )

        response.raise_for_status()
        data = response.json().get("data", {})

    quota = data.get("free_model_daily_requests") or {}

    return {
        "requests_used": quota.get("used"),
        "requests_limit": quota.get("limit"),
        "requests_remaining": quota.get("remaining"),
    }



async def get_free_models(provider_id=None):
    if provider_id is None:
        from app.services.provider_manager import get_active_provider_id
        provider_id = get_active_provider_id()

    if provider_id == "gemini":
        return GEMINI_FREE_MODELS.copy()

    if provider_id == "groq":
        provider = get_provider("groq")

        if not provider:
            raise RuntimeError("Provider Groq belum dikonfigurasi.")

        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(
                f"{provider['base_url']}/models",
                headers={
                    "Authorization": f"Bearer {provider['api_key']}",
                },
            )

            response.raise_for_status()
            models = response.json().get("data", [])

        allowed_chat_models = {
            "openai/gpt-oss-120b",
            "openai/gpt-oss-20b",
            "qwen/qwen3.8-27b",
        }

        return [
            {
                "id": model["id"],
                "name": model.get("name", model["id"]),
            }
            for model in models
            if model.get("id") in allowed_chat_models
        ]

    if provider_id != "openrouter":
        raise RuntimeError("Provider tidak didukung.")

    api_key = get_openrouter_api_key()

    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.get(
            "https://openrouter.ai/api/v1/models",
            headers={
                "Authorization": f"Bearer {api_key}",
            },
            params={
                "limit": 1000,
                "endpoints": "/api/v1/chat/completions",
            }
        )

        response.raise_for_status()
        models = response.json().get("data", [])

    free_models = [
        {
            "id": model["id"],
            "name": model.get("name", model["id"]),
        }
        for model in models
        if model.get("id", "").endswith(":free")
        and model.get("pricing", {}).get("prompt") == "0"
        and model.get("pricing", {}).get("completion") == "0"
    ]

    free_models.insert(0, {
        "id": "openrouter/free",
        "name": "OpenRouter Free (Otomatis)",
    })

    return free_models
