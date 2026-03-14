import cv2
import numpy as np
import os

def detect_face(image_gray, cascade):
    faces = cascade.detectMultiScale(image_gray, 1.1, 4)
    return faces

def get_face_histogram(image_gray, faces):
    if len(faces) == 0:
        return None
    x, y, w, h = faces[0]
    face = cv2.resize(image_gray[y:y+h, x:x+w], (100, 100))
    hist = cv2.calcHist([face], [0], None, [256], [0, 256])
    cv2.normalize(hist, hist)
    return hist

def compare_faces(known_image_paths, unknown_image_path):
    try:
        # Handle both single path and list of paths
        if isinstance(known_image_paths, str):
            known_image_paths = [known_image_paths]

        # Load face detectors
        front_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        )
        side_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_profileface.xml'
        )

        # Load sighting photo
        unknown_image = cv2.imread(unknown_image_path)
        if unknown_image is None:
            return {"error": "Could not load sighting photo"}

        unknown_gray = cv2.cvtColor(unknown_image, cv2.COLOR_BGR2GRAY)

        # Try front face first, then side face
        unknown_faces = detect_face(unknown_gray, front_cascade)
        face_type = "front"

        if len(unknown_faces) == 0:
            unknown_faces = detect_face(unknown_gray, side_cascade)
            face_type = "side"

        if len(unknown_faces) == 0:
            # Try flipping image for other side profile
            flipped = cv2.flip(unknown_gray, 1)
            unknown_faces = detect_face(flipped, side_cascade)
            if len(unknown_faces) > 0:
                unknown_gray = flipped
                face_type = "side_flipped"

        if len(unknown_faces) == 0:
            return {"error": "No face found in sighting photo"}

        unknown_hist = get_face_histogram(unknown_gray, unknown_faces)
        if unknown_hist is None:
            return {"error": "Could not process sighting photo"}

        # Compare against ALL known photos
        best_score = 0
        for known_path in known_image_paths:
            if not os.path.exists(known_path):
                continue

            known_image = cv2.imread(known_path)
            if known_image is None:
                continue

            known_gray = cv2.cvtColor(known_image, cv2.COLOR_BGR2GRAY)

            # Try front face first then side
            known_faces = detect_face(known_gray, front_cascade)
            if len(known_faces) == 0:
                known_faces = detect_face(known_gray, side_cascade)

            if len(known_faces) == 0:
                continue

            known_hist = get_face_histogram(known_gray, known_faces)
            if known_hist is None:
                continue

            score = cv2.compareHist(known_hist, unknown_hist, cv2.HISTCMP_CORREL)
            similarity = round(score * 100, 2)

            if similarity > best_score:
                best_score = similarity

        # Decide match level and alert type
        if best_score >= 90:
            match_level = "HIGH"
            alert_type = "ALERT_FAMILY_AND_POLICE"
            message = "🚨 HIGH CONFIDENCE MATCH! Family and nearest police alerted!"
        elif best_score >= 70:
            match_level = "MEDIUM"
            alert_type = "ALERT_FAMILY_ONLY"
            message = "⚠️ POSSIBLE MATCH! Family alerted for verification!"
        elif best_score >= 50:
            match_level = "LOW"
            alert_type = "STORE_ONLY"
            message = "📝 Low similarity - stored as possible sighting"
        else:
            match_level = "VERY_LOW"
            alert_type = "IGNORE"
            message = "❌ Very low similarity - likely not a match"

        return {
            "similarity_score": best_score,
            "match_level": match_level,
            "alert_type": alert_type,
            "message": message,
            "face_type_detected": face_type
        }

    except Exception as e:
        return {"error": str(e)}