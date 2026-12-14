from datetime import datetime, timedelta
import os
import datetime as dt
from zoneinfo import ZoneInfo
from icalendar import Calendar, Event
import requests

API_KEY = os.environ["YANDEX_WEATHER_KEY"]
LAT = float(os.getenv("WEATHER_LAT", "55.7558"))  # Москва по умолчанию
LON = float(os.getenv("WEATHER_LON", "37.6173"))

PARTS = {
    "night": "НОЧЬ",
    "morning": "УТРО",
    "day": "ДЕНЬ",
    "evening": "ВЕЧЕР"
}

CONDITIONS = {
    "clear": "☀️ Ясно",
    "partly-cloudy": "⛅ Малая облачность",
    "cloudy": "🌥️ Облачно с прояснениями",
    "overcast": "☁️ Пасмурно",
    "light-rain": "🌦️ Небольшой дождь",
    "rain": "🌧️ Дождь",
    "heavy-rain": "⛈️ Сильный дождь",
    "showers": "🌧️ Ливень",
    "wet-snow": "🌨️ Дождь со снегом",
    "light-snow": "🌨️ Небольшой снег",
    "snow": "❄️ Снег",
    "snow-showers": "❄️ Снегопад",
    "hail": "🧊 Град",
    "thunderstorm": "⚡ Гроза",
    "thunderstorm-with-rain": "⛈️ Дождь с грозой",
    "thunderstorm-with-hail": "⛈️ Гроза с градом",
}

DIRECTION = {
    "nw": "СЗ",
    "n": "С",
    "ne": "СВ",
    "e": "В",
    "se": "ЮВ",
    "s": "Ю",
    "sw": "ЮЗ",
    "w": "З",
    "c": "штиль"
}

API_HOST = "api.weather.yandex.ru"

headers = {
    "X-Yandex-Weather-Key": API_KEY,
    "Content-Type": "application/json",
}

# REST
url = f"https://api.weather.yandex.ru/v2/forecast?lat={LAT}&lon={LON}&limit=2"

r = requests.get(url, headers=headers)
r.raise_for_status()
j = r.json()

#import json 
#with open("response.json", "r") as f:
#    j = json.load(f)

tz_name = j["info"]["tzinfo"]["name"]
tz_offset = j["info"]["tzinfo"]["offset"]
forecasts = j["forecasts"]

tz = ZoneInfo(tz_name)
now = datetime.now(tz)

cal = Calendar()
cal.add("prodid", "-//Yandex Weather ICS//RU")
cal.add("version", "2.0")
cal.add("x-wr-calname", "Яндекс Погода")
cal.add("x-wr-timezone", tz_name)

for f in forecasts:
    daydate = datetime.fromisoformat(f["date"]).date()
    day_short = f["parts"]["day_short"]
    temp = day_short["temp"]
    temp_night = f["parts"]["night_short"]["temp"]
    raw_cond = day_short["condition"]
    condition = CONDITIONS.get(raw_cond, raw_cond)

    event = Event()
    event.add("summary", f"{temp:+}/{temp_night:+}°C {condition}")
    event.add("dtstart", daydate)
    event.add("dtend", daydate + timedelta(days=1))
    event.add('transp', 'TRANSPARENT')
    event.add('X-MICROSOFT-CDO-BUSYSTATUS', 'FREE')
    event.add("uid", f"yandex-weather-{daydate.isoformat()}@github-actions")
    cal.add_component(event)

os.makedirs("docs", exist_ok=True)
with open("docs/yandex_weather.ics", "wb") as f:
    f.write(cal.to_ical())

print("Файл docs/yandex_weather.ics обновлён")