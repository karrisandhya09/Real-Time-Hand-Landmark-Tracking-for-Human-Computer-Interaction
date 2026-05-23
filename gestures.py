import pyautogui
import math
import numpy as np
import os
import screen_brightness_control as sbc
import config
import time

# State tracking
prev_mute_state = False
last_mute_time = 0
last_click_time = 0
hand_history = []  # Store (time, x) for swipe detection
is_clicking = False # Track if hand is currently in click gesture

# Stabilization
gesture_buffer = []  # Store last 3 gestures for responsiveness
STABILITY_THRESHOLD = 3

def get_finger_states(lm):
    # Wrist is landmark 0
    wrist = lm[0]
    
    # Hand size estimate: distance from wrist(0) to middle finger base(9)
    hand_size = distance(lm[0], lm[9])
    if hand_size < 0.02: hand_size = 0.1 # Fallback
    
    # Loosened thumb check: Distance between tip(4) and index base(5)
    thumb_extended = distance(lm[4], lm[5]) > hand_size * 0.45
    
    # Finger checks using distance ratios relative to hand size
    # Reduced multiplier from 1.12 to 1.05 for better responsiveness on control hand
    index_up = distance(lm[8], lm[0]) > distance(lm[6], lm[0]) * 1.05
    middle_up = distance(lm[12], lm[0]) > distance(lm[10], lm[0]) * 1.05
    ring_up = distance(lm[16], lm[0]) > distance(lm[14], lm[0]) * 1.05
    pinky_up = distance(lm[20], lm[0]) > distance(lm[18], lm[0]) * 1.12
    
    return [thumb_extended, index_up, middle_up, ring_up, pinky_up]

def distance(p1, p2):
    return math.hypot(p1.x - p2.x, p1.y - p2.y)

