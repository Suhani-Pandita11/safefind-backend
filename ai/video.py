import cv2
import os
import uuid

def extract_frames(video_path: str, num_frames: int = 10):
    try:
        # Open the video file
        cap = cv2.VideoCapture(video_path)
        
        if not cap.isOpened():
            return {"error": "Could not open video file"}

        # Get total number of frames in video
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        if total_frames == 0:
            return {"error": "Video has no frames"}

        # Calculate which frames to extract
        # We spread them evenly across the video
        frame_indices = [
            int(total_frames * i / num_frames) 
            for i in range(num_frames)
        ]

        # Save extracted frames
        os.makedirs("missing_photos", exist_ok=True)
        extracted_paths = []

        for idx in frame_indices:
            # Go to that frame
            cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
            ret, frame = cap.read()

            if ret:
                # Save frame as image
                frame_path = f"missing_photos/frame_{uuid.uuid4()}.jpg"
                cv2.imwrite(frame_path, frame)
                extracted_paths.append(frame_path)

        cap.release()

        print(f"Extracted {len(extracted_paths)} frames from video!")
        return extracted_paths

    except Exception as e:
        print("Video extraction error:", e)
        return []