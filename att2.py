"""
PhotoSorter (att2.py)

Scans a source folder for images and videos, classifies each file into
one of three categories: HouseExtension, WhatsappTexts, Family.

Features:
- Content-first classification: OCR -> ImageNet labels -> Family
- SHA-256 deduplication
- Family photos organized by date: dest/Family/YYYY/MM/DD
- HouseExtension and WhatsappTexts moved into dest/<Category>/
- Optional face recognition: `--known-faces <dir>` (uses `face_recognition` if installed)
- JSON index output and Process.log file-only logging

Optional heavy dependencies are imported only when available.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import os
import shutil
import threading
import time
from datetime import datetime
from typing import Any, Dict, Optional, Tuple

try:
    from PIL import Image
except Exception as e:
    raise RuntimeError("Pillow is required: pip install pillow") from e

try:
    import pytesseract
except Exception:
    pytesseract = None

# Optional heavy deps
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

try:
    import face_recognition
    FACE_RECOGNITION_AVAILABLE = True
except Exception:
    face_recognition = None
    FACE_RECOGNITION_AVAILABLE = False

try:
    from tqdm import tqdm
except Exception:
    def tqdm(x, **kwargs):
        return x

# Supported image and video file extensions
IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.gif', '.webp'}
VIDEO_EXTENSIONS = {'.mp4', '.avi', '.mov', '.mkv', '.wmv', '.flv', '.webm'}

# House extension keywords to look for in ImageNet labels
HOUSE_EXTENSION_KEYWORDS = {
    'worksite', 'blueprint', 'floorplan', 'architect', 'contractor',
    'materials', 'tools', 'site', 'project', 'development', 'construction',
    'building'
}

# Threading lock for shared index updates
lock = threading.Lock()


from logger import setup_logging
from photo_categoriser import load_known_faces, recognize_faces_in_image, classify_file, extract_video_frame


def compute_file_hash(file_path: str) -> str:
    h = hashlib.sha256()
    with open(file_path, 'rb') as f:
        for chunk in iter(lambda: f.read(8192), b''):
            h.update(chunk)
    return h.hexdigest()


def get_image_date(file_path: str) -> Optional[datetime]:
    try:
        image = Image.open(file_path)
        exif = image.getexif()
        if exif:
            date_str = exif.get(36867) or exif.get(306)
            if date_str:
                return datetime.strptime(str(date_str), '%Y:%m:%d %H:%M:%S')
    except Exception as e:
        logging.debug(f"Failed to get EXIF date for {file_path}: {e}")
    return None


def get_video_date(file_path: str) -> Optional[datetime]:
    # Best-effort: many video containers don't expose reliable timestamps via OpenCV
    if not CV2_AVAILABLE:
        return None
    try:
        cap = cv2.VideoCapture(file_path)
        if cap.isOpened():
            # CAP_PROP_POS_MSEC is position of the current frame in milliseconds
            metadata = cap.get(cv2.CAP_PROP_POS_MSEC)
            if metadata and metadata > 0:
                return datetime.fromtimestamp(metadata / 1000.0)
    except Exception as e:
        logging.debug(f"Failed to get video date for {file_path}: {e}")
    return None


# Classification helpers moved to `photo_categoriser.py` (imported at top)


def load_known_faces(known_dir: str) -> Dict[str, Any]:
    known = {}
    if not FACE_RECOGNITION_AVAILABLE:
        logging.warning('[FACES] face_recognition not available; skipping')
 # Face helper functions are implemented in `photo_categoriser.py` and imported above
    if not FACE_RECOGNITION_AVAILABLE or not known_faces:
                           hash_dict: dict, dry_run: bool = False,
                           known_faces: Optional[Dict[str, Any]] = None) -> Tuple[bool, str, Dict[str, Any]]:
    logging.debug(f"[FILE] Processing {file_path}")
    file_hash = compute_file_hash(file_path)
    metadata: Dict[str, Any] = {
        'original_path': file_path,
        'file_hash': file_hash,
        'file_size': os.path.getsize(file_path),
        'category': category,
        'date': None,
        'destination_path': None,
        'is_duplicate': False,
        'duplicate_of': None,
        'faces': []
    }

    ext = os.path.splitext(file_path)[1].lower()

    with lock:
        if file_hash in hash_dict:
            logging.warning(f"[FILE] Duplicate found: {file_path}")
            metadata['is_duplicate'] = True
            metadata['duplicate_of'] = hash_dict[file_hash]['original_path']
            hash_dict[file_hash].setdefault('duplicates', []).append(file_path)
            return False, 'Duplicate', metadata
        hash_dict[file_hash] = metadata

    # Determine date and destination
    date_obj = None
    if category == 'Family':
        if ext in IMAGE_EXTENSIONS:
            date_obj = get_image_date(file_path)
        elif ext in VIDEO_EXTENSIONS:
            date_obj = get_video_date(file_path)
        if not date_obj:
            date_obj = datetime.fromtimestamp(os.path.getmtime(file_path))
        metadata['date'] = date_obj.strftime('%Y/%m/%d')
        dest_dir = os.path.join(dest_root, category, str(date_obj.year), f"{date_obj.month:02}", f"{date_obj.day:02}")
    else:
        date_obj = datetime.fromtimestamp(os.path.getmtime(file_path))
        metadata['date'] = date_obj.strftime('%Y/%m/%d')
        dest_dir = os.path.join(dest_root, category)

    os.makedirs(dest_dir, exist_ok=True)
    dest_path = os.path.join(dest_dir, os.path.basename(file_path))
    metadata['destination_path'] = dest_path

    # Face recognition (best-effort)
    try:
        if FACE_RECOGNITION_AVAILABLE and known_faces:
            img = None
            if ext in IMAGE_EXTENSIONS:
                try:
                    img = Image.open(file_path)
                except Exception:
                    img = None
            else:
                img = extract_video_frame(file_path)
            if img is not None:
                metadata['faces'] = recognize_faces_in_image(img, known_faces)
    except Exception as e:
        logging.debug(f"[FACES] Error recognizing faces for {file_path}: {e}")

    if dry_run:
        logging.info(f"[FILE] [DRY-RUN] Would copy to {dest_path}")
    else:
        try:
            shutil.copy2(file_path, dest_path)
            logging.info(f"[FILE] Copied to {dest_path}")
        except Exception as e:
            logging.error(f"[FILE] Failed to copy {file_path} to {dest_path}: {e}")
            return False, 'Error', metadata

    return True, dest_path, metadata


from index_manager import save_index_to_json


def scan_and_process(source_dir: str, dest_dir: str, classify: bool = True,
                     detect_contents: bool = True, dry_run: bool = False,
                     json_path: Optional[str] = None, known_faces_dir: Optional[str] = None):
    setup_logging(dest_dir)
    logging.info("""\
