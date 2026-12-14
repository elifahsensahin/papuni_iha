import cv2
import numpy as np
import tensorflow as tf

# MODEL
interpreter = tf.lite.Interpreter(model_path="fire_detection_model_keras.tflite")
interpreter.allocate_tensors()

input_details = interpreter.get_input_details()
output_details = interpreter.get_output_details()

h = input_details[0]['shape'][1]
w = input_details[0]['shape'][2]

cap = cv2.VideoCapture(0)

while True:
    ret, frame = cap.read()
    if not ret:
        break

    # --- MODEL TAHMİN ---
    img = cv2.resize(frame, (w, h))
    img = np.expand_dims(img, axis=0).astype(np.float32) / 255.0

    interpreter.set_tensor(input_details[0]['index'], img)
    interpreter.invoke()

    prob = float(interpreter.get_tensor(output_details[0]['index'])[0][0])

    # --- FIRE MASK (basit renk tabanlı) ---
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

    lower_fire = np.array([0, 100, 100])
    upper_fire = np.array([35, 255, 255])

    mask = cv2.inRange(hsv, lower_fire, upper_fire)

    # --- ALEV MERKEZİ ---
    moments = cv2.moments(mask)

    if moments["m00"] > 0:
        cx = int(moments["m10"] / moments["m00"])
        cy = int(moments["m01"] / moments["m00"])

        # --- YAYILMA YÖNÜ (basit gradient) ---
        gx = cv2.Sobel(mask, cv2.CV_64F, 1, 0, ksize=5)
        gy = cv2.Sobel(mask, cv2.CV_64F, 0, 1, ksize=5)

        direction_x = int(np.mean(gx))
        direction_y = int(np.mean(gy))

        # oku çiz
        cv2.arrowedLine(
            frame,
            (cx, cy),
            (cx + direction_x*2, cy + direction_y*2),
            (0, 0, 255),
            3
        )

        cv2.circle(frame, (cx, cy), 5, (255, 0, 0), -1)

    # --- LABEL ---
    if prob > 0.5:
        text = f"FIRE {prob:.2f}"
        color = (0, 0, 255)
    else:
        text = f"NO FIRE {prob:.2f}"
        color = (0, 255, 0)

    cv2.putText(frame, text, (20,50),
                cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)

    cv2.imshow("Fire Spread Estimation", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()