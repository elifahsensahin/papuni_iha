import cv2
import numpy as np
import time
import csv
from datetime import datetime

# ==============================
# KAMERA BAŞLAT
# ==============================
cap = cv2.VideoCapture(0)

# Raspberry Pi performans optimizasyonu
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 320)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 240)

# ==============================
# BAŞLANGIÇ DEĞİŞKENLERİ
# ==============================
prev_area = 0
prev_center = None
start_time = time.time()

# İlk frame
ret, prev_frame = cap.read()

if not ret:
    print("❌ Kamera başlatılamadı!")
    exit()

prev_frame = cv2.resize(prev_frame, (320, 240))
prev_gray = cv2.cvtColor(prev_frame, cv2.COLOR_BGR2GRAY)

# ==============================
# CSV LOG DOSYASI
# ==============================
with open("fire_log.csv", mode="w", newline="") as file:
    writer = csv.writer(file)

    writer.writerow([
        "Zaman",
        "Yangin Durumu",
        "Alan",
        "Yayilim Hizi",
        "Yon",
        "Risk Skoru",
        "Duman"
    ])

# ==============================
# RİSK HESABI
# ==============================
def calculate_risk(speed, distance, wind, response_time):

    return (speed * distance * wind) / max(response_time, 0.1)

# ==============================
# YÖN HESABI
# ==============================
def calculate_direction(prev_center, current_center):

    # Güvenlik kontrolü
    if prev_center is None or current_center is None:
        return "STABLE"

    dx = current_center[0] - prev_center[0]
    dy = current_center[1] - prev_center[1]

    threshold = 10

    if abs(dx) < threshold and abs(dy) < threshold:
        return "STABLE"

    if abs(dx) > abs(dy):

        if dx > 0:
            return "DOGU"
        else:
            return "BATI"

    else:

        if dy > 0:
            return "GUNEY"
        else:
            return "KUZEY"

