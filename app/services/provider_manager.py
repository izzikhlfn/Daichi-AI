import os
from dotenv import load_dotenv
from app.database import get_setting, save_setting

load_dotenv()


PROVIDERS = {
    "openrouter": {
        "name": "OpenRouter",
        "base_url": "https://openrouter.ai/api/v1",
        "api_key_env": "OPENROUTER_API_KEY",
        "enabled": True,
    },
    "groq": {
        "name": "Groq",
        "base_url": "https://api.groq.com/openai/v1",
        "api_key_env": "GROQ_API_KEY",
        "enabled": True,
    },
    "gemini": {
        "name": "Google Gemini",
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
        "api_key_env": "GEMINI_API_KEY",
        "enabled": True,
    },
}


def get_provider_status():
    results = []

    for provider_id, provider in PROVIDERS.items():
        api_key = os.getenv(provider["api_key_env"])

        results.append({
            "id": provider_id,
            "name": provider["name"],
            "configured": bool(api_key),
            "enabled": provider["enabled"] and bool(api_key),
        })

    return results


def get_configured_providers():
    return [
        provider
        for provider in get_provider_status()
        if provider["enabled"]
    ]
def get_provider(provider_id):
    provider = PROVIDERS.get(provider_id)

    if not provider:
        return None

    api_key = os.getenv(provider["api_key_env"])

    if not provider["enabled"] or not api_key:
        return None

    return {
        "id": provider_id,
        "name": provider["name"],
        "base_url": provider["base_url"],
        "api_key": api_key,
    }
def get_available_provider_ids():
    return [
        provider["id"]
        for provider in get_configured_providers()
    ]


def get_next_provider(excluded=None):
    excluded = set(excluded or [])

    for provider_id in get_available_provider_ids():
        if provider_id not in excluded:
            return get_provider(provider_id)

    return None

def get_provider_fallback_order():
    provider = get_active_provider()

    return [provider] if provider else []



def get_active_provider_id():
    selected = get_setting("active_provider", "openrouter")

    provider = get_provider(selected)

    if provider:
        return selected

    return "openrouter"


def set_active_provider(provider_id):
    provider = get_provider(provider_id)

    if not provider:
        raise ValueError(
            "Provider tidak tersedia atau belum diaktifkan."
        )

    save_setting("active_provider", provider_id)
    return provider_id


def get_active_provider():
    return get_provider(get_active_provider_id())
