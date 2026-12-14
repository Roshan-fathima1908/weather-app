"""Project 05: Weather App with Live OpenWeather API

Setup:
    pip install requests
    Get a free API key at https://openweathermap.org/api (new keys take
    10 min - 2 hours to activate).
    Set it as an environment variable (recommended):
        Windows (PowerShell):  $env:OPENWEATHER_API_KEY = "your_key"
        or just paste it when the program asks.

Run:
    python weather_app.py          # command-line mode
    python weather_app.py --gui    # Tkinter window
"""

import os
import sys
from collections import Counter, defaultdict

import requests

BASE_URL = "https://api.openweathermap.org/data/2.5"


# ---------- API layer ----------
def get_api_key():
    key = os.environ.get("OPENWEATHER_API_KEY", "").strip()
    if not key:
        key = input("Enter your OpenWeather API key: ").strip()
    return key


def fetch_json(endpoint, city, api_key):
    """Call the OpenWeather REST API and return the parsed JSON.
    Raises ValueError with a friendly message on any problem."""
    params = {"q": city, "appid": api_key, "units": "metric"}
    try:
        response = requests.get(f"{BASE_URL}/{endpoint}", params=params, timeout=10)
    except requests.exceptions.ConnectionError:
        raise ValueError("No internet connection.")
    except requests.exceptions.Timeout:
        raise ValueError("The request timed out. Try again.")

    if response.status_code == 401:
        raise ValueError("Invalid API key (new keys can take a while to activate).")
    if response.status_code == 404:
        raise ValueError(f"City '{city}' not found.")
    if response.status_code == 429:
        raise ValueError("Too many requests. Wait a minute and retry.")
    if response.status_code != 200:
        raise ValueError(f"API error (status {response.status_code}).")
    return response.json()


# ---------- JSON parsing ----------
def parse_current(data):
    return {
        "city": f"{data['name']}, {data['sys']['country']}",
        "temp": data["main"]["temp"],
        "feels_like": data["main"]["feels_like"],
        "humidity": data["main"]["humidity"],
        "pressure": data["main"]["pressure"],
        "wind": data["wind"]["speed"],
        "description": data["weather"][0]["description"].title(),
    }


def parse_forecast(data):
    """Group the 3-hour forecast entries by day: min/max temp + common condition."""
    days = defaultdict(lambda: {"temps": [], "conditions": []})
    for entry in data["list"]:
        day = entry["dt_txt"].split(" ")[0]
        days[day]["temps"].append(entry["main"]["temp"])
        days[day]["conditions"].append(entry["weather"][0]["description"])

    result = []
    for day, info in list(days.items())[:5]:
        result.append({
            "date": day,
            "min": min(info["temps"]),
            "max": max(info["temps"]),
            "description": Counter(info["conditions"]).most_common(1)[0][0].title(),
        })
    return result


# ---------- Display (shared text) ----------
def format_weather(current, forecast):
    lines = [
        f"Weather in {current['city']}",
        "=" * 36,
        f"Condition  : {current['description']}",
        f"Temperature: {current['temp']:.1f} C (feels like {current['feels_like']:.1f} C)",
        f"Humidity   : {current['humidity']}%",
        f"Pressure   : {current['pressure']} hPa",
        f"Wind       : {current['wind']} m/s",
        "",
        "5-Day Forecast",
        "-" * 36,
    ]
    for d in forecast:
        lines.append(f"{d['date']}  {d['min']:5.1f} / {d['max']:5.1f} C  {d['description']}")
    return "\n".join(lines)


def get_weather_report(city, api_key):
    current = parse_current(fetch_json("weather", city, api_key))
    forecast = parse_forecast(fetch_json("forecast", city, api_key))
    return format_weather(current, forecast)


# ---------- CLI ----------
def run_cli():
    print("=== Weather App ===")
    api_key = get_api_key()
    while True:
        city = input("\nEnter city name (or 'q' to quit): ").strip()
        if city.lower() == "q":
            print("Goodbye!")
            break
        if not city:
            print("Please enter a city name.")
            continue
        try:
            print("\n" + get_weather_report(city, api_key))
        except ValueError as err:
            print(f"Error: {err}")


# ---------- Tkinter GUI ----------
def run_gui():
    import tkinter as tk
    from tkinter import messagebox, simpledialog

    root = tk.Tk()
    root.title("Weather App")
    root.geometry("460x420")

    api_key = os.environ.get("OPENWEATHER_API_KEY", "").strip()
    if not api_key:
        api_key = simpledialog.askstring("API key", "Enter your OpenWeather API key:") or ""

    tk.Label(root, text="Enter city:", font=("Arial", 12)).pack(pady=(15, 5))
    entry = tk.Entry(root, font=("Arial", 14), width=24)
    entry.pack()
    output = tk.Label(root, text="", font=("Courier New", 10), justify="left")
    output.pack(pady=15)

    def search(event=None):
        city = entry.get().strip()
        if not city:
            messagebox.showwarning("Missing city", "Please enter a city name.")
            return
        try:
            output.config(text=get_weather_report(city, api_key))
        except ValueError as err:
            messagebox.showerror("Error", str(err))

    tk.Button(root, text="Get Weather", font=("Arial", 12), command=search).pack(pady=8)
    entry.bind("<Return>", search)
    root.mainloop()


if __name__ == "__main__":
    if "--gui" in sys.argv:
        run_gui()
    else:
        run_cli()
