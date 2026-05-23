import cv2
from hand_tracking import hands, mp_draw, mp_hands
import gestures

cap = None
camera_on = False

def start():
    global cap, camera_on
    cap = cv2.VideoCapture(0)
    camera_on = True

def stop():
    global cap, camera_on
    camera_on = False
    if cap:
        cap.release()

def get_frame():
    if not camera_on:
        return None, "None"

    ret, frame = cap.read()
    if not ret:
        return None, "None"

    frame = cv2.flip(frame, 1)
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = hands.process(rgb)
    curr_gesture = "None"

    hands_list = []
    if results.multi_hand_landmarks:
        for lm, info in zip(results.multi_hand_landmarks,
                            results.multi_handedness):
            label = info.classification[0].label
            hands_list.append({'lm': lm.landmark, 'label': label})
            mp_draw.draw_landmarks(frame, lm, mp_hands.HAND_CONNECTIONS)

        if hands_list:
            curr_gesture = gestures.handle_all_gestures(frame, hands_list)

    return frame, curr_gesture
