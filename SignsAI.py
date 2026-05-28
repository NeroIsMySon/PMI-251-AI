"""
gesture_control_no_mediapipe.py
Распознавание жестов через OpenCV (без MediaPipe)
Использует: цвет кожи + контуры
"""

import cv2
import numpy as np
import serial
import time
from collections import deque

# ===== НАСТРОЙКИ =====
SERIAL_PORT = 'COM3'  # Измените под ваш порт
BAUD_RATE = 9600

# Диапазоны цвета кожи в HSV
SKIN_LOWER = np.array([0, 20, 70])
SKIN_UPPER = np.array([20, 180, 255])

# Альтернативные диапазоны (для разных условий освещения)
SKIN_LOWER2 = np.array([0, 30, 60])
SKIN_UPPER2 = np.array([25, 200, 255])

# Размер кадра
FRAME_WIDTH = 640
FRAME_HEIGHT = 480

# Зоны для жестов (нормализованные координаты 0-1)
ZONE_TOP = 0.35      # Верхняя зона
ZONE_BOTTOM = 0.65   # Нижняя зона
ZONE_LEFT = 0.35     # Левая зона
ZONE_RIGHT = 0.65    # Правая зона

# Минимальная площадь контура руки (пикселей)
MIN_CONTOUR_AREA = 1500
MAX_CONTOUR_AREA = 25000

# Стабилизация
HISTORY_SIZE = 8
STABILITY_THRESHOLD = 0.6

# ===== ИНИЦИАЛИЗАЦИЯ =====
try:
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
    time.sleep(2)
    print(f"✅ Подключено к {SERIAL_PORT}")
except:
    print(f"⚠️ Не удалось подключиться к {SERIAL_PORT}, работа в режиме симуляции")
    ser = None

cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)

if not cap.isOpened():
    print("❌ Ошибка: не удалось открыть камеру")
    exit(1)

print("🎮 Система управления жестами запущена")
print("   Команды: F (вперёд), B (назад), L (влево), R (вправо), S (стоп)")
print("   U (увел. скорость), D (умен. скорость)")

# История жестов
gesture_history = deque(maxlen=HISTORY_SIZE)
last_command = None
last_send_time = 0
SEND_COOLDOWN = 0.1


def find_hand_contour(frame):
    """Поиск контура руки на основе цвета кожи"""
    # Преобразование в HSV
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    
    # Маски кожи
    mask1 = cv2.inRange(hsv, SKIN_LOWER, SKIN_UPPER)
    mask2 = cv2.inRange(hsv, SKIN_LOWER2, SKIN_UPPER2)
    mask = cv2.bitwise_or(mask1, mask2)
    
    # Морфологическая фильтрация
    kernel = np.ones((5, 5), np.uint8)
    mask = cv2.erode(mask, kernel, iterations=1)
    mask = cv2.dilate(mask, kernel, iterations=2)
    mask = cv2.medianBlur(mask, 5)
    
    # Поиск контуров
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    if not contours:
        return None, mask
    
    # Выбор наибольшего контура
    max_contour = max(contours, key=cv2.contourArea)
    area = cv2.contourArea(max_contour)
    
    if area < MIN_CONTOUR_AREA or area > MAX_CONTOUR_AREA:
        return None, mask
    
    return max_contour, mask


def get_contour_center(contour):
    """Получение центра масс контура"""
    M = cv2.moments(contour)
    if M["m00"] != 0:
        cx = int(M["m10"] / M["m00"])
        cy = int(M["m01"] / M["m00"])
        return (cx, cy)
    return None


def get_bounding_box_ratio(contour):
    """Получение отношения высоты к ширине ограничивающего прямоугольника"""
    x, y, w, h = cv2.boundingRect(contour)
    if w == 0:
        return 0
    return h / w