def handle_all_gestures(frame, hands_list):
    global prev_mute_state, last_mute_time, last_click_time, hand_history, gesture_buffer, is_clicking
    h, w, _ = frame.shape
    raw_gesture = "None"
    
    hands_list.sort(key=lambda x: x['label'])
    
    # 1. Swipe (Global Priority)
    if len(hands_list) > 0:
        # Use the first hand for swipe detection
        center_x = hands_list[0]['lm'][9].x
        now = time.time()
        hand_history.append((now, center_x))
        if len(hand_history) > 10: hand_history.pop(0)
        
        if len(hand_history) >= 2:
            dt = hand_history[-1][0] - hand_history[0][0]
            dx = hand_history[-1][1] - hand_history[0][1]
            
            # A swipe is defined by a rapid horizontal displacement
            if dt < 0.3 and abs(dx) > 0.15:
                gesture_buffer = [] 
                if dx > 0: 
                    pyautogui.press('right')
                    return "➡️ Swipe Right"
                else: 
                    pyautogui.press('left')
                    return "⬅️ Swipe Left"

    # 2. (Removed Two-Hand Screenshot)

    # 3. Main Gesture Processor
    for hand in hands_list:
        lm = hand['lm']
        label = hand['label']
        f = get_finger_states(lm)
        
        # Priority Dispatch for Media Hand
        if label == config.media_hand:
            if f[4] and not any(f[1:4]): # Pinky up
                if f[0]: raw_gesture = "🔆 Brightness Control"
                else: raw_gesture = "🔇 Mute Toggle"
                break
            if f[1] and not any(f[2:]): # Index up
                if f[0]: raw_gesture = "🔊 Volume Control"
                break

        # Priority Dispatch for Control Hand
        elif label == config.control_hand:
            # Dedicated Double Click: Index + Middle + Ring UP (Thumb must be down)
            if not f[0] and f[1] and f[2] and f[3]:
                raw_gesture = "🖱 Double Click"
                break
            # Single Click: Thumb + Index
            elif f[0] and f[1] and not any(f[2:]):
                raw_gesture = "🖱 Click"
                break
            # Right Click: Index + Middle (Thumb down)
            elif f[1] and f[2] and not any(f[3:]) and not f[0]:
                raw_gesture = "🖱 Right Click"
                break
            # Move: Only Index
            elif f == [False, True, False, False, False]:
                raw_gesture = "🖱 Move"
                break
            elif f[2] and not any([f[0], f[1], f[3], f[4]]):
                raw_gesture = "📜 Scroll Up"
                break
            elif f[3] and f[4] and not any(f[0:3]):
                raw_gesture = "📜 Scroll Down"
                break

        # Zoom (Global)
        if f == [False, True, False, False, True]: raw_gesture = "🔍 Zoom In"; break
        if f == [False, True, True, False, True]: raw_gesture = "🔍 Zoom Out"; break

        # Fist for Screenshot (Global)
        if f == [False, False, False, False, False]: raw_gesture = "📸 Screenshot"; break

    # 4. Stabilization & Execution
    gesture_buffer.append(raw_gesture)
    if len(gesture_buffer) > STABILITY_THRESHOLD: gesture_buffer.pop(0)
    
    if len(gesture_buffer) == STABILITY_THRESHOLD and len(set(gesture_buffer)) == 1:
        stable = gesture_buffer[0]
        
        # One-Shot Global Actions
        if stable == "📸 Screenshot":
            # Avoid rapid multiple screenshots
            now = time.time()
            if not hasattr(handle_all_gestures, "last_screenshot_time"):
                handle_all_gestures.last_screenshot_time = 0
            if now - handle_all_gestures.last_screenshot_time > 2.0:
                # Use absolute path to ensure it works regardless of CWD
                base_dir = os.path.dirname(os.path.abspath(__file__))
                name = os.path.join(base_dir, f"screenshot_{int(now)}.png")
                pyautogui.screenshot(name)
                handle_all_gestures.last_screenshot_time = now
                gesture_buffer = [] # Reset to prevent immediate re-trigger
                return stable

        if stable == "🔇 Mute Toggle":
            now = time.time()
            if now - last_mute_time > 1.5:
                pyautogui.press("volumemute")
                last_mute_time = now
        elif stable == "🔍 Zoom In":
            pyautogui.hotkey('ctrl', '+')
            gesture_buffer = []
        elif stable == "🔍 Zoom Out":
            pyautogui.hotkey('ctrl', '-')
            gesture_buffer = []
        elif stable == "🖱 Right Click":
            # Check distance for right click touch
            lm_ctrl = next((h['lm'] for h in hands_list if h['label'] == config.control_hand), None)
            if lm_ctrl and distance(lm_ctrl[8], lm_ctrl[12]) < 0.06:
                pyautogui.rightClick()
                gesture_buffer = []

        # Hand Specific Actions
        for hand in hands_list:
            lm = hand['lm']
            label = hand['label']
            if label == config.media_hand:
                if stable == "🔊 Volume Control":
                    d = distance(lm[4], lm[8])
                    if d > 0.12: pyautogui.press("volumeup")
                    elif d < 0.06: pyautogui.press("volumedown")
                elif stable == "🔆 Brightness Control":
                    try:
                        d = distance(lm[4], lm[20])
                        val = int(np.interp(d, [0.03, 0.25], [10, 100]))
                        sbc.set_brightness(val)
                    except: pass
            
            elif label == config.control_hand:
                if stable == "🖱 Move":
                    pyautogui.moveTo(int(lm[8].x * pyautogui.size().width), 
                                     int(lm[8].y * pyautogui.size().height), duration=0)
                elif stable == "🖱 Click":
                    if not is_clicking and distance(lm[4], lm[8]) < 0.06:
                        pyautogui.click()
                        is_clicking = True
                elif stable == "🖱 Double Click":
                    if not is_clicking and distance(lm[8], lm[12]) < 0.08:
                        pyautogui.doubleClick()
                        is_clicking = True
                elif stable == "📜 Scroll Up":
                    pyautogui.scroll(60)
                elif stable == "📜 Scroll Down":
                    pyautogui.scroll(-60)

        # Handle Click Toggling
        if stable != "🖱 Click" and stable != "🖱 Double Click":
            is_clicking = False

        return stable

    # General Reset for Click Lock
    if "🖱 Click" not in gesture_buffer and "🖱 Double Click" not in gesture_buffer:
        is_clicking = False

    return "None"
