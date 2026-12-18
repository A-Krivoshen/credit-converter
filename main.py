import tkinter
from datetime import datetime
from tkinter import ttk

from api import fetch_rates
from db import get_saved_rate, init_db, save_rate


def currency_id(code):
    # В SQL при повторе id имя валюты не перезаписывается, поэтому номер постоянный.
    result = 0
    for letter in code:
        result = result * 100 + ord(letter)
    return result


class CurrencyConverterApp(tkinter.Tk):
    def __init__(self):
        super().__init__()
        self.title("Конвертер валют")
        self.geometry("520x640")
        self.minsize(480, 560)

        self.loan_var = tkinter.StringVar()
        self.loan_time_var = tkinter.StringVar()
        self.annual_interest_var = tkinter.StringVar()
        self.base_var = "RUB"
        self.target_var = tkinter.StringVar()
        self.monthly_payment = 0.0

        self.create_widgets()
        try:
            init_db()
            self.log("База готова")
        except Exception as e:
            self.log(str(e))

    def create_widgets(self):
        label_font = ("DejaVu Sans", 10)
        bold_font = ("DejaVu Sans", 11, "bold")

        form = ttk.Frame(self, padding=(18, 14, 18, 6))
        form.pack(fill="x")

        ttk.Label(form, text="Сумма кредита:", font=label_font).grid(
            row=0, column=0, sticky="e", pady=4
        )
        ttk.Entry(form, textvariable=self.loan_var, width=18).grid(
            row=0, column=1, padx=8, pady=4
        )
        ttk.Label(form, text="RUB", font=label_font).grid(row=0, column=2, sticky="w")

        ttk.Label(form, text="Срок кредита:", font=label_font).grid(
            row=1, column=0, sticky="e", pady=4
        )
        ttk.Entry(form, textvariable=self.loan_time_var, width=18).grid(
            row=1, column=1, padx=8, pady=4
        )
        ttk.Label(form, text="Мес.", font=label_font).grid(row=1, column=2, sticky="w")

        ttk.Label(form, text="Процентная ставка:", font=label_font).grid(
            row=2, column=0, sticky="e", pady=4
        )
        ttk.Entry(form, textvariable=self.annual_interest_var, width=18).grid(
            row=2, column=1, padx=8, pady=4
        )
        ttk.Label(form, text="%", font=label_font).grid(row=2, column=2, sticky="w")

        ttk.Button(form, text="Рассчитать", command=self.calculate_loan).grid(
            row=3, column=0, columnspan=3, pady=(10, 12)
        )

        self.monthly_label = ttk.Label(
            form, text="Ежемесячный платёж: 0 RUB", font=bold_font
        )
        self.monthly_label.grid(row=4, column=0, columnspan=3, pady=2)
        self.loan_sum_label = ttk.Label(
            form, text="Сумма всех платежей: 0 RUB", font=bold_font
        )
        self.loan_sum_label.grid(row=5, column=0, columnspan=3, pady=2)
        self.interest_label = ttk.Label(
            form, text="Начисленные проценты: 0 RUB", font=bold_font
        )
        self.interest_label.grid(row=6, column=0, columnspan=3, pady=(2, 12))

        ttk.Label(form, text="Базовая валюта:", font=label_font).grid(
            row=7, column=0, sticky="e", pady=4
        )
        ttk.Label(form, text=self.base_var, font=label_font).grid(
            row=7, column=1, sticky="w", padx=8
        )

        ttk.Label(form, text="Целевая валюта:", font=label_font).grid(
            row=8, column=0, sticky="e", pady=4
        )
        self.target_entry = ttk.Combobox(
            form, textvariable=self.target_var, width=16, state="readonly"
        )
        self.target_entry.grid(row=8, column=1, sticky="w", padx=8, pady=4)
        self.target_var.set("USD")

        ttk.Button(form, text="Конвертировать", command=self.convert).grid(
            row=9, column=0, columnspan=3, pady=8
        )

        self.result_label = ttk.Label(form, text="", font=bold_font)
        self.result_label.grid(row=10, column=0, columnspan=3, pady=4)

        ttk.Button(form, text="Обновить курсы", command=self.update_db).grid(
            row=11, column=0, columnspan=3, pady=(6, 8)
        )

        self.log_text = tkinter.Text(
            self, height=8, wrap="word", bg="white", relief="solid", borderwidth=1
        )
        self.log_text.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        self.log_text.configure(state="disabled")

    def log(self, message: str):
        current_time = datetime.now().strftime("%H:%M:%S")
        self.log_text.configure(state="normal")
        self.log_text.insert("end", f"{current_time}  {message}\n")
        self.log_text.configure(state="disabled")
        self.log_text.see("end")

    def is_loan_invalid(self, value: float, message: str) -> bool:
        if value <= 0:
            self.log(message)
            return True
        return False

    def calculate_loan(self):
        entered = (
            (self.loan_var.get(), "Сумма кредита должна быть больше 0"),
            (self.loan_time_var.get(), "Срок кредита должен быть больше 0"),
            (self.annual_interest_var.get(), "Ставка должна быть больше 0"),
        )
        numbers = []
        for text, message in entered:
            try:
                value = float(text.replace(",", ".").strip())
            except ValueError:
                self.log("Нужно ввести число")
                return
            if self.is_loan_invalid(value, message):
                return
            numbers.append(value)

        amount = numbers[0]
        months = numbers[1]
        year_percent = numbers[2]
        month_rate = year_percent / 100 / 12
        growth = (1 + month_rate) ** months
        payment = round(amount * month_rate * growth / (growth - 1), 2)
        full_sum = round(payment * months, 2)
        interest = round(full_sum - amount, 2)

        self.monthly_payment = payment
        self.monthly_label.config(text=f"Ежемесячный платёж: {payment:.2f} RUB")
        self.loan_sum_label.config(text=f"Сумма всех платежей: {full_sum:.2f} RUB")
        self.interest_label.config(text=f"Начисленные проценты: {interest:.2f} RUB")
        self.log("Кредит посчитан")

    def convert(self):
        if self.monthly_payment <= 0:
            self.log("Сначала посчитайте кредит")
            return

        code = self.target_var.get().strip().upper()
        if not code:
            self.log("Выберите валюту")
            return

        try:
            rate = get_saved_rate(code)
        except Exception as e:
            self.log(str(e))
            return

        if rate is None or rate <= 0:
            self.log(f"Курса {code} нет в базе. Нажмите «Обновить курсы»")
            return

        converted = round(self.monthly_payment / rate, 2)
        self.result_label.config(text=f"{converted:.2f} {code}")
        self.log(f"Платёж {self.monthly_payment:.2f} RUB = {converted:.2f} {code}")

    def update_db(self):
        try:
            rates = fetch_rates()
            codes = sorted(rates.keys())
            for code in codes:
                save_rate(currency_id(code), code, rates[code])
        except Exception as e:
            self.log(str(e))
            return

        self.target_entry["values"] = codes
        if self.target_var.get() not in codes and codes:
            self.target_var.set(codes[0])
        self.log(f"Курсы обновлены: {len(codes)}")


if __name__ == "__main__":
    app = CurrencyConverterApp()
    app.mainloop()
