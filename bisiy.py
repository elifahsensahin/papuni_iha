import cv2
import numpy as np
import tensorflow as tf

interpreter = tf.lite.Interpreter(
    model_path="fire_detection_model_keras.tflite",
    num_threads=4
)
interpreter.allocate_tensors()

input_details = interpreter.get_input_details()
output_details = interpreter.get_output_details()

h = input_details[0]['shape'][1]
w = input_details[0]['shape'][2]

cap = cv2.VideoCapture(0)

while True:
    ret, frame = cap.read()

    img = cv2.resize(frame, (w, h))
    img = np.expand_dims(img, axis=0)
    img = img.astype(np.float32) / 255.0

    interpreter.set_tensor(input_details[0]['index'], img)
    interpreter.invoke()

    output = interpreter.get_tensor(output_details[0]['index'])
    prob = output[0][0]

    if prob > 0.7:
        label = "FIRE ??"
    else:
        label = "NO FIRE"

    cv2.putText(frame, label, (20,50),
                cv2.FONT_HERSHEY_SIMPLEX, 1, (0,0,255), 2)

    cv2.imshow("IHA Vision", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
