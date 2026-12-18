import unittest
from unittest.mock import patch

from main import CurrencyConverterApp, currency_id


class TestMain(unittest.TestCase):
    def setUp(self):
        patcher = patch("main.init_db")
        patcher.start()
        self.addCleanup(patcher.stop)
        self.app = CurrencyConverterApp()
        self.app.withdraw()
        self.addCleanup(self.app.destroy)

    def log_text(self):
        return self.app.log_text.get("1.0", "end")

    def test_calculate_loan_success(self):
        self.app.loan_var.set("100000")
        self.app.loan_time_var.set("12")
        self.app.annual_interest_var.set("17")
        self.app.calculate_loan()
        self.assertEqual(self.app.monthly_payment, 9120.48)
        self.assertIn("9120.48", self.app.monthly_label.cget("text"))
        self.assertIn("109445.76", self.app.loan_sum_label.cget("text"))
        self.assertIn("9445.76", self.app.interest_label.cget("text"))

    def test_calculate_loan_invalid_loan_amount(self):
        self.app.loan_time_var.set("12")
        self.app.annual_interest_var.set("17")

        self.app.loan_var.set("0")
        self.app.calculate_loan()
        self.assertEqual(self.app.monthly_payment, 0.0)
        self.assertIn("Сумма кредита должна быть больше 0", self.log_text())

        self.app.loan_var.set("-100")
        self.app.calculate_loan()
        self.assertEqual(self.app.monthly_payment, 0.0)

        self.app.loan_var.set("abc")
        self.app.calculate_loan()
        self.assertEqual(self.app.monthly_payment, 0.0)
        self.assertIn("Нужно ввести число", self.log_text())

    def test_convert_success(self):
        self.app.monthly_payment = 9120.48
        self.app.target_var.set("USD")
        with patch("main.get_saved_rate", return_value=80.0):
            self.app.convert()
        self.assertIn("114.01 USD", self.app.result_label.cget("text"))
        self.assertIn("114.01 USD", self.log_text())

    def test_convert_none_rate(self):
        self.app.monthly_payment = 1000.0
        self.app.target_var.set("USD")
        with patch("main.get_saved_rate", return_value=None):
            self.app.convert()
        self.assertEqual(self.app.result_label.cget("text"), "")
        self.assertIn("Курса USD нет в базе", self.log_text())

    def test_convert_exception(self):
        self.app.monthly_payment = 1000.0
        self.app.target_var.set("EUR")
        with patch(
            "main.get_saved_rate",
            side_effect=Exception("Не удалось прочитать курс: disk"),
        ):
            self.app.convert()
        self.assertEqual(self.app.result_label.cget("text"), "")
        self.assertIn("Не удалось прочитать курс", self.log_text())

    def test_update_db_success(self):
        rates = {"USD": 80.5, "EUR": 90.0}
        with patch("main.fetch_rates", return_value=rates):
            with patch("main.save_rate") as saved:
                self.app.update_db()
        self.assertEqual(saved.call_count, 2)
        saved.assert_any_call(currency_id("EUR"), "EUR", 90.0)
        saved.assert_any_call(currency_id("USD"), "USD", 80.5)
        self.assertEqual(list(self.app.target_entry["values"]), ["EUR", "USD"])
        self.assertIn("Курсы обновлены: 2", self.log_text())

    def test_update_db_empty_rates(self):
        with patch("main.fetch_rates", return_value={}):
            with patch("main.save_rate") as saved:
                self.app.update_db()
        self.assertEqual(saved.call_count, 0)
        self.assertEqual(list(self.app.target_entry["values"]), [])
        self.assertIn("Курсы обновлены: 0", self.log_text())


if __name__ == "__main__":
    unittest.main()
