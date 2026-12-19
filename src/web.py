from __future__ import annotations

import csv
import io
import math
from datetime import date
from typing import Any

from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import FileResponse, JSONResponse, Response, StreamingResponse
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

from src.analytics import build_recommendations, compute_dreams_summary, compute_month_analytics
from src.auth import AuthError, resolve_request_user
from src.categories import ALL_CATEGORIES, CATEGORY_MAP
from src.config import STATIC_DIR, load_settings
from src.db import (
    DEMO_USER_ID,
    add_dream_contribution,
    add_transactions,
    create_dream,
    delete_dream,
    delete_transaction,
    ensure_user,
    get_available_months,
    get_merchant_rules,
    init_db,
    list_transactions,
    mark_onboarding_skipped,
    save_onboarding_profile,
    seed_demo_data,
    update_dream,
    update_transaction,
    upsert_budget_settings,
)
from src.parser_local import parse_text_local


def _add_months_iso(months: int) -> str:
    today = date.today()
    m = today.month - 1 + max(1, int(months))
    y = today.year + m // 12
    m = m % 12 + 1
    return date(y, m, 1).isoformat()


def _parse_float(value: Any, default: float = 0.0) -> float:
    if value is None or value == "":
        return default
    if isinstance(value, (int, float)):
        return float(value)
    cleaned = str(value).replace(" ", "").replace("\u00a0", "").replace(",", ".")
    return float(cleaned)


def _build_state_payload(tg_id: int, month_key: str | None = None) -> dict[str, Any]:
    mk = month_key or date.today().strftime("%Y-%m")
    user = ensure_user(tg_id)
    analytics = compute_month_analytics(tg_id, mk)
    advice = build_recommendations(analytics)
    transactions = list_transactions(tg_id, month_key=analytics["month"], limit=250)
    rules = get_merchant_rules(tg_id)
    return {
        "user": user,
        "onboarding_required": (not bool(user["onboarding_done"])) and (tg_id != DEMO_USER_ID),
        "month": analytics["month"],
        "available_months": get_available_months(tg_id),
        "analytics": analytics,
        "advice": advice,
        "dreams": analytics["dreams"],
        "transactions": transactions,
        "rules_count": len(rules),
    }


def _auth_or_401(request: Request):
    try:
        return resolve_request_user(request), None
    except AuthError as e:
        return None, JSONResponse({"ok": False, "error": str(e)}, status_code=401)


async def index_page(request: Request) -> Response:
    return FileResponse(
        STATIC_DIR / "index.html",
        headers={"Cache-Control": "no-cache, must-revalidate"},
    )


async def favicon(request: Request) -> Response:
    return Response(status_code=204)


async def api_health(request: Request) -> JSONResponse:
    settings = load_settings()
    return JSONResponse({"ok": True, "bot_configured": settings.bot_configured})


async def api_bootstrap(request: Request) -> JSONResponse:
    auth, err = _auth_or_401(request)
    if err:
        return err
    tg_id, is_demo, _ = auth
    settings = load_settings()
    month_key = request.query_params.get("month") or date.today().strftime("%Y-%m")
    state = _build_state_payload(tg_id, month_key)
    return JSONResponse(
        {
            "ok": True,
            "is_demo": is_demo,
            "bot_configured": settings.bot_configured,
            "categories": ALL_CATEGORIES,
            **state,
        }
    )