def recognize_gesture(center, frame_shape, contour=None):
    """
    Распознавание жеста на основе положения руки в кадре
    """
    if center is None:
        return "S"
    
    h, w = frame_shape[:2]
    x_norm = center[0] / w
    y_norm = center[1] / h
    
    # Определение зоны
    if y_norm < ZONE_TOP:
        # Рука вверху -> вперёд
        return "F"
    elif y_norm > ZONE_BOTTOM:
        # Рука внизу -> назад
        return "B"
    elif x_norm < ZONE_LEFT:
        # Рука слева -> влево
        return "L"
    elif x_norm > ZONE_RIGHT:
        # Рука справа -> вправо
        return "R"
    else:
        # Рука в центре -> стоп
        return "S"


def stabilize_gesture(history):
    """Стабилизация распознавания"""
    if not history:
        return "S"
    
    from collections import Counter
    counter = Counter(history)
    most_common = counter.most_common(1)[0]
    
    if most_common[1] >= HISTORY_SIZE * STABILITY_THRESHOLD:
        return most_common[0]
    return history[-1] if history else "S"


def send_command(cmd):
    """Отправка команды на Arduino"""
    global last_command, last_send_time
    
    if cmd == last_command:
        return
    
    current_time = time.time()
    if current_time - last_send_time < SEND_COOLDOWN:
        return
    
    if ser and ser.is_open:
        try:
            ser.write((cmd + "\n").encode())
            print(f"📤 {cmd}")
            last_command = cmd
            last_send_time = current_time
        except:
            print(f"⚠️ Ошибка отправки {cmd}")
    else:
        print(f"🔷 [СИМ] {cmd}")
        last_command = cmd
        last_send_time = current_time


# Дополнительные переменные для управления скоростью
speed_mode = False
speed_timer = 0

# ===== ГЛАВНЫЙ ЦИКЛ =====
print("\n🖐️ Покажите руку перед камерой")

while True:
    ret, frame = cap.read()
    if not ret:
        break
    
    # Отражение по горизонтали
    frame = cv2.flip(frame, 1)
    frame_display = frame.copy()
    
    # Поиск контура руки
    contour, skin_mask = find_hand_contour(frame)
    
    if contour is not None:
        # Рисуем контур
        cv2.drawContours(frame_display, [contour], -1, (0, 255, 0), 2)
        
        # Центр масс
        center = get_contour_center(contour)
        if center:
            cv2.circle(frame_display, center, 7, (255, 0, 0), -1)
            
            # Распознавание жеста
            gesture = recognize_gesture(center, frame.shape, contour)
            gesture_history.append(gesture)
            
            # Стабилизация и отправка
            stable = stabilize_gesture(gesture_history)
            send_command(stable)
            
            # Отображение информации
            cv2.putText(frame_display, f"Gesture: {stable}", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
    else:
        gesture_history.append("S")
        send_command(stabilize_gesture(gesture_history))
        cv2.putText(frame_display, "No hand detected", (10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
    
    # Рисование зон
    h, w = frame.shape[:2]
    cv2.rectangle(frame_display, (0, 0), (w, int(h * ZONE_TOP)), (255, 200, 200), 1)
    cv2.rectangle(frame_display, (0, int(h * ZONE_BOTTOM)), (w, h), (200, 200, 255), 1)
    cv2.rectangle(frame_display, (0, 0), (int(w * ZONE_LEFT), h), (200, 255, 200), 1)
    cv2.rectangle(frame_display, (int(w * ZONE_RIGHT), 0), (w, h), (200, 255, 200), 1)
    
    # Статус подключения
    if ser and ser.is_open:
        cv2.putText(frame_display, "Arduino: OK", (w - 120, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
    else:
        cv2.putText(frame_display, "SIM MODE", (w - 100, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
    
    cv2.putText(frame_display, "F=Up B=Down L=Left R=Right S=Center | Q=Exit", 
               (10, h - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)
    
    cv2.imshow("Gesture Control Robot", frame_display)
    cv2.imshow("Skin Mask", skin_mask)
    
    key = cv2.waitKey(1) & 0xFF
    if key == ord('q') or key == 27:
        break

# Завершение
send_command("S")
cap.release()
cv2.destroyAllWindows()
if ser and ser.is_open:
    ser.close()
print("\n✅ Программа завершена")