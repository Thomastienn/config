"""Calgary weather from Open-Meteo; one cached request every 15 minutes."""

from datetime import datetime
import fcntl
import json
import math
import os
from pathlib import Path
import time
from urllib.parse import urlencode
from urllib.request import urlopen
from zoneinfo import ZoneInfo


REFRESH = 15 * 60
ZONE = ZoneInfo("America/Edmonton")
URL = "https://api.open-meteo.com/v1/forecast?" + urlencode({
    "latitude": 51.05011,
    "longitude": -114.08529,
    "current": "temperature_2m,apparent_temperature,weather_code",
    "daily": "sunrise,sunset,weather_code,temperature_2m_max,temperature_2m_min",
    "timezone": "America/Edmonton",
    "timeformat": "unixtime",
    "forecast_days": 7,
})


def number(value):
    if value is None:
        return None
    if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value):
        return value
    raise ValueError("Invalid weather value")


def validate(data):
    current = data["current"]
    if not number(current["time"]) or current["time"] <= 0:
        raise ValueError("Missing observation time")
    for key in ("temperature_2m", "apparent_temperature", "weather_code"):
        number(current[key])
    arrays = [data["daily"][field] for field in ("time", "sunrise", "sunset", "weather_code",
                                                 "temperature_2m_max", "temperature_2m_min")]
    if not all(isinstance(values, list) for values in arrays) or not arrays[0]:
        raise ValueError("Missing forecast")
    if any(len(values) != len(arrays[0]) for values in arrays):
        raise ValueError("Incomplete forecast")
    for values in arrays:
        for value in values:
            number(value)
    for sunrise, sunset in zip(data["daily"]["sunrise"], data["daily"]["sunset"]):
        if sunrise is not None and sunset is not None and not 0 < sunrise < sunset:
            raise ValueError("Invalid daylight times")


def fetch():
    with urlopen(URL, timeout=10) as response:
        body = response.read(512_001)
    if len(body) > 512_000:
        raise ValueError("Weather response too large")
    data = json.loads(body)
    validate(data)
    return data


def read(cache_file):
    try:
        cached = json.loads(cache_file.read_text())
        validate(cached["data"])
        if not number(cached["updated"]) or cached["updated"] <= 0:
            raise ValueError("Invalid cache time")
        return cached
    except (OSError, ValueError, KeyError, TypeError):
        return {}


def load_weather(cache_dir, now):
    cache_file = cache_dir / "weather.json"
    cached = read(cache_file)
    if cached and 0 <= now - cached["updated"] < REFRESH:
        return cached

    cache_dir.mkdir(parents=True, exist_ok=True)
    with (cache_dir / "refresh.lock").open("a+") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return cached
        lock.seek(0)
        try:
            attempted = float(lock.read() or 0)
        except ValueError:
            attempted = 0
        if 0 <= now - attempted < REFRESH:
            return cached
        # Record attempts before fetching so failures and restarts also respect the interval.
        lock.seek(0)
        lock.truncate()
        lock.write(str(now))
        lock.flush()
        try:
            updated = {"updated": now, "data": fetch()}
            temporary = cache_file.with_suffix(".tmp")
            temporary.write_text(json.dumps(updated, allow_nan=False))
            temporary.replace(cache_file)
        except (OSError, ValueError, KeyError, TypeError):
            return cached
        return updated


def local_time(stamp):
    return datetime.fromtimestamp(stamp, ZONE)


def minutes(stamp):
    local = local_time(stamp)
    return local.hour * 60 + local.minute


# Only validated numbers enter Conky's parsed output; API text never becomes commands.
def call(function, values=()):
    return "${lua " + " ".join([function, *("-" if value is None else str(value) for value in values)]) + "}"


UNAVAILABLE = call("weather") + call("forecast")


def render(cached, now):
    if not cached:
        return UNAVAILABLE
    data, current = cached["data"], cached["data"]["current"]
    today = local_time(now).date()
    daily = data["daily"]
    week = [(local_time(stamp).weekday(), high, low, code) for stamp, high, low, code in
            zip(daily["time"], daily["temperature_2m_max"], daily["temperature_2m_min"], daily["weather_code"])
            if stamp and local_time(stamp).date() >= today][:7]
    night = next((int(not rise <= now < setting) for rise, setting in zip(daily["sunrise"], daily["sunset"])
                  if rise and setting and local_time(rise).date() == today), 0)
    values = [current["temperature_2m"], current["apparent_temperature"], current["weather_code"], night,
              minutes(cached["updated"]), int(now - cached["updated"] >= REFRESH)]
    # Separate calls: Conky pushes every argument on Lua's stack unchecked, which holds about 40.
    return call("weather", values) + call("forecast", [value for day in week for value in day])


def main():
    now = time.time()
    cache_dir = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "conky-weather"
    try:
        print(render(load_weather(cache_dir, now), now))
    except (OSError, ValueError, KeyError, TypeError, OverflowError):
        print(UNAVAILABLE)


if __name__ == "__main__":
    main()