async def api_onboarding(request: Request) -> JSONResponse:
    auth, err = _auth_or_401(request)
    if err:
        return err
    tg_id, _, user = auth
    try:
        body = await request.json()
    except Exception:
        return JSONResponse({"ok": False, "error": "Некорректный JSON."}, status_code=400)

    month_key = body.get("month") or date.today().strftime("%Y-%m")
    if body.get("skip"):
        mark_onboarding_skipped(tg_id)
        return JSONResponse({"ok": True, **_build_state_payload(tg_id, month_key)})

    try:
        monthly_income = max(0.0, _parse_float(body.get("monthly_income")))
        housing_cost = max(0.0, _parse_float(body.get("housing_cost")))
        credits_cost = max(0.0, _parse_float(body.get("credits_cost")))
        other_fixed_cost = max(0.0, _parse_float(body.get("other_fixed_cost")))
    except (TypeError, ValueError):
        return JSONResponse({"ok": False, "error": "Проверьте числовые поля анкеты."}, status_code=400)

    currency = body.get("currency") or user["currency"]
    dream_monthly = 0.0
    dream_data = body.get("dream")
    if isinstance(dream_data, dict):
        d_title = str(dream_data.get("title") or "").strip()
        try:
            d_target = _parse_float(dream_data.get("target_amount"))
            d_saved = max(0.0, _parse_float(dream_data.get("saved_amount")))
        except (TypeError, ValueError):
            return JSONResponse({"ok": False, "error": "Некорректная сумма мечты."}, status_code=400)
        if d_title and d_target > 0:
            deadline = str(dream_data.get("deadline") or "").strip()[:10]
            if not deadline:
                deadline = _add_months_iso(int(dream_data.get("months") or 6))
            try:
                dl_date = date.fromisoformat(deadline)
                today = date.today()
                months_left = max(1, (dl_date.year - today.year) * 12 + (dl_date.month - today.month) + (1 if dl_date.day > today.day else 0))
                rem = max(0.0, d_target - d_saved)
                dream_monthly = float(math.ceil(rem / months_left)) if rem > 0 else 0.0
                create_dream(tg_id, d_title, d_target, deadline, saved_amount=d_saved)
            except ValueError as e:
                return JSONResponse({"ok": False, "error": str(e)}, status_code=400)

    fixed_total = housing_cost + credits_cost + other_fixed_cost
    budget_raw = body.get("monthly_budget")
    if budget_raw is not None and budget_raw != "":
        try:
            monthly_budget = max(0.0, _parse_float(budget_raw))
        except (TypeError, ValueError):
            return JSONResponse({"ok": False, "error": "Некорректный бюджет."}, status_code=400)
    elif monthly_income > 0:
        monthly_budget = max(0.0, round(monthly_income - fixed_total - dream_monthly, 0))
    else:
        monthly_budget = user["monthly_budget"]

    save_onboarding_profile(
        tg_id,
        monthly_income=monthly_income,
        housing_cost=housing_cost,
        credits_cost=credits_cost,
        other_fixed_cost=other_fixed_cost,
        currency=currency,
        monthly_budget=monthly_budget,
        onboarding_done=True,
    )

    if body.get("add_fixed_transactions"):
        today_iso = date.today().isoformat()
        fixed_items = []
        if housing_cost > 0:
            fixed_items.append({
                "type": "expense", "amount": housing_cost, "currency": currency,
                "category": "housing", "merchant": "Квартира и ЖКХ", "note": "Из анкеты",
                "occurred_at": today_iso, "is_recurring": True, "source": "onboarding",
            })
        if credits_cost > 0:
            fixed_items.append({
                "type": "expense", "amount": credits_cost, "currency": currency,
                "category": "other", "merchant": "Кредиты и рассрочки", "note": "Из анкеты",
                "occurred_at": today_iso, "is_recurring": True, "source": "onboarding",
            })
        if other_fixed_cost > 0:
            fixed_items.append({
                "type": "expense", "amount": other_fixed_cost, "currency": currency,
                "category": "subscriptions", "merchant": "Обязательные платежи", "note": "Из анкеты",
                "occurred_at": today_iso, "is_recurring": True, "source": "onboarding",
            })
        if fixed_items:
            add_transactions(tg_id, fixed_items, source="onboarding")

    return JSONResponse({"ok": True, **_build_state_payload(tg_id, month_key)})


async def api_list_dreams(request: Request) -> JSONResponse:
    auth, err = _auth_or_401(request)
    if err:
        return err
    tg_id, _, _ = auth
    month_key = request.query_params.get("month") or date.today().strftime("%Y-%m")
    return JSONResponse({"ok": True, "dreams": compute_dreams_summary(tg_id, month_key)})


