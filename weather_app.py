import os
from datetime import datetime, timedelta
from collections import defaultdict

import requests
import streamlit as st
import matplotlib.pyplot as plt
from dateutil import tz

st.set_page_config(page_title="Real-Time Weather App", page_icon="⛅", layout="centered")

@st.cache_data(ttl=600)
def fetch_current_weather(city: str, api_key: str, units: str):
    url = "https://api.openweathermap.org/data/2.5/weather"
    params = {"q": city, "appid": api_key, "units": units}
    r = requests.get(url, params=params, timeout=15)
    r.raise_for_status()
    return r.json()

@st.cache_data(ttl=600)
def fetch_forecast(city: str, api_key: str, units: str):
    url = "https://api.openweathermap.org/data/2.5/forecast"
    params = {"q": city, "appid": api_key, "units": units}
    r = requests.get(url, params=params, timeout=15)
    r.raise_for_status()
    return r.json()

def k_to_local(ts_utc_seconds: int, tz_shift_seconds: int) -> datetime:
    """OpenWeatherMap returns UTC timestamps + a timezone shift (seconds) in 'timezone'."""
    return datetime.utcfromtimestamp(ts_utc_seconds) + timedelta(seconds=tz_shift_seconds)

def unit_symbol(units: str) -> str:
    return "°C" if units == "metric" else "°F"

def wind_unit(units: str) -> str:
    return "m/s" if units == "metric" else "mph"

def summarize_daily_temps(forecast_list):
    
    days = defaultdict(list)
    for item in forecast_list:
        
        date_str = item["dt_txt"].split(" ")[0]
        days[date_str].append(item["main"]["temp"])
    
    daily = []
    for d in sorted(days.keys())[:5]:
        temps = days[d]
        daily.append((d, sum(temps) / len(temps)))
    return daily


st.sidebar.header("Settings")
api_key_env = os.getenv("OWM_API_KEY", "")
api_key = api_key = "695c8f88e4ae3c07bd1903339c024019"

unit_choice = st.sidebar.radio("Units", ["Celsius (°C)", "Fahrenheit (°F)"], index=0, horizontal=True)
units = "metric" if unit_choice.startswith("Celsius") else "imperial"

st.title("⛅ Real-Time Weather App")


samples = ["London", "New York", "Tokyo", "Mumbai", "Sydney", "Berlin"]
with st.container():
    col1, col2 = st.columns([3, 2])
    with col1:
        city = st.text_input("Enter city name", value="Mumbai", placeholder="e.g., Paris")
    with col2:
        st.caption("Try:")
        st.write(" | ".join(f"{c}" for c in samples))

if not api_key:
    st.info("Add your OpenWeatherMap API key in the sidebar to begin.")
    st.stop()

if not city.strip():
    st.stop()

try:
    data = fetch_current_weather(city.strip(), api_key, units)
except requests.HTTPError as e:
    st.error(f"Error fetching current weather: {e}")
    st.stop()
except Exception as e:
    st.error(f"Unexpected error: {e}")
    st.stop()

if data.get("cod") != 200:
    msg = data.get("message", "Unknown error")
    st.error(f"City not found or API error: {msg}")
    st.stop()


name = f"{data['name']}, {data['sys'].get('country','')}".strip(", ")
tz_shift = data.get("timezone", 0)
weather = data["weather"][0]
main = data["main"]
wind = data.get("wind", {})


sunrise_local = k_to_local(data["sys"]["sunrise"], tz_shift)
sunset_local = k_to_local(data["sys"]["sunset"], tz_shift)
time_fmt = "%Y-%m-%d %H:%M"

icon_code = weather["icon"]
icon_url = f"https://openweathermap.org/img/wn/{icon_code}@2x.png"

colA, colB = st.columns([1, 3])
with colA:
    st.image(icon_url, width=96)
with colB:
    st.subheader(f"{name}")
    st.write(weather["description"].capitalize())
    st.metric("Temperature", f"{main['temp']:.1f}{unit_symbol(units)}", f"Feels like {main['feels_like']:.1f}{unit_symbol(units)}")


col1, col2, col3 = st.columns(3)
col1.write(f"*Humidity:* {main['humidity']}%")
col1.write(f"*Pressure:* {main['pressure']} hPa")

col2.write(f"*Wind:* {wind.get('speed', 0)} {wind_unit(units)}")
col2.write(f"*Visibility:* {data.get('visibility', 0)/1000:.1f} km")

col3.write(f"*Sunrise:* {sunrise_local.strftime(time_fmt)}")
col3.write(f"*Sunset:* {sunset_local.strftime(time_fmt)}")

st.markdown("---")


try:
    forecast = fetch_forecast(city.strip(), api_key, units)
except requests.HTTPError as e:
    st.error(f"Error fetching forecast: {e}")
    st.stop()
except Exception as e:
    st.error(f"Unexpected error: {e}")
    st.stop()

if str(forecast.get("cod")) != "200":
    msg = forecast.get("message", "Unknown error")
    st.error(f"Forecast API error: {msg}")
    st.stop()

daily = summarize_daily_temps(forecast["list"])
if not daily:
    st.info("No forecast data available.")
else:
    dates = [datetime.strptime(d, "%Y-%m-%d").strftime("%a %d %b") for d, _ in daily]
    temps = [t for _, t in daily]

    st.subheader("5-Day Forecast")
    fig, ax = plt.subplots()
    ax.plot(dates, temps, marker="o")
    ax.set_ylabel(f"Avg Temp ({unit_symbol(units)})")
    ax.set_xlabel("Day")
    ax.set_title(f"Next 5 days in {name}")
    ax.grid(True, linestyle="--", alpha=0.3)
    plt.xticks(rotation=30, ha="right")
    st.pyplot(fig)

st.caption(
    "Data source: OpenWeatherMap • Tip: use the sidebar to switch Celsius/Fahrenheit."
)