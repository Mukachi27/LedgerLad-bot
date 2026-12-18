from __future__ import annotations

import hashlib
import hmac
import json
import tempfile
import time
import unittest
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urlencode

from starlette.testclient import TestClient

from src.analytics import build_recommendations, compute_month_analytics
from src.auth import verify_telegram_init_data
from src.db import (
    add_transactions,
    delete_transaction,
    ensure_user,
    get_merchant_rules,
    init_db,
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

    def test_demo_analytics_and_recommendations(self) -> None:
        seed_demo_data(0, reset=True, db_path=self.db_path)
        a = compute_month_analytics(0, db_path=self.db_path)
        self.assertGreater(a["spent"], 0)
        self.assertGreater(a["income"], 0)
        self.assertGreater(a["recurring"]["monthly_total"], 0)
        self.assertEqual(len(a["categories"]), 10)
        adv = build_recommendations(a)
        self.assertGreaterEqual(len(adv["recommendations"]), 3)
        self.assertIn("summary", adv)
        self.assertGreaterEqual(adv["score"], 25)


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

        # Tampered hash must fail
        bad = init_data.replace("777", "888")
        self.assertIsNone(verify_telegram_init_data(bad, token))

        # Expired must fail
        old_params = {"auth_date": str(int(time.time()) - 999999), "user": user_json}
        old_check = "\n".join(f"{k}={v}" for k, v in sorted(old_params.items()))
        old_params["hash"] = hmac.new(secret, old_check.encode(), hashlib.sha256).hexdigest()
        self.assertIsNone(verify_telegram_init_data(urlencode(old_params), token))


class WebApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(create_app())

    def test_api_lifecycle(self) -> None:
        r = self.client.get("/api/health")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["ok"])

        r = self.client.get("/api/bootstrap")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertTrue(data["ok"])
        self.assertTrue(data["is_demo"])
        start_spent = data["analytics"]["spent"]

        # Create via quick_text
        r = self.client.post("/api/transactions", json={"quick_text": "кофе 420, такси 580"})
        self.assertEqual(r.status_code, 201)
        added = r.json()["added"]
        self.assertEqual(len(added), 2)
        self.assertAlmostEqual(r.json()["analytics"]["spent"], start_spent + 1000.0, places=2)

        # Patch category
        tx_id = added[0]["id"]
        r = self.client.patch(f"/api/transactions/{tx_id}", json={"category": "food", "amount": 500})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["transaction"]["category"], "food")

        # Update budget
        r = self.client.put("/api/budget", json={"monthly_budget": 95000, "category_limits": {"cafe": 7000}})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["analytics"]["monthly_budget"], 95000.0)

        # CSV export
        r = self.client.get("/api/export.csv")
        self.assertEqual(r.status_code, 200)
        self.assertIn("Дата;Тип;Категория", r.content.decode("utf-8-sig"))

        # Delete & reset demo
        r = self.client.delete(f"/api/transactions/{tx_id}")
        self.assertEqual(r.status_code, 200)
        r = self.client.post("/api/demo/reset")
        self.assertEqual(r.status_code, 200)
        self.assertAlmostEqual(r.json()["analytics"]["spent"], start_spent, places=2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
