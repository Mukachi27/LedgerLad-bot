from __future__ import annotations

import hashlib
import hmac
import json
import sqlite3
import tempfile
import time
import unittest
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urlencode

from starlette.testclient import TestClient

from src.analytics import build_recommendations, compute_dreams_summary, compute_month_analytics
from src.auth import verify_telegram_init_data
from src.bot import _build_dream_view, _build_history_view, _build_profile_view, _parse_deadline_input, _reply_keyboard
from src.db import (
    add_dream_contribution,
    add_transactions,
    create_dream,
    delete_dream,
    delete_transaction,
    ensure_user,
    get_merchant_rules,
    init_db,
    save_onboarding_profile,
    seed_demo_data,
    update_transaction,
)
from src.parser_local import parse_text_local
from src.web import create_app


class ParserTests(unittest.TestCase):
    def test_multi_item_russian_text(self) -> None:
        items = parse_text_local("кофе 350, такси 680 и вкусвилл 2450")
        self.assertEqual(len(items), 3)
        self.assertEqual(items[0]["category"], "cafe")
        self.assertEqual(items[0]["amount"], 350.0)
        self.assertEqual(items[1]["category"], "transport")
        self.assertEqual(items[1]["amount"], 680.0)
        self.assertEqual(items[2]["category"], "food")
        self.assertEqual(items[2]["amount"], 2450.0)

    def test_shorthand_decimal_income_and_dates(self) -> None:
        items = parse_text_local("вчера аптека 1.5к; кофе 350,50; +85 000 зарплата; подписка яндекс плюс 399")
        self.assertEqual(len(items), 4)
        self.assertEqual(items[0]["occurred_at"], (date.today() - timedelta(days=1)).isoformat())
        self.assertEqual(items[0]["amount"], 1500.0)
        self.assertEqual(items[0]["category"], "health")
        self.assertEqual(items[1]["amount"], 350.5)
        self.assertEqual(items[1]["category"], "cafe")
        self.assertEqual(items[2]["type"], "income")
        self.assertEqual(items[2]["amount"], 85000.0)
        self.assertEqual(items[2]["category"], "salary")
        self.assertEqual(items[3]["category"], "subscriptions")
        self.assertTrue(items[3]["is_recurring"])

    def test_user_rules_override_dictionary(self) -> None:
        items = parse_text_local("лавка 900", user_rules={"лавка": "health"})
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["category"], "health")


class DbAndAnalyticsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "test.db"
        init_db(self.db_path)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_non_destructive_migration_from_old_schema(self) -> None:
        old_db = Path(self.tmp.name) / "old.db"
        conn = sqlite3.connect(str(old_db))
        conn.executescript(
            """
            CREATE TABLE users (
                tg_id INTEGER PRIMARY KEY,
                first_name TEXT NOT NULL DEFAULT 'Пользователь',
                username TEXT DEFAULT '',
                currency TEXT NOT NULL DEFAULT 'RUB',
                monthly_budget REAL NOT NULL DEFAULT 85000,
                created_at TEXT NOT NULL
            );
            INSERT INTO users VALUES (42, 'Анна', 'anna', 'RUB', 70000, '2026-12-01T10:00:00');
            CREATE TABLE transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_tg_id INTEGER NOT NULL,
                type TEXT NOT NULL,
                amount REAL NOT NULL,
                currency TEXT NOT NULL,
                category TEXT NOT NULL,
                merchant TEXT NOT NULL,
                note TEXT DEFAULT '',
                occurred_at TEXT NOT NULL,
                source TEXT NOT NULL DEFAULT 'manual',
                is_recurring INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );
            INSERT INTO transactions (user_tg_id, type, amount, currency, category, merchant, occurred_at, created_at)
            VALUES (42, 'expense', 500, 'RUB', 'cafe', 'Кофе', '2026-12-18', '2026-12-18T10:00:00');
            """
        )
        conn.commit()
        conn.close()

        init_db(old_db)
        user = ensure_user(42, db_path=old_db)
        self.assertEqual(user["first_name"], "Анна")
        self.assertEqual(user["monthly_budget"], 70000.0)
        self.assertFalse(user["onboarding_done"])
        self.assertEqual(user["monthly_income"], 0.0)
        self.assertEqual(user["housing_cost"], 0.0)
        self.assertEqual(user["credits_cost"], 0.0)
        a = compute_month_analytics(42, "2026-12", db_path=old_db)
        self.assertEqual(a["spent"], 500.0)

    def test_auto_learning_rule_on_category_change(self) -> None:
        uid = 12345
        ensure_user(uid, db_path=self.db_path)
        added = add_transactions(
            uid,
            [{"type": "expense", "amount": 1200, "category": "other", "merchant": "Мойка Люкс", "occurred_at": date.today().isoformat()}],
            db_path=self.db_path,
        )
        tx_id = added[0]["id"]
        updated = update_transaction(uid, tx_id, {"category": "transport"}, learn_rule=True, db_path=self.db_path)
        self.assertIsNotNone(updated)
        self.assertEqual(updated["category"], "transport")
        self.assertTrue(updated.get("rule_saved"))
        rules = get_merchant_rules(uid, db_path=self.db_path)
        self.assertEqual(rules.get("мойка люкс"), "transport")
        parsed = parse_text_local("мойка люкс 950", user_rules=rules)
        self.assertEqual(parsed[0]["category"], "transport")
        self.assertTrue(delete_transaction(uid, tx_id, db_path=self.db_path))

    def test_dream_savings_math_and_recommendations(self) -> None:
        uid = 555
        save_onboarding_profile(
            uid,
            monthly_income=100000,
            housing_cost=40000,
            credits_cost=20000,
            other_fixed_cost=5000,
            monthly_budget=35000,
            db_path=self.db_path,
        )
        dl = (date.today().replace(day=1) + timedelta(days=185)).replace(day=1).isoformat()
        dream = create_dream(uid, "Ноутбук", 120000, dl, saved_amount=0, db_path=self.db_path)
        summary = compute_dreams_summary(uid, db_path=self.db_path)
        self.assertEqual(summary["active_count"], 1)
        needed = summary["primary"]["monthly_needed"]
        self.assertGreater(needed, 15000)

        add_dream_contribution(uid, dream["id"], 5000, "Первый взнос", db_path=self.db_path)
        summary2 = compute_dreams_summary(uid, db_path=self.db_path)
        self.assertEqual(summary2["primary"]["saved_amount"], 5000.0)
        self.assertEqual(summary2["primary"]["saved_this_month"], 5000.0)

        # Complete dream
        add_dream_contribution(uid, dream["id"], 115000, "Финал", db_path=self.db_path)
        summary3 = compute_dreams_summary(uid, db_path=self.db_path)
        self.assertEqual(summary3["active_count"], 0)
        self.assertEqual(summary3["items"][0]["status"], "completed")
        self.assertTrue(delete_dream(uid, dream["id"], db_path=self.db_path))

    def test_demo_analytics_and_recommendations(self) -> None:
        seed_demo_data(0, reset=True, db_path=self.db_path)
        a = compute_month_analytics(0, db_path=self.db_path)
        self.assertGreater(a["spent"], 0)
        self.assertGreater(a["income"], 0)
        self.assertGreater(a["recurring"]["monthly_total"], 0)
        self.assertEqual(len(a["categories"]), 10)
        self.assertIsNotNone(a["dreams"]["primary"])
        adv = build_recommendations(a)
        self.assertGreaterEqual(len(adv["recommendations"]), 4)
        self.assertTrue(any(r["id"].startswith("dream_") for r in adv["recommendations"]))
        self.assertGreaterEqual(adv["score"], 25)


class BotHelpersTests(unittest.TestCase):
    def test_reply_keyboard_and_views(self) -> None:
        kb = _reply_keyboard()
        labels = [btn.text for row in kb.keyboard for btn in row]
        self.assertIn("🎯 Мечта", labels)
        self.assertIn("📜 История", labels)
        self.assertIn("⚙️ Анкета и бюджет", labels)
        self.assertIsNotNone(_parse_deadline_input("6"))
        self.assertIsNotNone(_parse_deadline_input("1 год"))
        self.assertEqual(_parse_deadline_input("01.08.2027"), "2027-08-01")
        seed_demo_data(0, reset=False)
        h_text, h_kb = _build_history_view(0, page=0)
        self.assertIn("История трат", h_text)
        self.assertGreater(len(h_kb.inline_keyboard), 0)
        d_text, d_kb = _build_dream_view(0)
        self.assertIn("Поездка в Японию", d_text)
        self.assertGreater(len(d_kb.inline_keyboard), 0)
        p_text, _ = _build_profile_view(0)
        self.assertIn("Анкета и бюджет", p_text)


