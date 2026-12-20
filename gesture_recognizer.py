import cv2
import numpy as np
import math

try:
    import mediapipe as mp
    MEDIAPIPE_AVAILABLE = True
except ImportError:
    MEDIAPIPE_AVAILABLE = False


class GestureRecognizer:
    def __init__(self, use_mediapipe=True):
        self.use_mediapipe = use_mediapipe and MEDIAPIPE_AVAILABLE
        
        if self.use_mediapipe:
            self.mp_hands = mp.solutions.hands
            self.hands = self.mp_hands.Hands(
                static_image_mode=False,
                max_num_hands=1,
                min_detection_confidence=0.75,
                min_tracking_confidence=0.75
            )
            self.mp_draw = mp.solutions.drawing_utils
            self.tip_ids = [4, 8, 12, 16, 20] # الإبهام، السبابة، الوسطى، البنصر، الخنصر

    def process_frame(self, frame):
        """
        تحليل الإطار وإرجاع:
        (الإطار المرسوم عليه، اسم الإيماءة، إحداثيات X للسبابة، إحداثيات Y للسبابة)
        """
        if self.use_mediapipe:
            return self._process_mediapipe(frame)
        else:
            return self._process_opencv_fallback(frame)

    def _process_mediapipe(self, frame):
        h, w, _ = frame.shape
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb_frame)

        gesture = "NONE"
        index_x, index_y = None, None

        if results.multi_hand_landmarks:
            hand_landmarks = results.multi_hand_landmarks[0]
            self.mp_draw.draw_landmarks(frame, hand_landmarks, self.mp_hands.HAND_CONNECTIONS)

            lm_list = []
            x_coords, y_coords = [], []

            for id, lm in enumerate(hand_landmarks.landmark):
                cx, cy = int(lm.x * w), int(lm.y * h)
                lm_list.append((id, cx, cy))
                x_coords.append(cx)
                y_coords.append(cy)

            # رسم مربع محيط باليد (Bounding Box)
            xmin, xmax = min(x_coords), max(x_coords)
            ymin, ymax = min(y_coords), max(y_coords)
            cv2.rectangle(frame, (xmin - 20, ymin - 20), (xmax + 20, ymax + 20), (0, 255, 0), 2)

            # معرفة الأصابع المرفوعة
            fingers = self._count_fingers(lm_list)
            total_fingers = fingers.count(1)

            # إحداثيات طرف السبابة (النقطة 8)
            index_x, index_y = lm_list[8][1], lm_list[8][2]

            # حساب المسافة بين الإبهام (4) والسبابة (8) للنقر بالضم (Pinch)
            thumb_x, thumb_y = lm_list[4][1], lm_list[4][2]
            pinch_distance = math.hypot(index_x - thumb_x, index_y - thumb_y)

            # --- تحديد الإيماءات ---
            # 1. إيماءة الإيقاف/التشغيل المؤقت (كف مفتوح بالكامل - 5 أصابع)
            if total_fingers == 5:
                gesture = "PAUSE_TOGGLE"

            # 2. النقر الأيسر (إغلاق القبضة 0 أصابع أو ضم الإبهام والسبابة)
            elif total_fingers == 0 or (fingers[1] == 1 and pinch_distance < 30):
                gesture = "LEFT_CLICK"
                cv2.circle(frame, (index_x, index_y), 12, (0, 0, 255), cv2.FILLED)

            # 3. تحريك الماوس (رفع السبابة فقط)
            elif fingers[1] == 1 and total_fingers == 1:
                gesture = "MOVE"
                cv2.circle(frame, (index_x, index_y), 10, (255, 0, 255), cv2.FILLED)

            # 4. وضع التمرير (رفع السبابة والوسطى معاً - علامة النصر)
            elif fingers[1] == 1 and fingers[2] == 1 and total_fingers == 2:
                gesture = "SCROLL"
                cv2.circle(frame, (index_x, index_y), 10, (255, 255, 0), cv2.FILLED)

            # 5. النقر الأيمن (رفع 3 أصابع: السبابة والوسطى والبنصر)
            elif fingers[1] == 1 and fingers[2] == 1 and fingers[3] == 1 and total_fingers == 3:
                gesture = "RIGHT_CLICK"

        return frame, gesture, index_x, index_y

    def _count_fingers(self, lm_list):
        fingers = []
        # الإبهام (مقارنة المحور الأفقي X)
        if lm_list[self.tip_ids[0]][1] < lm_list[self.tip_ids[0] - 1][1]:
            fingers.append(1)
        else:
            fingers.append(0)

        # باقي الأصابع الأربعة (مقارنة المحور الرأسي Y)
        for id in range(1, 5):
            if lm_list[self.tip_ids[id]][2] < lm_list[self.tip_ids[id] - 2][2]:
                fingers.append(1)
            else:
                fingers.append(0)
        return fingers

    def _process_opencv_fallback(self, frame):
        """
        الوضع البديل (OpenCV Pure): يعتمد على اكتشاف لون البشرة ومحيط اليد (Contours)
        """
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        lower_skin = np.array([0, 20, 70], dtype=np.uint8)
        upper_skin = np.array([20, 255, 255], dtype=np.uint8)

        mask = cv2.inRange(hsv, lower_skin, upper_skin)
        mask = cv2.GaussianBlur(mask, (5, 5), 0)

        contours, _ = cv2.findContours(mask, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
        gesture = "NONE"
        cx, cy = None, None

        if contours:
            max_contour = max(contours, key=cv2.contourArea)
            if cv2.contourArea(max_contour) > 5000:
                x, y, w, h = cv2.boundingRect(max_contour)
                cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 255), 2)
                
                # أعلى نقطة في محيط اليد تمثل طرف الإصبع
                topmost = tuple(max_contour[max_contour[:, :, 1].argmin()][0])
                cx, cy = topmost[0], topmost[1]
                cv2.circle(frame, (cx, cy), 10, (0, 0, 255), -1)

                # حساب نسبة الطول إلى العرض لتقدير قبضة اليد أو الإصبع الممدود
                aspect_ratio = float(h) / w
                if aspect_ratio < 1.1:
                    gesture = "LEFT_CLICK" # قبضة مغلقة
                else:
                    gesture = "MOVE"       # يد/إصبع ممدود

        return frame, gesture, cx, cy