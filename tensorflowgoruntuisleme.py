# =========================================================
# PAPUNI FIRE TRACKING V1
# Raspberry Pi 5 Optimized - Live Fire Detection + Tracking
# Features:
# + TFLite Fire Detection
# + Fire Area Bounding Box
# + Fire Center Calculation
# + Spread Direction Arrow
# + Risk Score
# + FPS Display
# + Raspberry Pi optimized threading logic (lightweight)
# =========================================================

import cv2
import numpy as np
import tensorflow as tf
import time
from collections import deque

# =========================================================
# MODEL LOAD
# =========================================================
MODEL_PATH = "fire_detection_model_keras.tflite"

interpreter = tf.lite.Interpreter(
    model_path=MODEL_PATH,
    num_threads=4  # Raspberry Pi 5 optimization
)

interpreter.allocate_tensors()

input_details = interpreter.get_input_details()
output_details = interpreter.get_output_details()

input_h = input_details[0]['shape'][1]
input_w = input_details[0]['shape'][2]

# =========================================================
# SETTINGS
# =========================================================
FIRE_THRESHOLD = 0.70
MIN_FIRE_AREA = 500
FRAME_HISTORY = 10

# Fire center tracking history
fire_centers = deque(maxlen=FRAME_HISTORY)

# FPS
prev_time = time.time()

# =========================================================
# CAMERA
# =========================================================
cap = cv2.VideoCapture(0)

# Raspberry Pi camera optimization
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

# =========================================================
# FUNCTIONS
# =========================================================

def preprocess_frame(frame):
    """
    Resize and normalize frame for TFLite model
    """
    img = cv2.resize(frame, (input_w, input_h))
    img = np.expand_dims(img, axis=0)
    img = img.astype(np.float32) / 255.0
    return img


def run_inference(frame):
    """
    Run fire classification model
    """
    input_data = preprocess_frame(frame)

    interpreter.set_tensor(input_details[0]['index'], input_data)
    interpreter.invoke()

    output = interpreter.get_tensor(output_details[0]['index'])

    # Handles both sigmoid and softmax outputs
    if len(output[0]) == 1:
        fire_prob = float(output[0][0])
    else:
        fire_prob = float(output[0][1])

    return fire_prob


def detect_fire_region(frame):
    """
    Detect probable fire-colored regions using HSV mask
    Helps localize fire after AI says FIRE
    """
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

    # Fire-like color range (orange/red/yellow)
    lower1 = np.array([0, 120, 150])
    upper1 = np.array([20, 255, 255])

    lower2 = np.array([20, 80, 180])
    upper2 = np.array([35, 255, 255])

    mask1 = cv2.inRange(hsv, lower1, upper1)
    mask2 = cv2.inRange(hsv, lower2, upper2)

    mask = cv2.bitwise_or(mask1, mask2)

    # Noise reduction
    kernel = np.ones((5, 5), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    mask = cv2.GaussianBlur(mask, (5, 5), 0)

    contours, _ = cv2.findContours(
        mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
    )

    if not contours:
        return None, None

    largest = max(contours, key=cv2.contourArea)

    if cv2.contourArea(largest) < MIN_FIRE_AREA:
        return None, None

    x, y, w, h = cv2.boundingRect(largest)

    cx = x + w // 2
    cy = y + h // 2

    return (x, y, w, h), (cx, cy)


def calculate_spread_direction():
    """
    Calculate spread vector using previous fire centers
    """
    if len(fire_centers) < 2:
        return None

    start = fire_centers[0]
    end = fire_centers[-1]

    dx = end[0] - start[0]
    dy = end[1] - start[1]

    return dx, dy


def get_direction_label(dx, dy):
    """
    Convert vector into direction label
    """
    if abs(dx) < 5 and abs(dy) < 5:
        return "STABLE"

    horizontal = ""
    vertical = ""

    if dx > 5:
        horizontal = "EAST"
    elif dx < -5:
        horizontal = "WEST"

    if dy > 5:
        vertical = "SOUTH"
    elif dy < -5:
        vertical = "NORTH"

    return f"{vertical}-{horizontal}".strip("-")


def calculate_risk_score(prob, area, spread):
    """
    Simple dynamic risk score
    """
    prob_factor = prob * 50
    area_factor = min(area / 100, 30)

    spread_factor = 0
    if spread:
        dx, dy = spread
        spread_speed = np.sqrt(dx**2 + dy**2)
        spread_factor = min(spread_speed * 2, 20)

    risk = prob_factor + area_factor + spread_factor

    if risk > 80:
        level = "CRITICAL"
    elif risk > 55:
        level = "HIGH"
    elif risk > 30:
        level = "MEDIUM"
    else:
        level = "LOW"

    return int(risk), level


# =========================================================
# MAIN LOOP
# =========================================================
while True:
    ret, frame = cap.read()

    if not ret:
        print("Camera error!")
        break

    display_frame = frame.copy()

    # =====================================================
    # AI FIRE DETECTION
    # =====================================================
    fire_prob = run_inference(frame)

    label = "NO FIRE"
    color = (0, 255, 0)

    if fire_prob > FIRE_THRESHOLD:

        bbox, center = detect_fire_region(frame)

        if bbox is not None:

            x, y, w, h = bbox
            cx, cy = center

            # Save center history
            fire_centers.append(center)

            # Bounding box
            cv2.rectangle(
                display_frame,
                (x, y),
                (x + w, y + h),
                (0, 0, 255),
                2
            )

            # Center point
            cv2.circle(display_frame, (cx, cy), 5, (255, 0, 0), -1)

            # Spread direction
            spread = calculate_spread_direction()

            direction = "ANALYZING..."

            if spread:
                dx, dy = spread

                arrow_end = (cx + dx * 3, cy + dy * 3)

                cv2.arrowedLine(
                    display_frame,
                    (cx, cy),
                    arrow_end,
                    (255, 255, 0),
                    3
                )

                direction = get_direction_label(dx, dy)

            # Risk score
            fire_area = w * h
            risk_score, risk_level = calculate_risk_score(
                fire_prob,
                fire_area,
                spread
            )

            label = f"FIRE DETECTED"
            color = (0, 0, 255)

            # Info panel
            cv2.putText(
                display_frame,
                f"Direction: {direction}",
                (20, 90),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 255, 0),
                2
            )

            cv2.putText(
                display_frame,
                f"Risk: {risk_score} ({risk_level})",
                (20, 130),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 165, 255),
                2
            )

            cv2.putText(
                display_frame,
                f"Center: ({cx},{cy})",
                (20, 170),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 0, 0),
                2
            )

    # =====================================================
    # MAIN LABEL
    # =====================================================
    cv2.putText(
        display_frame,
        f"{label} | Confidence: {fire_prob:.2f}",
        (20, 50),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.8,
        color,
        2
    )

    # =====================================================
    # FPS
    # =====================================================
    current_time = time.time()
    fps = 1 / (current_time - prev_time)
    prev_time = current_time

    cv2.putText(
        display_frame,
        f"FPS: {int(fps)}",
        (500, 30),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (255, 255, 255),
        2
    )

    # =====================================================
    # SHOW
    # =====================================================
    cv2.imshow("PAPUNI FIRE TRACKING V1", display_frame)

    # Exit
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

# =========================================================
# CLEANUP
# =========================================================
cap.release()
cv2.destroyAllWindows()