async def api_create_dream(request: Request) -> JSONResponse:
    auth, err = _auth_or_401(request)
    if err:
        return err
    tg_id, _, _ = auth
    try:
        body = await request.json()
    except Exception:
        return JSONResponse({"ok": False, "error": "Некорректный JSON."}, status_code=400)
    try:
        title = str(body.get("title") or "").strip()
        target = _parse_float(body.get("target_amount"))
        saved = max(0.0, _parse_float(body.get("saved_amount")))
        deadline = str(body.get("deadline") or "").strip()[:10]
        if not deadline:
            deadline = _add_months_iso(int(body.get("months") or 6))
        dream = create_dream(tg_id, title, target, deadline, saved_amount=saved)
    except (TypeError, ValueError) as e:
        return JSONResponse({"ok": False, "error": str(e)}, status_code=400)
    month_key = body.get("month") or date.today().strftime("%Y-%m")
    return JSONResponse({"ok": True, "dream": dream, **_build_state_payload(tg_id, month_key)}, status_code=201)


async def api_update_dream(request: Request) -> JSONResponse:
    auth, err = _auth_or_401(request)
    if err:
        return err
    tg_id, _, _ = auth
    dream_id = int(request.path_params["dream_id"])
    try:
        body = await request.json()
    except Exception:
        return JSONResponse({"ok": False, "error": "Некорректный JSON."}, status_code=400)
    patch: dict[str, Any] = {}
    if "title" in body:
        patch["title"] = str(body["title"]).strip()
    if "target_amount" in body:
        patch["target_amount"] = _parse_float(body["target_amount"])
    if "saved_amount" in body:
        patch["saved_amount"] = max(0.0, _parse_float(body["saved_amount"]))
    if "deadline" in body:
        patch["deadline"] = str(body["deadline"]).strip()[:10]
    if "status" in body:
        patch["status"] = body["status"]
    updated = update_dream(tg_id, dream_id, patch)
    if not updated:
        return JSONResponse({"ok": False, "error": "Мечта не найдена."}, status_code=404)
    month_key = body.get("month") or date.today().strftime("%Y-%m")
    return JSONResponse({"ok": True, "dream": updated, **_build_state_payload(tg_id, month_key)})


async def api_delete_dream(request: Request) -> JSONResponse:
    auth, err = _auth_or_401(request)
    if err:
        return err
    tg_id, _, _ = auth
    dream_id = int(request.path_params["dream_id"])
    month_key = request.query_params.get("month") or date.today().strftime("%Y-%m")
    ok = delete_dream(tg_id, dream_id)
    if not ok:
        return JSONResponse({"ok": False, "error": "Мечта не найдена."}, status_code=404)
    return JSONResponse({"ok": True, **_build_state_payload(tg_id, month_key)})


async def api_contribute_dream(request: Request) -> JSONResponse:
    auth, err = _auth_or_401(request)
    if err:
        return err
    tg_id, _, _ = auth
    dream_id = int(request.path_params["dream_id"])
    try:
        body = await request.json()
        amount = _parse_float(body.get("amount"))
    except Exception:
        return JSONResponse({"ok": False, "error": "Некорректная сумма."}, status_code=400)
    note = str(body.get("note") or "").strip()
    try:
        dream = add_dream_contribution(tg_id, dream_id, amount, note=note)
    except ValueError as e:
        return JSONResponse({"ok": False, "error": str(e)}, status_code=400)
    if not dream:
        return JSONResponse({"ok": False, "error": "Мечта не найдена."}, status_code=404)
    month_key = body.get("month") or date.today().strftime("%Y-%m")
    return JSONResponse({"ok": True, "dream": dream, **_build_state_payload(tg_id, month_key)}, status_code=201)


async def api_list_transactions(request: Request) -> JSONResponse:
    auth, err = _auth_or_401(request)
    if err:
        return err
    tg_id, _, _ = auth
    qp = request.query_params
    items = list_transactions(
        tg_id,
        month_key=qp.get("month") or None,
        category=qp.get("category") or None,
        tx_type=qp.get("type") or None,
        query=qp.get("q") or None,
        limit=500,
    )
    return JSONResponse({"ok": True, "transactions": items})


