# =========================================================
# PAPUNI PRE-FLIGHT AI SYSTEM v2
# GUI + TERMINAL DESTEKLİ
# =========================================================
#
# KURULUM:
#
# pip install requests colorama tkintermapview
#
# Tkinter çoğu Python kurulumunda hazır gelir.
#
# =========================================================

import requests
import tkinter as tk
from tkinter import ttk
from datetime import datetime
from colorama import Fore, init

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
# HAVA DURUMU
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

        print(Fore.RED + f"HAVA DURUMU HATASI: {e}")
        return None


# =========================================================
# TEST UÇUŞ VERİLERİ
# =========================================================

def get_flight_data():

    return {

        "battery_voltage": 15.7,
        "battery_percent": 92,

        "gps_satellites": 13,

        "rssi": 89,

        "compass_interference": 7,

        "airspeed": 18,

        "imu_ok": True,

        "telemetry_ok": True
    }


# =========================================================
# RİSK ANALİZİ
# =========================================================

def calculate_risk(weather, flight):

    risk_score = 0

    # ---------------- RÜZGAR ----------------

    wind = weather["wind_speed"]

    if wind < MAX_SAFE_WIND:
        wind_status = "GUVENLI"
        risk_score += 5

    elif wind < MAX_RISK_WIND:
        wind_status = "RISKLI"
        risk_score += 35

    else:
        wind_status = "TEHLIKELI"
        risk_score += 70

    # ---------------- BATARYA ----------------

    voltage = flight["battery_voltage"]

    if voltage < MIN_SAFE_BATTERY:
        battery_status = "DUSUK"
        risk_score += 40

    else:
        battery_status = "IYI"
        risk_score += 5

    # ---------------- GPS ----------------

    gps = flight["gps_satellites"]

    if gps >= 10:
        gps_status = "GUCLU"
        risk_score += 5

    elif gps >= 6:
        gps_status = "ORTA"
        risk_score += 20

    else:
        gps_status = "ZAYIF"
        risk_score += 50

    # ---------------- TELEMETRI ----------------

    if flight["telemetry_ok"]:
        telemetry_status = "BAGLI"
        risk_score += 5

    else:
        telemetry_status = "KESIK"
        risk_score += 50

    # ---------------- PARAZIT ----------------

    interference = flight["compass_interference"]

    if interference < 10:
        compass_status = "DUSUK"
        risk_score += 5

    elif interference < MAX_COMPASS_INTERFERENCE:
        compass_status = "ORTA"
        risk_score += 20

    else:
        compass_status = "YUKSEK"
        risk_score += 50

    # ---------------- YAGIS ----------------

    if weather["rain"] > 0:
        rain_status = "VAR"
        risk_score += 30

    else:
        rain_status = "YOK"

    # ---------------- SONUC ----------------

    if risk_score <= 40:
        final_decision = "UÇUŞA UYGUN"
        decision_color = "#00ff88"

    elif risk_score <= 80:
        final_decision = "DIKKATLI UC"
        decision_color = "#ffaa00"

    else:
        final_decision = "KALKIS YAPMA"
        decision_color = "#ff4444"

    return {

        "risk_score": risk_score,

        "wind_status": wind_status,
        "battery_status": battery_status,
        "gps_status": gps_status,
        "telemetry_status": telemetry_status,
        "compass_status": compass_status,
        "rain_status": rain_status,

        "final_decision": final_decision,
        "decision_color": decision_color
    }


# =========================================================
# GUI
# =========================================================

