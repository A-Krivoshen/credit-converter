import json
import urllib.request


API_URL = "https://www.cbr-xml-daily.ru/daily_json.js"


def fetch_rates() -> dict:
    try:
        response = urllib.request.urlopen(API_URL, timeout=20)
        text = response.read().decode("utf-8")
        data = json.loads(text)
    except Exception as e:
        raise Exception(f"Не удалось получить курсы: {e}")

    valutes = data.get("Valute")
    if not valutes:
        raise Exception("В ответе банка нет курсов")

    result = {}
    for code in valutes:
        item = valutes[code]
        nominal = float(item["Nominal"])
        value = float(item["Value"])
        # В базе лежит цена 1 единицы в рублях. Nominal у йены, например, 100.
        result[code] = value / nominal
    return result