async def api_create_transaction(request: Request) -> JSONResponse:
    auth, err = _auth_or_401(request)
    if err:
        return err
    tg_id, _, user = auth
    try:
        body = await request.json()
    except Exception:
        return JSONResponse({"ok": False, "error": "Некорректный JSON."}, status_code=400)

    month_key = body.get("month") or date.today().strftime("%Y-%m")
    quick_text = str(body.get("quick_text") or "").strip()

    if quick_text:
        rules = get_merchant_rules(tg_id)
        parsed = parse_text_local(quick_text, user_rules=rules, default_currency=user["currency"])
        if not parsed:
            return JSONResponse(
                {"ok": False, "error": "Не удалось найти сумму. Пример: «кофе 350, такси 680»"},
                status_code=400,
            )
        added = add_transactions(tg_id, parsed, source="miniapp_text")
        target_month = added[0]["occurred_at"][:7] if added else month_key
    else:
        try:
            amount = _parse_float(body.get("amount"))
        except (TypeError, ValueError):
            amount = 0
        if amount <= 0:
            return JSONResponse({"ok": False, "error": "Сумма должна быть больше нуля."}, status_code=400)
        occurred_at = str(body.get("occurred_at") or date.today().isoformat())[:10]
        added = add_transactions(
            tg_id,
            [
                {
                    "type": "income" if body.get("type") == "income" else "expense",
                    "amount": amount,
                    "currency": body.get("currency") or user["currency"],
                    "category": body.get("category") or "other",
                    "merchant": body.get("merchant") or "",
                    "note": body.get("note") or "",
                    "occurred_at": occurred_at,
                    "is_recurring": bool(body.get("is_recurring")),
                    "source": "miniapp_manual",
                }
            ],
            source="miniapp_manual",
        )
        target_month = body.get("month") or (added[0]["occurred_at"][:7] if added else month_key)

    return JSONResponse(
        {
            "ok": True,
            "added": added,
            **_build_state_payload(tg_id, target_month),
        },
        status_code=201,
    )


async def api_update_transaction(request: Request) -> JSONResponse:
    auth, err = _auth_or_401(request)
    if err:
        return err
    tg_id, _, _ = auth
    try:
        tx_id = int(request.path_params["tx_id"])
    except (KeyError, ValueError):
        return JSONResponse({"ok": False, "error": "Неверный ID операции."}, status_code=400)
    try:
        body = await request.json()
    except Exception:
        return JSONResponse({"ok": False, "error": "Некорректный JSON."}, status_code=400)

    updated = update_transaction(tg_id, tx_id, body, learn_rule=True)
    if not updated:
        return JSONResponse({"ok": False, "error": "Операция не найдена."}, status_code=404)
    month_key = body.get("month") or updated["occurred_at"][:7]
    return JSONResponse(
        {
            "ok": True,
            "transaction": updated,
            **_build_state_payload(tg_id, month_key),
        }
    )


async def api_delete_transaction(request: Request) -> JSONResponse:
    auth, err = _auth_or_401(request)
    if err:
        return err
    tg_id, _, _ = auth
    try:
        tx_id = int(request.path_params["tx_id"])
    except (KeyError, ValueError):
        return JSONResponse({"ok": False, "error": "Неверный ID операции."}, status_code=400)
    month_key = request.query_params.get("month") or date.today().strftime("%Y-%m")
    ok = delete_transaction(tg_id, tx_id)
    if not ok:
        return JSONResponse({"ok": False, "error": "Операция не найдена."}, status_code=404)
    return JSONResponse({"ok": True, **_build_state_payload(tg_id, month_key)})


