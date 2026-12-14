import cv2
import numpy as np
import time

# Kamera başlat
cap = cv2.VideoCapture(0)

prev_area = 0
start_time = time.time()

def calculate_risk(speed, distance, wind, response_time):
    return (speed * distance * wind) / max(response_time, 0.1)

while True:
    ret, frame = cap.read()
    if not ret:
        break

    # Görüntüyü küçült (performans için)
    frame = cv2.resize(frame, (320, 240))

    # HSV'ye çevir
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

    # Ateş rengi maskesi (turuncu-kırmızı)
    lower_fire = np.array([0, 120, 200])
    upper_fire = np.array([35, 255, 255])
    mask = cv2.inRange(hsv, lower_fire, upper_fire)

    # Gürültü azalt
    mask = cv2.GaussianBlur(mask, (5,5), 0)

    # Kontur bul
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    fire_detected = False
    total_area = 0

    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area > 300:
            fire_detected = True
            total_area += area
            x,y,w,h = cv2.boundingRect(cnt)
            cv2.rectangle(frame,(x,y),(x+w,y+h),(0,0,255),2)

    # Yayılım hızı (alan değişimi)
    spread_speed = total_area - prev_area
    prev_area = total_area

    # Basit yön hesabı (kütle merkezi)
    direction = "STABLE"
    if spread_speed > 100:
        direction = "EXPANDING"
    elif spread_speed < -100:
        direction = "SHRINKING"

    # Rastgele rüzgar simülasyonu (istersen sensörden bağlarız)
    wind_factor = np.random.uniform(0.8, 1.5)

    # Kritik alan mesafesi (örnek sabit)
    critical_distance = 5

    # Müdahale süresi
    response_time = time.time() - start_time

    # Risk hesapla
    risk = calculate_risk(abs(spread_speed), critical_distance, wind_factor, response_time)

    # TERMINAL ÇIKTISI
    if fire_detected:
        print("🔥 YANGIN TESPİT EDİLDİ!")
        print(f"Yayılım Hızı: {spread_speed:.2f}")
        print(f"Yön: {direction}")
        print(f"Risk Skoru: {risk:.2f}")
        print("-"*30)

    # Ekran (isteğe bağlı)
    cv2.imshow("Frame", frame)
    cv2.imshow("Mask", mask)

    if cv2.waitKey(1) & 0xFF == 27:
        break

cap.release()
cv2.destroyAllWindows()