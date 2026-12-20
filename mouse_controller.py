import pyautogui
import numpy as np
import time

# تعطيل ميزة الفشل الآمن عند الزوايا لتجنب توقف البرنامج فجأة
pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0 # إزالة التأخير الافتراضي لـ PyAutoGUI لزيادة السلاسة

class MouseController:
    def __init__(self, cam_width=640, cam_height=480, smoothening=6):
        self.screen_w, self.screen_h = pyautogui.size()
        self.cam_w = cam_width
        self.cam_h = cam_height
        
        # هامش الحركة داخل إطار الكاميرا (لتسهيل الوصول لزوايا الشاشة)
        self.frame_margin = 100
        
        # معامل التنعيم (كلما زاد الرقم زادت السلاسة وقلت السرعة)
        self.smoothening = smoothening
        self.prev_x, self.prev_y = 0, 0
        self.curr_x, self.curr_y = 0, 0

        # متغيرات التمرير والنقر
        self.prev_scroll_y = None
        self.last_click_time = 0
        self.last_pause_toggle_time = 0
        self.click_cooldown = 0.6      # ثانية بين كل نقرة وأخرى
        self.pause_cooldown = 1.5      # ثانية بين كل تبديل لحالة الإيقاف
        self.is_paused = False

    def execute_gesture(self, gesture, x, y):
        current_time = time.time()

        # 1. التحقق من إيماءة الإيقاف/التشغيل المؤقت (كف مفتوح)
        if gesture == "PAUSE_TOGGLE":
            if current_time - self.last_pause_toggle_time > self.pause_cooldown:
                self.is_paused = not self.is_paused
                self.last_pause_toggle_time = current_time
            return "PAUSED" if self.is_paused else "ACTIVE (Resumed)"

        # إذا كان النظام في وضع الإيقاف المؤقت، تجاهل باقي الإيماءات
        if self.is_paused:
            return "PAUSED"

        if x is None or y is None:
            self.prev_scroll_y = None
            return "NO HAND"

        # 2. تحريك الماوس (Move)
        if gesture == "MOVE":
            self.prev_scroll_y = None
            # تحويل إحداثيات الكاميرا إلى إحداثيات الشاشة مع مراعاة الهامش
            mapped_x = np.interp(x, (self.frame_margin, self.cam_w - self.frame_margin), (0, self.screen_w))
            mapped_y = np.interp(y, (self.frame_margin, self.cam_h - self.frame_margin), (0, self.screen_h))

            # تطبيق معادلة التنعيم (Smoothing) لمنع الاهتزاز
            self.curr_x = self.prev_x + (mapped_x - self.prev_x) / self.smoothening
            self.curr_y = self.prev_y + (mapped_y - self.prev_y) / self.smoothening

            pyautogui.moveTo(self.curr_x, self.curr_y)
            self.prev_x, self.prev_y = self.curr_x, self.curr_y
            return "MOVING CURSOR"

        # 3. النقر الأيسر (Left Click)
        elif gesture == "LEFT_CLICK":
            self.prev_scroll_y = None
            if current_time - self.last_click_time > self.click_cooldown:
                pyautogui.click(button='left')
                self.last_click_time = current_time
                return "LEFT CLICK!"
            return "LEFT CLICK (Cooldown)"

        # 4. النقر الأيمن (Right Click)
        elif gesture == "RIGHT_CLICK":
            self.prev_scroll_y = None
            if current_time - self.last_click_time > self.click_cooldown:
                pyautogui.click(button='right')
                self.last_click_time = current_time
                return "RIGHT CLICK!"
            return "RIGHT CLICK (Cooldown)"

        # 5. التمرير لأعلى ولأسفل (Scroll)
        elif gesture == "SCROLL":
            if self.prev_scroll_y is not None:
                dy = y - self.prev_scroll_y
                # إذا تحركت اليد لأعلى أو لأسفل بمقدار ملحوظ
                if abs(dy) > 10:
                    scroll_amount = int(-dy * 3) # عكس الإشارة ليكون التمرير طبيعياً
                    pyautogui.scroll(scroll_amount)
            self.prev_scroll_y = y
            return "SCROLLING"

        self.prev_scroll_y = None
        return "IDLE"