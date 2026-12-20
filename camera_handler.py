import cv2

class CameraHandler:
    def __init__(self, camera_index=0, width=640, height=480):
        self.cap = cv2.VideoCapture(camera_index, cv2.CAP_DSHOW) # CAP_DSHOW لسرعة الفتح على ويندوز
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        self.width = width
        self.height = height

        if not self.cap.isOpened():
            raise RuntimeError("تعذر فتح كاميرا الويب. تأكد من توصيلها وعدم استخدامها في تطبيق آخر.")

    def get_frame(self):
        success, frame = self.cap.read()
        if not success:
            return None
        # عكس الصورة أفقياً لتعمل كمرآة
        frame = cv2.flip(frame, 1)
        return frame

    def release(self):
        if self.cap.isOpened():
            self.cap.release()