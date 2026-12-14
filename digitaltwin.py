# =========================================================
# PAPUNI PRE-FLIGHT AI SYSTEM
# Uçuş Öncesi Ortam Analiz ve Kalkış Karar Sistemi
# =========================================================
#
# GEREKLİ KURULUMLAR:
#
# pip install requests pymavlink colorama
#
# =========================================================

import requests
import math
import time
from datetime import datetime
from colorama import Fore, Style, init

init(autoreset=True)

# =========================================================
# AYARLAR
# =========================================================

API_LAT = 41.0082
API_LON = 28.9784

MAX_SAFE_WIND = 20
MAX_RISK_WIND = 35

MIN_SAFE_BATTERY = 15.2
MIN_BATTERY_PERCENT = 40

MIN_GPS_SATELLITES = 8

MAX_COMPASS_INTERFERENCE = 25

# =========================================================
# HAVA DURUMU VERİSİ
# =========================================================

def get_weather_data(lat, lon):

    url = (
        f"https://api.open-meteo.com/v1/forecast?"
        f"latitude={lat}&longitude={lon}"
        f"&current=temperature_2m,wind_speed_10m,wind_direction_10m,"
        f"relative_humidity_2m,precipitation,pressure_msl"
    )

    try:
        response = requests.get(url, timeout=10)
        data = response.json()

        current = data["current"]

        return {
            "temperature": current["temperature_2m"],
            "wind_speed": current["wind_speed_10m"],
            "wind_direction": current["wind_direction_10m"],
            "humidity": current["relative_humidity_2m"],
            "rain": current["precipitation"],
            "pressure": current["pressure_msl"]
        }

    except Exception as e:
        print(Fore.RED + f"Hava durumu verisi alınamadı: {e}")
        return None


# =========================================================
# PIXHAWK / SENSÖR SİMÜLASYONU
# =========================================================
#
# BURAYI GERÇEK PIXHAWK VERİLERİYLE
# SONRA DEĞİŞTİRECEĞİZ
#
# ŞİMDİLİK TEST İÇİN SAHTE VERİLER
#
# =========================================================

def get_flight_data():

    return {

        "battery_voltage": 15.8,
        "battery_percent": 91,

        "gps_satellites": 14,

        "rssi": 92,

        "compass_interference": 8,

        "airspeed": 17,

        "imu_ok": True,

        "telemetry_ok": True
    }


# =========================================================
# RİSK HESAPLAMA
# =========================================================

def calculate_risk(weather, flight):

    risk_score = 0

    # -----------------------------------------------------
    # RÜZGAR
    # -----------------------------------------------------

    wind = weather["wind_speed"]

    if wind < MAX_SAFE_WIND:
        wind_status = "GÜVENLİ"
        risk_score += 5

    elif wind < MAX_RISK_WIND:
        wind_status = "RİSKLİ"
        risk_score += 35

    else:
        wind_status = "TEHLİKELİ"
        risk_score += 70

    # -----------------------------------------------------
    # BATARYA
    # -----------------------------------------------------

    voltage = flight["battery_voltage"]
    battery_percent = flight["battery_percent"]

    if voltage < MIN_SAFE_BATTERY or battery_percent < MIN_BATTERY_PERCENT:
        battery_status = "DÜŞÜK"
        risk_score += 40

    else:
        battery_status = "İYİ"
        risk_score += 5

    # -----------------------------------------------------
    # GPS
    # -----------------------------------------------------

    gps = flight["gps_satellites"]

    if gps >= 10:
        gps_status = "GÜÇLÜ"
        risk_score += 5

    elif gps >= 6:
        gps_status = "ORTA"
        risk_score += 20

    else:
        gps_status = "ZAYIF"
        risk_score += 50

    # -----------------------------------------------------
    # TELEMETRİ
    # -----------------------------------------------------

    if flight["telemetry_ok"]:
        telemetry_status = "BAĞLI"
        risk_score += 5

    else:
        telemetry_status = "KESİK"
        risk_score += 50

    # -----------------------------------------------------
    # PARAZİT
    # -----------------------------------------------------

    interference = flight["compass_interference"]

    if interference < 10:
        compass_status = "DÜŞÜK"
        risk_score += 5

    elif interference < MAX_COMPASS_INTERFERENCE:
        compass_status = "ORTA"
        risk_score += 20

    else:
        compass_status = "YÜKSEK"
        risk_score += 50

    # -----------------------------------------------------
    # YAĞIŞ
    # -----------------------------------------------------

    if weather["rain"] > 0:
        rain_status = "YAĞIŞ VAR"
        risk_score += 30

    else:
        rain_status = "YAĞIŞ YOK"
        risk_score += 0

    # -----------------------------------------------------
    # SON KARAR
    # -----------------------------------------------------

    if risk_score <= 40:
        final_decision = "UÇUŞA UYGUN"

    elif risk_score <= 80:
        final_decision = "DİKKATLİ UÇ"

    else:
        final_decision = "KALKIŞ YAPMA"

    return {

        "risk_score": risk_score,

        "wind_status": wind_status,
        "battery_status": battery_status,
        "gps_status": gps_status,
        "telemetry_status": telemetry_status,
        "compass_status": compass_status,
        "rain_status": rain_status,

        "final_decision": final_decision
    }


