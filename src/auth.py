from __future__ import annotations

import hashlib
import hmac
import json
import time
from typing import Any
from urllib.parse import parse_qsl

from starlette.requests import Request

from src.config import load_settings
from src.db import DEMO_USER_ID, ensure_user, seed_demo_data


def verify_telegram_init_data(
    init_data: str,
    bot_token: str,
    max_age_sec: int = 86400,
) -> dict[str, Any] | None:
    """Validate Telegram WebApp initData per official HMAC-SHA256 spec."""
    if not init_data or not bot_token:
        return None
    try:
        pairs = dict(parse_qsl(init_data, keep_blank_values=True))
    except Exception:
        return None
    received_hash = pairs.pop("hash", None)
    if not received_hash:
        return None

    data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(pairs.items()))
    secret_key = hmac.new(b"WebAppData", bot_token.encode("utf-8"), hashlib.sha256).digest()
    expected_hash = hmac.new(secret_key, data_check_string.encode("utf-8"), hashlib.sha256).hexdigest()

    if not hmac.compare_digest(expected_hash, received_hash):
        return None

    auth_date_raw = pairs.get("auth_date")
    if max_age_sec and auth_date_raw:
        try:
            auth_date = int(auth_date_raw)
            if abs(time.time() - auth_date) > max_age_sec:
                return None
        except ValueError:
            return None

    user_raw = pairs.get("user")
    if not user_raw:
        return None
    try:
        user_obj = json.loads(user_raw)
    except Exception:
        return None
    if not isinstance(user_obj, dict) or "id" not in user_obj:
        return None
    return user_obj


class AuthError(Exception):
    """Raised when Telegram initData is supplied but fails verification."""


def resolve_request_user(request: Request) -> tuple[int, bool, dict[str, Any]]:
    """Return (tg_id, is_demo, user_record) for an incoming request."""
    settings = load_settings()
    init_data = request.headers.get("X-Telegram-Init-Data", "").strip()
    if init_data and settings.bot_configured:
        tg_user = verify_telegram_init_data(init_data, settings.bot_token)
        if not tg_user:
            raise AuthError("Неверная подпись Telegram WebApp.")
        tg_id = int(tg_user["id"])
        first_name = str(tg_user.get("first_name") or "Пользователь")
        username = str(tg_user.get("username") or "")
        user = ensure_user(tg_id, first_name=first_name, username=username)
        return tg_id, False, user

    # Browser preview / demo mode
    seed_demo_data(DEMO_USER_ID, reset=False)
    user = ensure_user(DEMO_USER_ID, first_name="Демо")
    return DEMO_USER_ID, True, user
