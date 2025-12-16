"""Photo categorisation helpers

Contains functions related to face handling: loading known faces and recognizing faces in a PIL Image.
These were moved out of `att2.py` to keep responsibilities separated.
"""
from typing import Any, Dict, List
import logging
from PIL import Image

try:
    import pytesseract
except Exception:
    pytesseract = None

# Optional heavy deps for image classification
try:
    import cv2
    CV2_AVAILABLE = True
except Exception:
    cv2 = None
    CV2_AVAILABLE = False

try:
    import torch
    from torchvision.models import resnet50, ResNet50_Weights
    TORCH_AVAILABLE = True
except Exception:
    torch = None
    resnet50 = None
    ResNet50_Weights = None
    TORCH_AVAILABLE = False

# Supported image/video extensions used by classifiers
IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.gif', '.webp'}
VIDEO_EXTENSIONS = {'.mp4', '.avi', '.mov', '.mkv', '.wmv', '.flv', '.webm'}

# Keywords to match for house extension
HOUSE_EXTENSION_KEYWORDS = {
    'worksite', 'blueprint', 'floorplan', 'architect', 'contractor',
    'materials', 'tools', 'site', 'project', 'development', 'construction',
    'building'
}


def extract_video_frame(file_path: str):
    """Extract a representative frame from a video file (PIL Image) or None."""
    if not CV2_AVAILABLE:
        return None
    try:
        cap = cv2.VideoCapture(file_path)
        if cap.isOpened():
            ret, frame = cap.read()
            if ret:
                frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                return Image.fromarray(frame)
    except Exception as e:
        logging.debug(f"[VIDEO] Failed to extract frame from {file_path}: {e}")
    return None


def contains_text(image: Image.Image, file_path: str = '', text_threshold: int = 50) -> bool:
    if pytesseract is None:
        logging.debug("pytesseract not available; skipping OCR")
        return False
    try:
        text = pytesseract.image_to_string(image)
        return len(text.strip()) >= text_threshold
    except Exception as e:
        logging.debug(f"[OCR] Failed for {file_path}: {e}")
    return False


def classify_image_content(image: Image.Image, file_path: str, model, preprocess, house_keywords: set) -> bool:
    if not TORCH_AVAILABLE or model is None or preprocess is None:
        return False
    try:
        input_tensor = preprocess(image).unsqueeze(0)
        with torch.no_grad():
            output = model(input_tensor)
        probabilities = torch.nn.functional.softmax(output[0], dim=0)
        top5_prob, top5_catid = torch.topk(probabilities, 5)
        for i in range(top5_catid.size(0)):
            catid = int(top5_catid[i].item())
            label = ResNet50_Weights.IMAGENET1K_V1.meta['categories'][catid]
            if any(k in label.lower() for k in house_keywords):
                logging.info(f"[LABEL] HouseExtension match: {label} - {file_path}")
                return True
    except Exception as e:
        logging.debug(f"[LABEL] Failed for {file_path}: {e}")
    return False


def classify_file(file_path: str, model=None, preprocess=None, known_faces: Optional[Dict[str, Any]] = None) -> str:
    ext = os.path.splitext(file_path)[1].lower()
    is_image = ext in IMAGE_EXTENSIONS
    is_video = ext in VIDEO_EXTENSIONS

    image = None
    if is_image:
        try:
            image = Image.open(file_path)
        except Exception:
            return 'Family'
    elif is_video:
        image = extract_video_frame(file_path)
        if image is None:
            return 'Family'
    else:
        return 'Family'

    if image is not None and contains_text(image, file_path):
        return 'WhatsappTexts'

    if model and preprocess and classify_image_content(image, file_path, model, preprocess, HOUSE_EXTENSION_KEYWORDS):
        return 'HouseExtension'

    return 'Family'


try:
    import face_recognition
    FACE_RECOGNITION_AVAILABLE = True
except Exception:
    face_recognition = None
    FACE_RECOGNITION_AVAILABLE = False


def load_known_faces(known_dir: str) -> Dict[str, Any]:
    """Load known faces (images) from a directory. File names (without extension) are used as person names."""
    known = {}
    if not FACE_RECOGNITION_AVAILABLE:
        logging.warning("[FACES] face_recognition library not available; skipping known faces load")
        return known

    import os
    for fname in os.listdir(known_dir):
        path = os.path.join(known_dir, fname)
        if not os.path.isfile(path):
            continue
        name, _ = os.path.splitext(fname)
        try:
            image = face_recognition.load_image_file(path)
            encs = face_recognition.face_encodings(image)
            if encs:
                known[name] = encs[0]
                logging.info(f"[FACES] Loaded known face: {name}")
            else:
                logging.warning(f"[FACES] No faces found in known face file: {path}")
        except Exception as e:
            logging.warning(f"[FACES] Failed to load known face {path}: {e}")
    return known


def recognize_faces_in_image(image, known_faces: Dict[str, Any], tolerance: float = 0.6) -> List[str]:
    """Return list of recognized names found in a PIL Image. Uses `face_recognition` if available."""
    results: List[str] = []
    if not FACE_RECOGNITION_AVAILABLE or not known_faces:
        return results
    try:
        import numpy as np
        img_np = np.array(image.convert('RGB'))
        face_locations = face_recognition.face_locations(img_np)
        encodings = face_recognition.face_encodings(img_np, face_locations)
        known_encs = list(known_faces.values())
        names = list(known_faces.keys())
        for e in encodings:
            matches = face_recognition.compare_faces(known_encs, e, tolerance=tolerance)
            if any(matches):
                idx = matches.index(True)
                results.append(names[idx])
    except Exception as e:
        logging.warning(f"[FACES] Face recognition failed: {e}")
    return results