# =========================================================
# RAPOR EKRANI
# =========================================================

def print_report(weather, flight, result):

    print("\n")
    print("=" * 55)
    print(Fore.CYAN + "        PAPUNI PRE-FLIGHT AI SYSTEM")
    print("=" * 55)

    print(f"Tarih: {datetime.now()}")
    print("-" * 55)

    print(Fore.YELLOW + "HAVA DURUMU")
    print(f"Sıcaklık           : {weather['temperature']} °C")
    print(f"Rüzgar Hızı        : {weather['wind_speed']} km/h")
    print(f"Rüzgar Yönü        : {weather['wind_direction']}°")
    print(f"Nem                : %{weather['humidity']}")
    print(f"Basınç             : {weather['pressure']} hPa")
    print(f"Yağış              : {weather['rain']} mm")

    print("-" * 55)

    print(Fore.YELLOW + "UÇUŞ VERİLERİ")
    print(f"Batarya Voltajı    : {flight['battery_voltage']} V")
    print(f"Batarya Seviyesi   : %{flight['battery_percent']}")
    print(f"GPS Uydu Sayısı    : {flight['gps_satellites']}")
    print(f"RSSI               : %{flight['rssi']}")
    print(f"Parazit Seviyesi   : %{flight['compass_interference']}")
    print(f"Hava Hızı          : {flight['airspeed']} m/s")

    print("-" * 55)

    print(Fore.YELLOW + "ANALİZ SONUCU")

    print(f"Rüzgar Durumu      : {result['wind_status']}")
    print(f"Batarya Durumu     : {result['battery_status']}")
    print(f"GPS Durumu         : {result['gps_status']}")
    print(f"Telemetri          : {result['telemetry_status']}")
    print(f"Parazit Durumu     : {result['compass_status']}")
    print(f"Yağış Durumu       : {result['rain_status']}")

    print("-" * 55)

    score = result["risk_score"]

    if score < 40:
        color = Fore.GREEN

    elif score < 80:
        color = Fore.YELLOW

    else:
        color = Fore.RED

    print(color + f"RİSK SKORU         : {score}/100")

    decision = result["final_decision"]

    if decision == "UÇUŞA UYGUN":
        decision_color = Fore.GREEN

    elif decision == "DİKKATLİ UÇ":
        decision_color = Fore.YELLOW

    else:
        decision_color = Fore.RED

    print(decision_color + f"SON KARAR          : {decision}")

    print("=" * 55)


# =========================================================
# ANA PROGRAM
# =========================================================

def main():

    print(Fore.CYAN + "\nPAPUNI PRE-FLIGHT AI BAŞLATILIYOR...\n")

    weather = get_weather_data(API_LAT, API_LON)

    if weather is None:
        return

    flight = get_flight_data()

    result = calculate_risk(weather, flight)

    print_report(weather, flight, result)


# =========================================================

if __name__ == "__main__":
    main()