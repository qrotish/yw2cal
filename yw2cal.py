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
    "clear": "☀️  Ясно",
    "partly-cloudy": "⛅  Малая облачность",
    "cloudy": "🌥️  Облачно с прояснениями",
    "overcast": "☁️  Пасмурно",
    "light-rain": "🌦️  Небольшой дождь",
    "rain": "🌧️  Дождь",
    "heavy-rain": "⛈️  Сильный дождь",
    "showers": "🌧️  Ливень",
    "wet-snow": "🌨️  Дождь со снегом",
    "light-snow": "🌨️  Небольшой снег",
    "snow": "❄️  Снег",
    "snow-showers": "❄️  Снегопад",
    "hail": "🧊  Град",
    "thunderstorm": "⚡  Гроза",
    "thunderstorm-with-rain": "⛈️  Дождь с грозой",
    "thunderstorm-with-hail": "⛈️  Гроза с градом",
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
cutoff_start = now - timedelta(hours=4)  # оставляем недавнюю точку текущего дня
cutoff_end = now + timedelta(hours=44)  # запас на следующие сутки

cal = Calendar()
cal.add("prodid", "-//Yandex Weather ICS//RU")
cal.add("version", "2.0")
cal.add("x-wr-calname", "Яндекс Погода")
cal.add("x-wr-timezone", tz_name)

for day in forecasts:
    daydate = datetime.fromisoformat(day["date"]).astimezone(tz)
    
    for n,p in day["parts"].items():

        name = PARTS.get(n)
        if not name:
            continue

        hours = p["_source"].split(",")
        forecast_start = daydate + timedelta(hours=int(hours[0]), seconds=-tz_offset)
        if not (cutoff_start <= forecast_start <= cutoff_end):
            continue

        forecast_end = daydate + timedelta(hours=int(hours[-1]), seconds=-tz_offset)

        temp = p["temp_avg"]
        raw_cond = p["condition"]
        condition = CONDITIONS.get(raw_cond, raw_cond)

        feels_like = p["feels_like"]
        raw_dir = p.get("wind_dir", "c")
        wind_dir = DIRECTION.get(raw_dir, raw_dir)
        wind_speed = p.get("wind_speed", 0.0)
        wind_gust = p.get("wind_gust", 0.0)
        if wind_speed > 0.0 or wind_gust > 0.0:
            wind = f"{wind_dir} {wind_speed}{f' ({wind_gust})' if wind_gust > 0.0 else ''} м/с"
        else:
            wind = wind_dir
        humidity = p.get("humidity", 0)
        uv_index = p.get("uv_index", 0)
        prec_prob = p.get("prec_prob", 0)
        prec_mm = p.get("prec_mm", 0)
        prec = f"{prec_prob}%{f' {prec_mm}мм' if prec_mm > 0 else ''}"

        summary = f"{name} {condition} {temp:+}°C"
        description = "\n".join([
            f"Время прогноза: {forecast_start.strftime('%H:%M')}",
            f"Ощущается как: {feels_like:+}°C",
            f"Осадки: {prec}",
            f"Ветер: {wind}",
            f"Влажность: {humidity}%",
            f"УФ индекс: {uv_index}"
        ])

        #print(summary)
        #print(description)

        event = Event()
        event.add("summary", summary)
        event.add("description", description)
        event.add("dtstart", forecast_start)
        event.add("dtend", forecast_end)
        event.add("uid", f"yandex-weather-{forecast_start.strftime('%Y%m%d%H')}@github-actions")
        cal.add_component(event)

os.makedirs("docs", exist_ok=True)
with open("docs/yandex_weather.ics", "wb") as f:
    f.write(cal.to_ical())

print("Файл docs/yandex_weather.ics обновлён")