import argparse
import math
import socket
import time

LIMIT = 3.0
THRESHOLD = 0.050

def face_mesh(mp):
    return mp.solutions.face_mesh.FaceMesh(
        max_num_faces=1, refine_landmarks=True,
        min_detection_confidence=0.35, min_tracking_confidence=0.30)


class Alarm:
    def __init__(self):
        self.start = self.last = None
        self.active = False
        self.count = 0
        self.lost = None

    def update(self, ear, now):
        if self.last is not None and now - self.last > 1:
            self.start = None
            self.active = False
        self.last = now
        if ear is None and self.start is not None and not self.active:
            if self.lost is None:
                self.lost = now
            if now - self.lost <= .35:
                return self.lost - self.start
        if self.lost is not None and self.start is not None:
            if now - self.lost > .35:
                self.start = None
            else:
                self.start += now - self.lost
        self.lost = None
        if ear is None or ear >= THRESHOLD:
            self.start = None
            self.active = False
            return 0.0
        if self.start is None:
            self.start = now
        elapsed = now - self.start
        if elapsed >= LIMIT and not self.active:
            self.count += 1
            self.active = True
        return elapsed


def eye_ratio(points, indices, w, h):
    a, b, c, d, e, f, mid_top, mid_bottom = [(points[i].x*w, points[i].y*h) for i in indices]
    width = math.dist(a, d)
    if width < 8:
        return None
    # 每組眼角由畫面左至右。保留垂直投影的正負號，避免交錯的定位點一律歸零。
    dx, dy = d[0]-a[0], d[1]-a[1]
    def gap(top, bottom):
        cross = dx*(bottom[1]-top[1]) - dy*(bottom[0]-top[0])
        return cross / (width*width)
    return (gap(b,f) + gap(c,e) + gap(mid_top,mid_bottom)) / 3


def measure(mesh, rgb, eyes=None):
    faces = mesh.process(rgb).multi_face_landmarks
    if not faces:
        return None
    points = faces[0].landmark
    h, w = rgb.shape[:2]
    first = (33,160,158,133,153,144,159,145)
    second = (362,385,387,263,373,380,386,374)
    left = eye_ratio(points, first, w, h)
    right = eye_ratio(points, second, w, h)
    if eyes is not None:
        for ids, ratio in ((second, right), (first, left)):
            coords = [(w-1-points[i].x*w, points[i].y*h) for i in ids]
            eyes.append((coords, ratio))
    if left is None or right is None:
        return None
    return max(left, right)  # 雙眼都低於門檻才開始計時


def main():
    import cv2
    import mediapipe as mp
    import dashboard, webbrowser
    from contextlib import nullcontext
    parser = argparse.ArgumentParser()
    parser.add_argument("pi", nargs="?", help="樹莓派 IP，省略時只在網頁提醒")
    args = parser.parse_args()
    alarm = Alarm()
    server = dashboard.start()
    cam = cv2.VideoCapture(1, cv2.CAP_MSMF)
    try:
        with face_mesh(mp) as mesh:
            with (socket.create_connection((args.pi, 5068), timeout=3) if args.pi else nullcontext()) as link:
                started = time.monotonic()
                launched = False
                while not server.stop.is_set():
                    now = time.monotonic()
                    if server.last_view is None:
                        if now-started > 45:
                            break
                    elif now-server.last_view > 8:
                        break
                    ok, frame = cam.read()
                    if not ok:
                        raise SystemExit("攝影機讀取失敗，請關閉其他攝影程式。")
                    eyes = []
                    ear = measure(mesh, cv2.cvtColor(frame, cv2.COLOR_BGR2RGB), eyes)
                    elapsed = alarm.update(ear, time.monotonic())
                    if link:
                        link.sendall(b'1' if alarm.active else b'0')
                    mode = ('missing' if ear is None else 'alarm' if alarm.active
                            else 'closed' if alarm.start is not None else 'open')
                    view = cv2.flip(frame,1)
                    for coords, ratio in eyes:
                        if ratio is not None:
                            for x,y in coords:
                                cv2.circle(view,(round(x),round(y)),1,(60,235,255),-1,cv2.LINE_AA)
                    ok, jpg = cv2.imencode('.jpg',view,[cv2.IMWRITE_JPEG_QUALITY,85])
                    if not ok:
                        continue
                    server.jpeg = jpg.tobytes()
                    server.snapshot = (time.monotonic(), dict(mode=mode, seconds=elapsed,
                        count=alarm.count, limit=LIMIT, threshold=THRESHOLD, pi=bool(link),
                        left=eyes[0][1] if ear is not None else None,
                        right=eyes[1][1] if ear is not None else None))
                    if not launched:
                        launched = True
                        webbrowser.open(server.url+'/')
                if link:
                    link.sendall(b'0')
    finally:
        cam.release()
        server.shutdown()
        server.server_close()
        print(f'本次警報共 {alarm.count} 次')


if __name__ == '__main__':
    main()