class AuthTests(unittest.TestCase):
    def test_telegram_init_data_hmac(self) -> None:
        token = "123456:ABCDEF_secret_token"
        user_json = json.dumps({"id": 777, "first_name": "Иван"}, ensure_ascii=False)
        auth_date = str(int(time.time()))
        params = {"auth_date": auth_date, "user": user_json}
        check_str = "\n".join(f"{k}={v}" for k, v in sorted(params.items()))
        secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
        params["hash"] = hmac.new(secret, check_str.encode(), hashlib.sha256).hexdigest()

        init_data = urlencode(params)
        parsed = verify_telegram_init_data(init_data, token)
        self.assertIsNotNone(parsed)
        self.assertEqual(parsed["id"], 777)

        bad = init_data.replace("777", "888")
        self.assertIsNone(verify_telegram_init_data(bad, token))

        old_params = {"auth_date": str(int(time.time()) - 999999), "user": user_json}
        old_check = "\n".join(f"{k}={v}" for k, v in sorted(old_params.items()))
        old_params["hash"] = hmac.new(secret, old_check.encode(), hashlib.sha256).hexdigest()
        self.assertIsNone(verify_telegram_init_data(urlencode(old_params), token))


class WebApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(create_app())

    def test_api_lifecycle_with_onboarding_and_dreams(self) -> None:
        r = self.client.get("/api/health")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["ok"])

        r = self.client.get("/api/bootstrap")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertTrue(data["ok"])
        self.assertTrue(data["is_demo"])
        self.assertIn("dreams", data)
        start_spent = data["analytics"]["spent"]

        # Onboarding survey save (with dream)
        r = self.client.post(
            "/api/onboarding",
            json={
                "monthly_income": 120000,
                "housing_cost": 30000,
                "credits_cost": 10000,
                "other_fixed_cost": 5000,
                "dream": {"title": "Отпуск", "target_amount": 90000, "months": 6, "saved_amount": 0},
            },
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["user"]["monthly_income"], 120000.0)
        self.assertEqual(r.json()["user"]["housing_cost"], 30000.0)
        self.assertTrue(r.json()["user"]["onboarding_done"])

        # Dream CRUD & contribution
        r = self.client.post(
            "/api/dreams",
            json={"title": "Камера", "target_amount": 60000, "months": 6, "saved_amount": 10000},
        )
        self.assertEqual(r.status_code, 201)
        dream_id = r.json()["dream"]["id"]

        r = self.client.post(f"/api/dreams/{dream_id}/contribute", json={"amount": 5000, "note": "Премия"})
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()["dream"]["saved_amount"], 15000.0)

        r = self.client.patch(f"/api/dreams/{dream_id}", json={"title": "Новая камера"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["dream"]["title"], "Новая камера")

        r = self.client.delete(f"/api/dreams/{dream_id}")
        self.assertEqual(r.status_code, 200)

        # Quick text transaction & delete
        r = self.client.post("/api/transactions", json={"quick_text": "кофе 420, такси 580"})
        self.assertEqual(r.status_code, 201)
        added = r.json()["added"]
        self.assertEqual(len(added), 2)
        self.assertAlmostEqual(r.json()["analytics"]["spent"], start_spent + 1000.0, places=2)

        tx_id = added[0]["id"]
        r = self.client.patch(f"/api/transactions/{tx_id}", json={"category": "food", "amount": 500})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["transaction"]["category"], "food")

        r = self.client.put("/api/budget", json={"monthly_budget": 95000, "category_limits": {"cafe": 7000}})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["analytics"]["monthly_budget"], 95000.0)

        r = self.client.get("/api/export.csv")
        self.assertEqual(r.status_code, 200)
        self.assertIn("Дата;Тип;Категория", r.content.decode("utf-8-sig"))

        r = self.client.delete(f"/api/transactions/{tx_id}")
        self.assertEqual(r.status_code, 200)
        r = self.client.post("/api/demo/reset")
        self.assertEqual(r.status_code, 200)
        self.assertAlmostEqual(r.json()["analytics"]["spent"], start_spent, places=2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
