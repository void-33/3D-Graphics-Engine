import cv2
import time
import math
import numpy as np
from pynput.mouse import Controller
from pynput.keyboard import Controller as KeyboardController, Key
from mediapipe.tasks.python import vision
from mediapipe.tasks import python
from mediapipe.tasks.python.vision.core.image import Image, ImageFormat

# Create hand landmarker
model_path = 'hand_landmarker.task'  # Download from MediaPipe repo if not present
BaseOptions = python.BaseOptions
HandLandmarker = vision.HandLandmarker
HandLandmarkerOptions = vision.HandLandmarkerOptions

options = HandLandmarkerOptions(
    base_options=BaseOptions(model_asset_path=model_path),
    num_hands=2,
    min_hand_detection_confidence=0.7,
    min_hand_presence_confidence=0.7,
    min_tracking_confidence=0.7
)
hand_landmarker = HandLandmarker.create_from_options(options)

mouse = Controller()
keyboard = KeyboardController()

prev_right_index = None
prev_left_index = None
last_key_time = 0
key_cooldown = 0.01

cap = cv2.VideoCapture(0)
if not cap.isOpened():
    print("Error: Could not open webcam.")
    exit()

print("Press 'Esc' to exit.")

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break

    frame = cv2.flip(frame, 1)
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    mp_image = Image(ImageFormat.SRGB, np.asarray(rgb_frame))
    results = hand_landmarker.detect(mp_image)

    if results.hand_landmarks and results.handedness:
        left_hand_pinch = False
        right_hand_pinch = False
        right_index_pos = None
        left_index_pos = None

        for hand_landmarks, handedness in zip(results.hand_landmarks, results.handedness):
            # Draw landmarks manually using OpenCV
            for landmark in hand_landmarks:
                x = int(landmark.x * frame.shape[1])
                y = int(landmark.y * frame.shape[0])
                cv2.circle(frame, (x, y), 4, (0, 255, 0), -1)

            # FIX: Category object uses attribute access, not dict subscript
            hand_label = handedness[0].category_name  # 'Left' or 'Right'

            thumb_tip = hand_landmarks[4]
            index_tip = hand_landmarks[8]

            # Detect pinch (distance between thumb and index)
            distance = math.sqrt((thumb_tip.x - index_tip.x)**2 + (thumb_tip.y - index_tip.y)**2)

            if hand_label == "Left":
                left_hand_pinch = distance < 0.05
                left_index_pos = (index_tip.x, index_tip.y)
            elif hand_label == "Right":
                right_hand_pinch = distance < 0.05
                right_index_pos = (index_tip.x, index_tip.y)

        current_time = time.time()

        # Left hand pinch: send arrow keys based on right index finger displacement
        if left_hand_pinch and right_index_pos and current_time - last_key_time > key_cooldown:
            if prev_right_index is not None:
                dx = right_index_pos[0] - prev_right_index[0]
                dy = right_index_pos[1] - prev_right_index[1]

                threshold = 0.02
                if abs(dx) > threshold or abs(dy) > threshold:
                    if abs(dx) > abs(dy):
                        if dx > 0:
                            keyboard.press(Key.right)
                            keyboard.release(Key.right)
                            print("Arrow Right")
                        else:
                            keyboard.press(Key.left)
                            keyboard.release(Key.left)
                            print("Arrow Left")
                    else:
                        if dy > 0:
                            keyboard.press(Key.down)
                            keyboard.release(Key.down)
                            print("Arrow Down")
                        else:
                            keyboard.press(Key.up)
                            keyboard.release(Key.up)
                            print("Arrow Up")

                    last_key_time = current_time

            prev_right_index = right_index_pos
        elif not left_hand_pinch:
            prev_right_index = None

        # Right hand pinch: send h/j/k/l keys based on left index finger displacement
        if right_hand_pinch and left_index_pos and current_time - last_key_time > key_cooldown:
            if prev_left_index is not None:
                dx = left_index_pos[0] - prev_left_index[0]
                dy = left_index_pos[1] - prev_left_index[1]

                threshold = 0.02
                if abs(dx) > threshold or abs(dy) > threshold:
                    if abs(dx) > abs(dy):
                        if dx > 0:
                            keyboard.press('l')
                            keyboard.release('l')
                            print("Key: l (right)")
                        else:
                            keyboard.press('h')
                            keyboard.release('h')
                            print("Key: h (left)")
                    else:
                        if dy > 0:
                            keyboard.press('j')
                            keyboard.release('j')
                            print("Key: j (down)")
                        else:
                            keyboard.press('k')
                            keyboard.release('k')
                            print("Key: k (up)")

                    last_key_time = current_time

            prev_left_index = left_index_pos
        elif not right_hand_pinch:
            prev_left_index = None

    cv2.imshow("Hand Gesture Control", frame)
    if cv2.waitKey(1) & 0xFF == 27:
        break

cap.release()
cv2.destroyAllWindows()