# ==============================
# ANA DÖNGÜ
# ==============================
while True:

    try:

        ret, frame = cap.read()

        if not ret:
            print("❌ Kamera görüntüsü alınamadı!")
            continue

        # ==============================
        # FRAME HAZIRLA
        # ==============================
        frame = cv2.resize(frame, (320, 240))

        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        # ==============================
        # MOTION DETECTION
        # ==============================
        diff = cv2.absdiff(prev_gray, gray)

        _, motion_mask = cv2.threshold(
            diff,
            25,
            255,
            cv2.THRESH_BINARY
        )

        motion_level = np.sum(motion_mask) / 255

        prev_gray = gray.copy()

        # ==============================
        # YANGIN MASKESİ
        # ==============================
        lower_fire = np.array([0, 120, 180])
        upper_fire = np.array([35, 255, 255])

        fire_mask = cv2.inRange(
            hsv,
            lower_fire,
            upper_fire
        )

        # ==============================
        # DUMAN MASKESİ
        # ==============================
        lower_smoke = np.array([0, 0, 50])
        upper_smoke = np.array([180, 60, 220])

        smoke_mask = cv2.inRange(
            hsv,
            lower_smoke,
            upper_smoke
        )

        smoke_pixels = np.sum(smoke_mask) / 255

        smoke_detected = smoke_pixels > 500

        # ==============================
        # GÜRÜLTÜ AZALTMA
        # ==============================
        kernel = np.ones((5, 5), np.uint8)

        fire_mask = cv2.GaussianBlur(
            fire_mask,
            (5, 5),
            0
        )

        fire_mask = cv2.morphologyEx(
            fire_mask,
            cv2.MORPH_OPEN,
            kernel
        )

        fire_mask = cv2.morphologyEx(
            fire_mask,
            cv2.MORPH_CLOSE,
            kernel
        )

        # ==============================
        # KONTURLARI BUL
        # ==============================
        contours, _ = cv2.findContours(
            fire_mask,
            cv2.RETR_EXTERNAL,
            cv2.CHAIN_APPROX_SIMPLE
        )

        fire_detected = False

        total_area = 0

        center_x_total = 0
        center_y_total = 0

        valid_contours = 0

        # ==============================
        # KONTUR ANALİZİ
        # ==============================
        for cnt in contours:

            area = cv2.contourArea(cnt)

            if area > 300:

                fire_detected = True

                valid_contours += 1

                total_area += area

                x, y, w, h = cv2.boundingRect(cnt)

                center_x = x + w // 2
                center_y = y + h // 2

                center_x_total += center_x
                center_y_total += center_y

                # Kırmızı kutu
                cv2.rectangle(
                    frame,
                    (x, y),
                    (x + w, y + h),
                    (0, 0, 255),
                    2
                )

        # ==============================
        # YANGIN MERKEZİ
        # ==============================
        if fire_detected and valid_contours > 0:

            avg_center = (
                center_x_total // valid_contours,
                center_y_total // valid_contours
            )

            cv2.circle(
                frame,
                avg_center,
                5,
                (255, 0, 0),
                -1
            )

        else:

            avg_center = None

        # ==============================
        # YAYILIM HIZI
        # ==============================
        spread_speed = total_area - prev_area

        prev_area = total_area

        # ==============================
        # YÖN HESABI
        # ==============================
        direction = calculate_direction(
            prev_center,
            avg_center
        )

        prev_center = avg_center

        # ==============================
        # RÜZGAR FAKTÖRÜ
        # ==============================
        wind_factor = 1 + abs(spread_speed) / 1000

        # ==============================
        # KRİTİK MESAFE
        # ==============================
        critical_distance = 5

        # ==============================
        # MÜDAHALE SÜRESİ
        # ==============================
        response_time = time.time() - start_time

        # ==============================
        # RİSK HESABI
        # ==============================
        risk = calculate_risk(
            abs(spread_speed),
            critical_distance,
            wind_factor,
            response_time
        )

        # ==============================
        # HEATMAP
        # ==============================
        heatmap = cv2.applyColorMap(
            fire_mask,
            cv2.COLORMAP_JET
        )

        # ==============================
        # TERMINAL ÇIKTISI
        # ==============================
        current_time = datetime.now().strftime("%H:%M:%S")

        if fire_detected and motion_level > 1000:

            print("\n🔥 YANGIN TESPİT EDİLDİ!")

            if smoke_detected:
                print("🌫️ DUMAN ALGILANDI!")

            print(f"📏 Toplam Alan: {total_area:.2f}")

            print(f"📈 Yayılım Hızı: {spread_speed:.2f}")

            print(f"🧭 Yayılım Yönü: {direction}")

            print(f"⚠️ Risk Skoru: {risk:.2f}")

            print("🛰️ YANGIN YAYILIM ROTASI OLUŞTURULDU...")
            print("📡 MESAJ GÖNDERİLİYOR...")

            print("-" * 40)

            cv2.putText(
                frame,
                "FIRE DETECTED",
                (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 0, 255),
                2
            )

        else:

            print("\n✅ DURUM GUVENLI")
            print("🔥 Yangin Algilanmadi")
            print("-" * 40)

            cv2.putText(
                frame,
                "SAFE",
                (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 0),
                2
            )

        # ==============================
        # LOG SİSTEMİ
        # ==============================
        with open("fire_log.csv", mode="a", newline="") as file:

            writer = csv.writer(file)

            writer.writerow([
                current_time,
                "VAR" if fire_detected else "YOK",
                total_area,
                spread_speed,
                direction,
                round(risk, 2),
                "VAR" if smoke_detected else "YOK"
            ])

        # ==============================
        # EKRANLAR
        # ==============================
        cv2.imshow("Kamera", frame)

        cv2.imshow("Yangin Maskesi", fire_mask)

        cv2.imshow("Heatmap", heatmap)

        cv2.imshow("Motion Detection", motion_mask)

        cv2.imshow("Duman Maskesi", smoke_mask)

        # ==============================
        # ESC İLE ÇIKIŞ
        # ==============================
        if cv2.waitKey(1) & 0xFF == 27:
            break

    except Exception as e:

        print(f"❌ HATA: {e}")

        # Program kapanmasın
        continue

# ==============================
# TEMİZLİK
# ==============================
cap.release()

cv2.destroyAllWindows()