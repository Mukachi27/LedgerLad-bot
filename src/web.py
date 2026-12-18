from __future__ import annotations

import csv
import io
from datetime import date
from typing import Any

from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import FileResponse, JSONResponse, Response, StreamingResponse
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

from src.analytics import build_recommendations, compute_month_analytics
from src.auth import AuthError, resolve_request_user
from src.categories import ALL_CATEGORIES, CATEGORY_MAP
from src.config import STATIC_DIR, load_settings
from src.db import (
    DEMO_USER_ID,
    add_transactions,
    delete_transaction,
    get_available_months,
    get_merchant_rules,
    init_db,
    list_transactions,
    seed_demo_data,
    update_transaction,
    upsert_budget_settings,
)
from src.parser_local import parse_text_local


def _build_state_payload(tg_id: int, month_key: str | None = None) -> dict[str, Any]:
    mk = month_key or date.today().strftime("%Y-%m")
    analytics = compute_month_analytics(tg_id, mk)
    advice = build_recommendations(analytics)
    transactions = list_transactions(tg_id, month_key=analytics["month"], limit=250)
    rules = get_merchant_rules(tg_id)
    return {
        "month": analytics["month"],
        "available_months": get_available_months(tg_id),
        "analytics": analytics,
        "advice": advice,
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
    tg_id, is_demo, user = auth
    settings = load_settings()
    month_key = request.query_params.get("month") or date.today().strftime("%Y-%m")
    state = _build_state_payload(tg_id, month_key)
    return JSONResponse(
        {
            "ok": True,
            "user": user,
            "is_demo": is_demo,
            "bot_configured": settings.bot_configured,
            "categories": ALL_CATEGORIES,
            **state,
        }
    )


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
            amount = float(body.get("amount", 0))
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
            monthly_budget = max(0.0, float(monthly_budget))
        except (TypeError, ValueError):
            return JSONResponse({"ok": False, "error": "Некорректный лимит бюджета."}, status_code=400)

    res = upsert_budget_settings(
        tg_id,
        monthly_budget=monthly_budget,
        currency=currency,
        category_limits=category_limits if isinstance(category_limits, dict) else None,
    )
    month_key = body.get("month") or date.today().strftime("%Y-%m")
    return JSONResponse(
        {
            "ok": True,
            "user": res["user"],
            **_build_state_payload(tg_id, month_key),
        }
    )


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
