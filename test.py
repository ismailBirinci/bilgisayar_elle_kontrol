# Gerekli kütüphanelerin içe aktarılması
# OpenCV: Görüntü işleme, webcam akışı yakalama ve görüntü gösterme işlemleri
# Numpy: Sayısal işlemler, vektör/matris hesaplamaları
# MediaPipe: El tespiti için hazır makine öğrenimi modelleri ve yardımcı yapılar
import os  # Dosya ve yol işlemleri için
import cv2
import numpy as np
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision


import urllib.request



import shutil

# Model dosyasının URL'si ve yerel dosya yolu
MODEL_URL = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
MODEL_PATH = "hand_landmarker.task"
SAFE_MODEL_PATH = os.path.join(os.getenv('TEMP'), 'hand_landmarker.task')

def download_model_if_not_exists():
    if not os.path.exists(MODEL_PATH):
        print(f"{MODEL_PATH} bulunamadı. İndiriliyor...")
        urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)
        print("Model başarıyla indirildi.")
    else:
        print(f"{MODEL_PATH} zaten mevcut.")
    
    # Kopyala TEMP
    print(f"Kopyalanıyor: {MODEL_PATH} -> {SAFE_MODEL_PATH}")
    shutil.copy(MODEL_PATH, SAFE_MODEL_PATH)

download_model_if_not_exists()




def draw_landmarks_on_image(rgb_image, detection_result):
    hand_landmarks_list = detection_result.hand_landmarks
    islenecek_copy = np.copy(rgb_image)
    height, width, _ = rgb_image.shape
    all_coordinates = []

    # El bağlantıları (mediapipe'dan veya manuel tanımlı)
    # HAND_CONNECTIONS genellikle mp.solutions.hands.HAND_CONNECTIONS altında bulunur
    # Eğer bu import çalışmazsa manuel tanımlanabilir.
    connections = mp.solutions.hands.HAND_CONNECTIONS

    for hand_landmarks in hand_landmarks_list:
        coordinates = []
        for landmark in hand_landmarks:
            x = int(landmark.x * width)
            y = int(landmark.y * height)
            coordinates.append((x, y, landmark.z))
            # Noktayı çiz
            cv2.circle(islenecek_copy, (x, y), 5, (0, 255, 0), -1)
        
        all_coordinates.append(coordinates)

        # Bağlantıları çiz
        if connections:
             for connection in connections:
                start_idx = connection[0]
                end_idx = connection[1]
                start_point = (coordinates[start_idx][0], coordinates[start_idx][1])
                end_point = (coordinates[end_idx][0], coordinates[end_idx][1])
                cv2.line(islenecek_copy, start_point, end_point, (255, 255, 255), 2)

    return islenecek_copy, all_coordinates




base_options = python.BaseOptions(model_asset_path=SAFE_MODEL_PATH)
options = vision.HandLandmarkerOptions(base_options=base_options, num_hands=2)
# Model nesnesini oluşturuyoruz. create_from_options, modelin yüklenmesini sağlar.
detector = vision.HandLandmarker.create_from_options(options)

cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1080)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

zoom_factor = 1.0

FINGER_CLOSE_THRESHOLD = 20

while cap.isOpened():
    # Kameradan bir kare oku
    success, frame = cap.read()
    if not success:
        print("Kamera akışı alınamadı.")
        break

    frame = cv2.flip(frame, 1)


    # MediaPipe Image objesi oluşturma (gerekli format)
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)

    # El tespiti çalıştırma
    detection_result = detector.detect(mp_image)

    # Landmarkları çiz ve piksel koordinatlarını al
    annotated_frame, coordinates = draw_landmarks_on_image(mp_image.numpy_view(), detection_result)

    # Eğer en az bir el tespit edildiyse, koordinatları kullanarak ilave kontroller yap
    if coordinates:
        # Birden fazla el olabilir; her birini ayrı ayrı değerlendiriyoruz
        for hand in coordinates:
           
            # El tabanı y koordinatı (piksel)
            palm_y = hand[0][1]

            # Bu değerleri 'y' üzerinden karşılaştırarak parmakların kapalı/açık
            finger_tips_y = [hand[i][1] for i in [4, 8, 12, 16, 20]]

            # elin sağ mı sol mu olduğunu kabaca tahmin edebiliriz.
            other_finger_x = [hand[i][0] for i in [8, 12, 16, 20]]
            thumb_x = hand[4][0]

            if thumb_x > np.mean(other_finger_x):
                # Sağ el olarak kabul ettiğimiz durumda zoom kontrolünü aktifleştiriyoruz.
                thumb_tip = np.array(hand[4][:2])
                index_tip = np.array(hand[8][:2])
                distance = np.linalg.norm(thumb_tip - index_tip)

                zoom_factor = 1 + (distance - 100) / 300
                zoom_factor = max(1.0, min(3.0, zoom_factor))

            else:
                if all((y - palm_y) > FINGER_CLOSE_THRESHOLD for y in finger_tips_y):
                    print("Sol el tüm parmaklar kapalı, uygulama kapanıyor!")
                    cap.release()
                    cv2.destroyAllWindows()
                    exit()
    
    # zoom annotated_frame'den orta noktayı merkez alarak kırpma yapıp yeniden boyutlandırıyoruz.
    h, w, _ = annotated_frame.shape
    center = (w // 2, h // 2)

    # Yeni kırpma genişlik ve yüksekliği zoom_factor'a bağlı olarak küçülür
    new_w, new_h = int(w / zoom_factor), int(h / zoom_factor)
    # kırpma koordinatları
    x1, y1 = center[0] - new_w // 2, center[1] - new_h // 2
    x2, y2 = x1 + new_w, y1 + new_h
    #sınır kontrölü
    x1 = max(0, x1)
    y1 = max(0, y1)
    x2 = min(w, x2)
    y2 = min(h, y2)
    zoomed_frame = annotated_frame[y1:y2, x1:x2]

    # Eğer crop boyutu sıfır veya negatifse (hatalı durum), orijinal frame'i kullan
    if zoomed_frame.size == 0:
        zoomed_frame = annotated_frame
    else:
        zoomed_frame = cv2.resize(zoomed_frame, (w, h))

    # RGB -> BGR dönüşümü: OpenCV imshow BGR bekler
    cv2.imshow('El Tespiti ve Zoom', cv2.cvtColor(zoomed_frame, cv2.COLOR_RGB2BGR))

    if cv2.waitKey(1) & 0xFF == 27:
        break
# Kaynakları temizle
cap.release()
cv2.destroyAllWindows()