async def api_update_budget(request: Request) -> JSONResponse:
    auth, err = _auth_or_401(request)
    if err:
        return err
    tg_id, _, _ = auth
    try:
        body = await request.json()
    except Exception:
        return JSONResponse({"ok": False, "error": "Некорректный JSON."}, status_code=400)

    monthly_budget = body.get("monthly_budget")
    currency = body.get("currency")
    category_limits = body.get("category_limits")
    if monthly_budget is not None:
        try:
            monthly_budget = max(0.0, _parse_float(monthly_budget))
        except (TypeError, ValueError):
            return JSONResponse({"ok": False, "error": "Некорректный лимит бюджета."}, status_code=400)

    upsert_budget_settings(
        tg_id,
        monthly_budget=monthly_budget,
        currency=currency,
        category_limits=category_limits if isinstance(category_limits, dict) else None,
    )
    month_key = body.get("month") or date.today().strftime("%Y-%m")
    return JSONResponse({"ok": True, **_build_state_payload(tg_id, month_key)})


async def api_export_csv(request: Request) -> Response:
    auth, err = _auth_or_401(request)
    if err:
        return err
    tg_id, _, _ = auth
    month_key = request.query_params.get("month") or None
    txs = list_transactions(tg_id, month_key=month_key, limit=1000)

    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=";")
    writer.writerow(["Дата", "Тип", "Категория", "Место", "Сумма", "Валюта", "Комментарий", "Регулярная"])
    for t in txs:
        cat_name = CATEGORY_MAP.get(t["category"], {}).get("name", t["category"])
        writer.writerow(
            [
                t["occurred_at"],
                "Доход" if t["type"] == "income" else "Расход",
                cat_name,
                t["merchant"],
                f"{t['amount']:.2f}".replace(".", ","),
                t["currency"],
                t.get("note", ""),
                "Да" if t["is_recurring"] else "Нет",
            ]
        )
    content = ("\ufeff" + buf.getvalue()).encode("utf-8")
    fname = f"traty-{month_key or 'all'}.csv"
    return StreamingResponse(
        io.BytesIO(content),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{fname}"'},
    )


async def api_demo_reset(request: Request) -> JSONResponse:
    auth, err = _auth_or_401(request)
    if err:
        return err
    tg_id, is_demo, _ = auth
    if not is_demo and tg_id != DEMO_USER_ID:
        return JSONResponse({"ok": False, "error": "Сброс демо доступен только в демо-режиме."}, status_code=403)
    seed_demo_data(DEMO_USER_ID, reset=True)
    month_key = date.today().strftime("%Y-%m")
    return JSONResponse({"ok": True, **_build_state_payload(DEMO_USER_ID, month_key)})


def create_app() -> Starlette:
    init_db()
    seed_demo_data(DEMO_USER_ID, reset=False)
    routes = [
        Route("/", index_page, methods=["GET"]),
        Route("/favicon.ico", favicon, methods=["GET"]),
        Route("/api/health", api_health, methods=["GET"]),
        Route("/api/bootstrap", api_bootstrap, methods=["GET"]),
        Route("/api/onboarding", api_onboarding, methods=["POST"]),
        Route("/api/dreams", api_list_dreams, methods=["GET"]),
        Route("/api/dreams", api_create_dream, methods=["POST"]),
        Route("/api/dreams/{dream_id:int}", api_update_dream, methods=["PATCH"]),
        Route("/api/dreams/{dream_id:int}", api_delete_dream, methods=["DELETE"]),
        Route("/api/dreams/{dream_id:int}/contribute", api_contribute_dream, methods=["POST"]),
        Route("/api/transactions", api_list_transactions, methods=["GET"]),
        Route("/api/transactions", api_create_transaction, methods=["POST"]),
        Route("/api/transactions/{tx_id:int}", api_update_transaction, methods=["PATCH"]),
        Route("/api/transactions/{tx_id:int}", api_delete_transaction, methods=["DELETE"]),
        Route("/api/budget", api_update_budget, methods=["PUT"]),
        Route("/api/export.csv", api_export_csv, methods=["GET"]),
        Route("/api/demo/reset", api_demo_reset, methods=["POST"]),
        Mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static"),
    ]
    return Starlette(debug=False, routes=routes)


app = create_app()
