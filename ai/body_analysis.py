import cv2
import numpy as np

def get_clothing_colors(image_path: str):
    try:
        image = cv2.imread(image_path)
        if image is None:
            return None

        height, width = image.shape[:2]

        # Crop upper body (shirt area)
        upper_body = image[int(height*0.3):int(height*0.6), 
                          int(width*0.2):int(width*0.8)]

        # Crop lower body (pants area)
        lower_body = image[int(height*0.6):int(height*0.9), 
                          int(width*0.2):int(width*0.8)]

        def get_dominant_color(region):
            if region.size == 0:
                return None
            pixels = region.reshape(-1, 3)
            pixels = np.float32(pixels)
            criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 10, 1.0)
            _, labels, centers = cv2.kmeans(pixels, 3, None, criteria, 10, cv2.KMEANS_RANDOM_CENTERS)
            dominant = centers[np.argmax(np.bincount(labels.flatten()))]
            return dominant.tolist()

        upper_color = get_dominant_color(upper_body)
        lower_color = get_dominant_color(lower_body)

        return {
            "upper_body_color": upper_color,
            "lower_body_color": lower_color
        }

    except Exception as e:
        print("Body analysis error:", e)
        return None

def estimate_height(image_path: str):
    try:
        image = cv2.imread(image_path)
        if image is None:
            return None

        height, width = image.shape[:2]

        # Load full body detector
        hog = cv2.HOGDescriptor()
        hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())

        # Detect people
        boxes, weights = hog.detectMultiScale(
            image, 
            winStride=(8, 8),
            padding=(4, 4),
            scale=1.05
        )

        if len(boxes) == 0:
            return None

        # Get the largest detected person
        largest_box = max(boxes, key=lambda b: b[2] * b[3])
        x, y, w, h = largest_box

        # Estimate relative height (percentage of image height)
        relative_height = round((h / height) * 100, 2)

        return {
            "person_detected": True,
            "relative_height": relative_height,
            "bounding_box": {"x": int(x), "y": int(y), "w": int(w), "h": int(h)}
        }

    except Exception as e:
        print("Height estimation error:", e)
        return None

def compare_body(known_image_path: str, unknown_image_path: str):
    try:
        known_colors = get_clothing_colors(known_image_path)
        unknown_colors = get_clothing_colors(unknown_image_path)

        if not known_colors or not unknown_colors:
            return {"error": "Could not analyze body"}

        # Compare upper body colors
        upper_score = 0
        if known_colors["upper_body_color"] and unknown_colors["upper_body_color"]:
            known_upper = np.array(known_colors["upper_body_color"])
            unknown_upper = np.array(unknown_colors["upper_body_color"])
            diff = np.linalg.norm(known_upper - unknown_upper)
            upper_score = max(0, 100 - diff)

        # Compare lower body colors
        lower_score = 0
        if known_colors["lower_body_color"] and unknown_colors["lower_body_color"]:
            known_lower = np.array(known_colors["lower_body_color"])
            unknown_lower = np.array(unknown_colors["lower_body_color"])
            diff = np.linalg.norm(known_lower - unknown_lower)
            lower_score = max(0, 100 - diff)

        # Combined body similarity score
        body_score = round((upper_score * 0.6 + lower_score * 0.4), 2)

        if body_score >= 80:
            match_level = "HIGH"
        elif body_score >= 60:
            match_level = "MEDIUM"
        else:
            match_level = "LOW"

        return {
            "body_similarity_score": body_score,
            "match_level": match_level,
            "upper_body_score": round(upper_score, 2),
            "lower_body_score": round(lower_score, 2)
        }

    except Exception as e:
        return {"error": str(e)}