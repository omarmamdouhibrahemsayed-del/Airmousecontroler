import tkinter as tk
from tkinter import ttk, messagebox
import cv2
from PIL import Image, ImageTk

from camera_handler import CameraHandler
from gesture_recognizer import GestureRecognizer, MEDIAPIPE_AVAILABLE
from mouse_controller import MouseController


class AirMouseApp:
    def __init__(self, root):
        self.root = root
        self.root.title("AirMouse - التحكم بالماوس عبر حركة اليد")
        self.root.geometry("720x620")
        self.root.resizable(False, False)
        self.root.configure(bg="#1e1e2e")

        self.cam_w, self.cam_h = 640, 480
        self.use_mp = MEDIAPIPE_AVAILABLE

        try:
            self.camera = CameraHandler(camera_index=0, width=self.cam_w, height=self.cam_h)
        except RuntimeError as e:
            messagebox.showerror("خطأ في الكاميرا", str(e))
            self.root.destroy()
            return

        self.recognizer = GestureRecognizer(use_mediapipe=self.use_mp)
        self.mouse = MouseController(cam_width=self.cam_w, cam_height=self.cam_h, smoothening=6)

        self._setup_ui()
        self.update_loop()

    def _setup_ui(self):
        # شريط الحالة العلوي
        header_frame = tk.Frame(self.root, bg="#181825", pady=10)
        header_frame.pack(fill=tk.X)

        self.status_label = tk.Label(
            header_frame,
            text="الحالة: نشط (IDLE)",
            font=("Segoe UI", 14, "bold"),
            fg="#a6e3a1",
            bg="#181825"
        )
        self.status_label.pack()

        # إطار عرض الفيديو
        self.video_label = tk.Label(self.root, bg="#000000")
        self.video_label.pack(pady=10)

        # لوحة الأزرار السفلية
        controls_frame = tk.Frame(self.root, bg="#1e1e2e", pady=5)
        controls_frame.pack(fill=tk.X, padx=20)

        self.pause_btn = tk.Button(
            controls_frame,
            text="⏸ إيقاف مؤقت (Pause)",
            font=("Segoe UI", 11, "bold"),
            bg="#f9e2af",
            fg="#11111b",
            width=22,
            command=self.toggle_pause
        )
        self.pause_btn.pack(side=tk.LEFT, padx=10)

        engine_text = "المحرك: MediaPipe" if self.use_mp else "المحرك: OpenCV فقط"
        self.engine_btn = tk.Button(
            controls_frame,
            text=engine_text,
            font=("Segoe UI", 11),
            bg="#89b4fa",
            fg="#11111b",
            width=22,
            command=self.toggle_engine
        )
        self.engine_btn.pack(side=tk.RIGHT, padx=10)

        # دليل الإيماءات المختصر
        guide_text = (
            "السبابة فقط: تحريك الماوس  |  قبضة مغلقة أو ضم الإبهام والسبابة: نقر أيسر\n"
            "سبابة + وسطى: تمرير (Scroll)  |  3 أصابع: نقر أيمن  |  5 أصابع مفتوحة: إيقاف/تشغيل"
        )
        guide_label = tk.Label(
            self.root,
            text=guide_text,
            font=("Segoe UI", 9),
            fg="#cdd6f4",
            bg="#1e1e2e",
            justify=tk.CENTER
        )
        guide_label.pack(pady=5)

    def toggle_pause(self):
        self.mouse.is_paused = not self.mouse.is_paused

    def toggle_engine(self):
        if not MEDIAPIPE_AVAILABLE:
            messagebox.showinfo("تنبيه", "مكتبة MediaPipe غير مثبتة، يعمل النظام حالياً بـ OpenCV فقط.")
            return
        self.use_mp = not self.use_mp
        self.recognizer = GestureRecognizer(use_mediapipe=self.use_mp)
        self.engine_btn.config(text="المحرك: MediaPipe" if self.use_mp else "المحرك: OpenCV فقط")

    def update_loop(self):
        frame = self.camera.get_frame()
        if frame is not None:
            # رسم مستطيل منطقة التحكم الفعالة على الشاشة
            margin = self.mouse.frame_margin
            cv2.rectangle(frame, (margin, margin), (self.cam_w - margin, self.cam_h - margin), (255, 180, 0), 2)

            # التعرف على الإيماءة وتنفيذ أمر الماوس
            processed_frame, gesture, x, y = self.recognizer.process_frame(frame)
            action_status = self.mouse.execute_gesture(gesture, x, y)

            # تحديث شريط الحالة والأزرار
            if self.mouse.is_paused:
                self.status_label.config(text="الحالة: متوقف مؤقتاً (PAUSED)", fg="#f38ba8")
                self.pause_btn.config(text="▶ استئناف التحكم (Resume)", bg="#a6e3a1")
            else:
                self.status_label.config(text=f"الحالة: {action_status}", fg="#a6e3a1")
                self.pause_btn.config(text="⏸ إيقاف مؤقت (Pause)", bg="#f9e2af")

            # تحويل إطار OpenCV إلى صورة متوافقة مع Tkinter
            rgb_image = cv2.cvtColor(processed_frame, cv2.COLOR_BGR2RGB)
            pil_image = Image.fromarray(rgb_image)
            imgtk = ImageTk.PhotoImage(image=pil_image)

            self.video_label.imgtk = imgtk
            self.video_label.configure(image=imgtk)

        # تكرار التحديث كل 10 مللي ثانية
        self.root.after(10, self.update_loop)

    def on_closing(self):
        self.camera.release()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = AirMouseApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()
    