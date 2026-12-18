import socket
import sys

PIN = 17  # BCM 編號


def receive(conn, pwm):
    conn.settimeout(2)
    try:
        while True:
            data = conn.recv(1024)
            if not data:
                return
            pwm.ChangeDutyCycle(30 if data.endswith(b'1') else 0)
    except (socket.timeout, ConnectionError):
        pass
    finally:
        pwm.ChangeDutyCycle(0)


def main():
    import errno
    try:
        server = socket.create_server(("", 5068))
    except OSError as exc:
        if exc.errno != errno.EADDRINUSE:
            raise
        print("5068 已被使用，請勿重複啟動接收端。")
        return
    with server:
        serve(server)


def serve(server):
    import RPi.GPIO as GPIO
    GPIO.setmode(GPIO.BCM)
    GPIO.setup(PIN, GPIO.OUT, initial=GPIO.LOW)
    pwm = GPIO.PWM(PIN, 1000)
    pwm.start(0)
    try:
        print("READY GPIO17", flush=True)
        print('等待筆電連線，按 Ctrl+C 結束')
        while True:
            conn, addr = server.accept()
            with conn:
                print('連線來自', addr[0])
                receive(conn, pwm)
            if "--once" in sys.argv:
                break
    except KeyboardInterrupt:
        pass
    finally:
        pwm.stop()
        GPIO.cleanup(PIN)


if __name__ == '__main__':
    main()