PhotoSorter run
""")

    hash_dict: Dict[str, Any] = {}
    model = None
    preprocess = None

    if classify and detect_contents and TORCH_AVAILABLE:
        try:
            logging.info('[MODEL] Loading ResNet50 model...')
            model = resnet50(weights=ResNet50_Weights.IMAGENET1K_V1)
            model.eval()
            preprocess = ResNet50_Weights.IMAGENET1K_V1.transforms()
            logging.info('[MODEL] Model loaded')
        except Exception as e:
            logging.warning(f"[MODEL] Failed to load model: {e}")

    known_faces = None
    if known_faces_dir:
        known_faces = load_known_faces(known_faces_dir)

    all_files = []
    for root, _, files in os.walk(source_dir):
        for fn in files:
            all_files.append(os.path.join(root, fn))

    total = len(all_files)
    moved = 0
    duplicates = 0

    start = time.time()
    for fp in tqdm(all_files, desc='Processing files', unit='file'):
        try:
            cat = 'Family'
            if classify:
                cat = classify_file(fp, model, preprocess, known_faces)

            ok, result_path, meta = organize_and_move_file(fp, dest_dir, cat, hash_dict, dry_run, known_faces)
            if ok:
                if result_path == 'Duplicate':
                    duplicates += 1
                else:
                    moved += 1
            else:
                if result_path == 'Duplicate':
                    duplicates += 1
        except Exception as e:
            logging.error(f"[PROCESS] Error processing {fp}: {e}")

    elapsed = time.time() - start
    logging.info('[SUMMARY] Processing complete')
    logging.info(f"Total files: {total}")
    logging.info(f"Moved: {moved}")
    logging.info(f"Duplicates: {duplicates}")
    logging.info(f"Elapsed seconds: {elapsed:.2f}")

    if json_path:
        save_index_to_json(hash_dict, json_path)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description='Scan and organize photos and videos')
    p.add_argument('--source', '-s', required=True)
    p.add_argument('--dest', '-d', required=True)
    p.add_argument('--json', '-j', help='Path to output JSON index (default: <dest>/media_index.json)')
    p.add_argument('--classify', action='store_true', help='Enable classification')
    p.add_argument('--detect-contents', action='store_true', help='Enable image classification (ImageNet)')
    p.add_argument('--known-faces', help='Directory with images of known faces (filename -> person name)')
    p.add_argument('--dry-run', action='store_true')
    p.add_argument('--verbose', '-v', action='store_true')

    args = p.parse_args()
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    json_path = args.json if args.json else os.path.join(args.dest, 'media_index.json')

    scan_and_process(args.source, args.dest, args.classify, args.detect_contents, args.dry_run, json_path, args.known_faces)
# Function to save index to JSON file
def save_index_to_json(hash_dict: dict, index_path: str):
    try:
        logging.info(f"[JSON_INDEX] Creating JSON index from {len(hash_dict)} files")
        index_output = {}
        for file_hash, metadata in hash_dict.items():
            index_output[file_hash] = {
                'original_path': metadata['original_path'],
                'file_size': metadata['file_size'],
                'category': metadata['category'],
                'date': metadata['date'],
                'destination_path': metadata['destination_path'],
                'duplicates': metadata.get('duplicates', [])
            }
        
        os.makedirs(os.path.dirname(index_path) or '.', exist_ok=True)
        with open(index_path, 'w') as f:
            json.dump(index_output, f, indent=2, default=str)
        logging.info(f"[JSON_INDEX] ✓ Index saved to {index_path}")
    except Exception as e:
        logging.error(f"[JSON_INDEX] Failed to save index: {e}")

# Main function to scan source directory and process files
def scan_and_process(source_dir: str, dest_dir: str, classify: bool = True,
                     detect_contents: bool = True, dry_run: bool = False,
                     json_path: Optional[str] = None):
        # Setup logging for this run
        setup_logging(dest_dir)
        logging.info("=" * 80)
        logging.info(f"PhotoSorter Started - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logging.info("=" * 80)
        logging.info(f"Source directory: {source_dir}")
        logging.info(f"Destination directory: {dest_dir}")
        logging.info(f"Classification enabled: {classify}")
        logging.info(f"Content detection enabled: {detect_contents}")
        logging.info(f"Dry run mode: {dry_run}")
        logging.info("=" * 80)
        hash_dict = {}
        model = None
        preprocess = None
    
        if classify and detect_contents:
            try:
                logging.info("[MODEL_LOADING] Loading ResNet50 ImageNet model...")
                model = resnet50(weights=ResNet50_Weights.IMAGENET1K_V1)
                model.eval()
                preprocess = ResNet50_Weights.IMAGENET1K_V1.transforms()
                logging.info("[MODEL_LOADING] ✓ Model loaded successfully")
            except Exception as e:
                logging.warning(f"[MODEL_LOADING] ✗ Failed to load image classification model: {e}")
    
        logging.info(f"[SCANNING] Scanning source directory for files...")
        all_files = []
        for root, _, files in os.walk(source_dir):
            for file in files:
                all_files.append(os.path.join(root, file))
    
        total_files = len(all_files)
        logging.info(f"[SCANNING] ✓ Found {total_files} files to process")
        moved_count = 0
        duplicate_count = 0
    
        start_time = time.time()
        logging.info("=" * 80)
        logging.info("[PROCESSING] Starting file processing...")
        logging.info("=" * 80)
        for file_path in tqdm(all_files, desc="Processing files", unit="file"):
            category = "Family"
            if classify:
                category = classify_file(file_path, model, preprocess)
            
            moved, result_path, metadata = organize_and_move_file(file_path, dest_dir, category, hash_dict, dry_run)
            if moved:
                moved_count += 1
            else:
                duplicate_count += 1
    
        elapsed_time = time.time() - start_time
        logging.info("=" * 80)
        logging.info("[SUMMARY] PhotoSorter Processing Complete")
        logging.info("=" * 80)
        logging.info(f"[SUMMARY] Total files processed: {total_files}")
        logging.info(f"[SUMMARY] Files moved/copied: {moved_count}")
        logging.info(f"[SUMMARY] Duplicates detected: {duplicate_count}")
        logging.info(f"[SUMMARY] Processing time: {elapsed_time:.2f} seconds")
        logging.info(f"[SUMMARY] Average time per file: {(elapsed_time/total_files if total_files > 0 else 0):.3f} seconds")
        logging.info("=" * 80)
        
        # Save index to JSON if path provided
        if json_path:
            save_index_to_json(hash_dict, json_path)
        
        logging.info(f"PhotoSorter finished at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logging.info("=" * 80)
# Entry point
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scan and organize photos and videos.")
    parser.add_argument('--source', '-s', required=True, help="Source directory to scan")
    parser.add_argument('--dest', '-d', required=True, help="Destination directory to organize files into")
    parser.add_argument('--json', '-j', help="Path to save JSON index file (default: <dest>/media_index.json)")
    parser.add_argument('--classify', action='store_true', help="Enable classification into HouseExtension, WhatsappTexts, Family")
    parser.add_argument('--detect-contents', action='store_true', help="Enable content-based detection using image classification")
    parser.add_argument('--dry-run', action='store_true', help="Perform a dry run without moving files")
    parser.add_argument('--verbose', '-v', action='store_true', help="Enable verbose logging")
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Set default JSON path if not provided
    json_path = args.json if args.json else os.path.join(args.dest, 'media_index.json')
    
    scan_and_process(args.source, args.dest, args.classify, args.detect_contents, args.dry_run, json_path)    
    