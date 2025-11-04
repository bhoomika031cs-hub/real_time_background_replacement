import cv2
import mediapipe as mp
import numpy as np
import os
from datetime import datetime

# ---------------------------
# Initialize Mediapipe Segmentation
# ---------------------------
mp_selfie_segmentation = mp.solutions.selfie_segmentation
segmentation = mp_selfie_segmentation.SelfieSegmentation(model_selection=1)

# ---------------------------
# Load image backgrounds
# ---------------------------
bg_folder = "backgrounds"
bg_labels = ["BG_NATURE", "BG_SUNSET", "BG_FOREST", "BG_ROOM", "BG_JAIL", "BG_DESERT"]

image_files = [f for f in os.listdir(bg_folder) if f.endswith(".jpg")][:len(bg_labels)]
if not image_files:
    raise FileNotFoundError("No .jpg images found in 'backgrounds' folder!")
image_bgs = [cv2.imread(os.path.join(bg_folder, f)) for f in image_files]
image_index = 0  # current image background

# ---------------------------
# Webcam setup
# ---------------------------
cap = cv2.VideoCapture(0)
if not cap.isOpened():
    raise RuntimeError("❌ COULD NOT ACCESS WEBCAM. PLEASE CHECK YOUR CAMERA CONNECTION.")

# ---------------------------
# Display settings
# ---------------------------
font = cv2.FONT_HERSHEY_COMPLEX  # Times New Roman style
font_color = (0, 0, 0)
font_scale = 0.7
thickness = 2

clicked_button = None
thumb_regions = []
button_regions = {}
status_message = ""
message_timer = 0

# ---------------------------
# Mouse control
# ---------------------------
def mouse_click(event, x, y, flags, param):
    global image_index, clicked_button
    if event == cv2.EVENT_LBUTTONDOWN:
        # Thumbnail clicks
        for i, (x1, y1, x2, y2) in enumerate(thumb_regions):
            if x1 <= x <= x2 and y1 <= y <= y2:
                image_index = i
                print(f"🖼️ SWITCHED TO {bg_labels[i]}")
                return
        # Button clicks
        for name, (x1, y1, x2, y2) in button_regions.items():
            if x1 <= x <= x2 and y1 <= y <= y2:
                clicked_button = name

cv2.namedWindow("REAL-TIME BACKGROUND REPLACEMENT", cv2.WINDOW_NORMAL)
cv2.setMouseCallback("REAL-TIME BACKGROUND REPLACEMENT", mouse_click)

# ---------------------------
# Rounded rectangle helper
# ---------------------------
def draw_rounded_rect(img, pt1, pt2, color, radius=10, thickness=-1):
    x1, y1 = pt1
    x2, y2 = pt2
    # Draw filled rectangle
    cv2.rectangle(img, (x1 + radius, y1), (x2 - radius, y2), color, thickness)
    cv2.rectangle(img, (x1, y1 + radius), (x2, y2 - radius), color, thickness)
    # Draw four circles for corners
    cv2.circle(img, (x1 + radius, y1 + radius), radius, color, thickness)
    cv2.circle(img, (x2 - radius, y1 + radius), radius, color, thickness)
    cv2.circle(img, (x1 + radius, y2 - radius), radius, color, thickness)
    cv2.circle(img, (x2 - radius, y2 - radius), radius, color, thickness)