def create_gui(weather, flight, result):

    root = tk.Tk()

    root.title("PAPUNI PRE-FLIGHT AI")
    root.geometry("1000x720")
    root.configure(bg="#0b1020")

    # =====================================================
    # BASLIK
    # =====================================================

    title = tk.Label(
        root,
        text="PAPUNI DİJİTAL İKİZ - KALKIŞ İZNİ SİSTEMİ",
        font=("Arial", 24, "bold"),
        bg="#0b1020",
        fg="#00ffee"
    )

    title.pack(pady=15)

    # =====================================================
    # SAAT
    # =====================================================

    date_label = tk.Label(
        root,
        text=f"Tarih: {datetime.now()}",
        font=("Arial", 11),
        bg="#0b1020",
        fg="white"
    )

    date_label.pack()

    # =====================================================
    # ANA FRAME
    # =====================================================

    main_frame = tk.Frame(root, bg="#0b1020")
    main_frame.pack(fill="both", expand=True, padx=20, pady=20)

    # =====================================================
    # SOL PANEL
    # =====================================================

    left_frame = tk.Frame(
        main_frame,
        bg="#11182d",
        bd=2,
        relief="ridge"
    )

    left_frame.pack(side="left", fill="both", expand=True, padx=10)

    # =====================================================
    # SAG PANEL
    # =====================================================

    right_frame = tk.Frame(
        main_frame,
        bg="#11182d",
        bd=2,
        relief="ridge"
    )

    right_frame.pack(side="right", fill="both", expand=True, padx=10)

    # =====================================================
    # HAVA DURUMU
    # =====================================================

    weather_title = tk.Label(
        left_frame,
        text="HAVA DURUMU",
        font=("Arial", 18, "bold"),
        bg="#11182d",
        fg="#00ffee"
    )

    weather_title.pack(pady=10)

    weather_text = f"""
Sıcaklık        : {weather['temperature']} °C

Rüzgar Hızı     : {weather['wind_speed']} km/h

Rüzgar Yönü     : {weather['wind_direction']}°

Nem             : %{weather['humidity']}

Basınç          : {weather['pressure']} hPa

Yağış           : {weather['rain']} mm
"""

    weather_label = tk.Label(
        left_frame,
        text=weather_text,
        justify="left",
        font=("Consolas", 13),
        bg="#11182d",
        fg="white"
    )

    weather_label.pack(anchor="w", padx=20, pady=10)

    # =====================================================
    # UÇUŞ VERİLERİ
    # =====================================================

    flight_title = tk.Label(
        right_frame,
        text="UÇUŞ VERİLERİ",
        font=("Arial", 18, "bold"),
        bg="#11182d",
        fg="#00ffee"
    )

    flight_title.pack(pady=10)

    flight_text = f"""
Batarya Voltajı : {flight['battery_voltage']} V

Batarya         : %{flight['battery_percent']}

GPS Uydu        : {flight['gps_satellites']}

RSSI            : %{flight['rssi']}

Parazit         : %{flight['compass_interference']}

Hava Hızı       : {flight['airspeed']} m/s
"""

    flight_label = tk.Label(
        right_frame,
        text=flight_text,
        justify="left",
        font=("Consolas", 13),
        bg="#11182d",
        fg="white"
    )

    flight_label.pack(anchor="w", padx=20, pady=10)

    # =====================================================
    # ALT PANEL
    # =====================================================

    bottom_frame = tk.Frame(
        root,
        bg="#11182d",
        bd=2,
        relief="ridge"
    )

    bottom_frame.pack(fill="x", padx=20, pady=10)

    # =====================================================
    # RİSK SKORU
    # =====================================================

    risk_label = tk.Label(
        bottom_frame,
        text=f"RİSK SKORU : {result['risk_score']}/100",
        font=("Arial", 22, "bold"),
        bg="#11182d",
        fg=result["decision_color"]
    )

    risk_label.pack(pady=10)

    # =====================================================
    # KARAR
    # =====================================================

    decision_label = tk.Label(
        bottom_frame,
        text=f"SON KARAR : {result['final_decision']}",
        font=("Arial", 28, "bold"),
        bg="#11182d",
        fg=result["decision_color"]
    )

    decision_label.pack(pady=10)

    # =====================================================
    # DETAYLAR
    # =====================================================

    detail_text = f"""
Rüzgar Durumu : {result['wind_status']}
GPS Durumu    : {result['gps_status']}
Batarya       : {result['battery_status']}
Telemetri     : {result['telemetry_status']}
Parazit       : {result['compass_status']}
Yağış         : {result['rain_status']}
"""

    details = tk.Label(
        bottom_frame,
        text=detail_text,
        font=("Consolas", 12),
        bg="#11182d",
        fg="white",
        justify="left"
    )

    details.pack(pady=10)

    # =====================================================
    # YENİLE BUTONU
    # =====================================================

    def refresh():

        root.destroy()
        main()

    refresh_btn = tk.Button(
        root,
        text="VERİLERİ YENİLE",
        font=("Arial", 14, "bold"),
        bg="#00ffee",
        fg="black",
        padx=20,
        pady=10,
        command=refresh
    )

    refresh_btn.pack(pady=15)

    root.mainloop()


# =========================================================
# TERMİNAL RAPORU
# =========================================================

def print_terminal_report(weather, flight, result):

    print("\n")
    print("=" * 55)
    print(Fore.CYAN + "PAPUNI PRE-FLIGHT AI")
    print("=" * 55)

    print(f"Rüzgar       : {weather['wind_speed']} km/h")
    print(f"GPS          : {flight['gps_satellites']} Uydu")
    print(f"Batarya      : %{flight['battery_percent']}")
    print(f"RSSI         : %{flight['rssi']}")
    print(f"Risk Skoru   : {result['risk_score']}/100")

    print(Fore.GREEN + f"\nSONUC : {result['final_decision']}")

    print("=" * 55)


# =========================================================
# MAIN
# =========================================================

def main():

    print(Fore.CYAN + "\nPAPUNI AI SISTEM BASLATILIYOR...\n")

    weather = get_weather_data(API_LAT, API_LON)

    if weather is None:
        return

    flight = get_flight_data()

    result = calculate_risk(weather, flight)

    print_terminal_report(weather, flight, result)

    create_gui(weather, flight, result)


# =========================================================

if __name__ == "__main__":
    main()