# ---------------------------
# Main Loop
# ---------------------------
while True:
    ret, frame = cap.read()
    if not ret:
        break

    frame = cv2.flip(frame, 1)
    h, w, _ = frame.shape
    small_w, small_h = 320, 240  # smaller video display

    # Get background image
    bg = cv2.resize(image_bgs[image_index], (w, h))

    # Segment person
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    result = segmentation.process(rgb_frame)
    mask = result.segmentation_mask
    condition = np.stack((mask,) * 3, axis=-1) > 0.5
    replaced_frame = np.where(condition, frame, bg)

    # Resize for display
    frame_small = cv2.resize(frame, (small_w, small_h))
    replaced_small = cv2.resize(replaced_frame, (small_w, small_h))

    # ---------------------------
    # Create white canvas
    # ---------------------------
    canvas_h = 650
    canvas_w = 1100
    canvas = np.ones((canvas_h, canvas_w, 3), dtype=np.uint8) * 255

    # ---------------------------
    # Heading
    # ---------------------------
    heading = "REAL-TIME BACKGROUND REPLACEMENT"
    (text_w, text_h), _ = cv2.getTextSize(heading, font, 1.0, 2)
    text_x = (canvas_w - text_w) // 2
    cv2.putText(canvas, heading, (text_x, 50), font, 1.0, (0, 0, 150), 2, cv2.LINE_AA)

    # ---------------------------
    # Place Videos (with spacing)
    # ---------------------------
    x1, y1 = 160, 100
    x2 = x1 + small_w + 100  # gap between videos
    y2 = y1
    canvas[y1:y1+small_h, x1:x1+small_w] = frame_small
    canvas[y2:y2+small_h, x2:x2+small_w] = replaced_small

    # Labels in bold
    cv2.putText(canvas, "ORIGINAL", (x1 + 80, y1 + small_h + 25), font, 0.8, font_color, 2)
    cv2.putText(canvas, "REPLACED", (x2 + 80, y2 + small_h + 25), font, 0.8, font_color, 2)

    # ---------------------------
    # Thumbnails (spaced apart)
    # ---------------------------
    thumb_regions = []
    thumb_size = 80
    thumb_y = 400
    thumb_gap = 50  # spacing
    x_offset = 70

    for i, bg_img in enumerate(image_bgs):
        thumb = cv2.resize(bg_img, (thumb_size, thumb_size))
        x1_t = x_offset + i * (thumb_size + thumb_gap)
        y1_t = thumb_y
        x2_t = x1_t + thumb_size
        y2_t = y1_t + thumb_size
        thumb_regions.append((x1_t, y1_t, x2_t, y2_t))
        canvas[y1_t:y2_t, x1_t:x2_t] = thumb
        if i == image_index:
            cv2.rectangle(canvas, (x1_t-2, y1_t-2), (x2_t+2, y2_t+2), (0, 255, 0), 2)
        cv2.putText(canvas, bg_labels[i], (x1_t-10, y2_t + 25), font, 0.6, (0, 0, 0), 1)

    # ---------------------------
    # Buttons (CAPTURE + SAVE) below thumbnails
    # ---------------------------
    button_regions = {}
    btn_y, btn_h, btn_w, btn_gap = 560, 50, 140, 50
    btn_x1 = 350
    buttons = [("CAPTURE", (50, 200, 255)), ("SAVE", (50, 255, 100))]

    for i, (name, color) in enumerate(buttons):
        x1_b = btn_x1 + i * (btn_w + btn_gap)
        y1_b = btn_y
        x2_b = x1_b + btn_w
        y2_b = y1_b + btn_h
        draw_rounded_rect(canvas, (x1_b, y1_b), (x2_b, y2_b), color, radius=15)
        cv2.putText(canvas, name, (x1_b + 20, y1_b + 32), font, 0.7, (0, 0, 0), 2)
        button_regions[name] = (x1_b, y1_b, x2_b, y2_b)

    # ---------------------------
    # Handle Button Clicks
    # ---------------------------
    if clicked_button == "CAPTURE":
        status_message = " PICTURE CAPTURED"
        message_timer = 50
        clicked_button = None

    elif clicked_button == "SAVE":
        os.makedirs("captures", exist_ok=True)
        filename = f"CAPTURE_{datetime.now().strftime('%Y%m%d_%H%M%S')}.JPG"
        save_path = os.path.join("captures", filename)
        cv2.imwrite(save_path, replaced_frame)
        print(f"PICTURE SAVED TO {save_path}")
        status_message = " PICTURE SAVED"
        message_timer = 50
        clicked_button = None

    # ---------------------------
    # Display Temporary Message
    # ---------------------------
    if message_timer > 0:
        cv2.putText(canvas, status_message, (360, 90), font, 0.9, (0, 128, 0), 2)
        message_timer -= 1

    # ---------------------------
    # Show Final UI
    # ---------------------------
    cv2.imshow("REAL-TIME BACKGROUND REPLACEMENT", canvas)
    key = cv2.waitKey(1) & 0xFF
    if key == ord('q'):
        break

# Cleanup
cap.release()
cv2.destroyAllWindows()
