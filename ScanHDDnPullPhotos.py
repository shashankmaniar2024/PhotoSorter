# """Scan a source tree for photos/videos, compute hashes, save metadata, and
# copy unique files into a YYYY/MM/DD tree. Duplicates go to
# YYYY/MM/DD/duplicates and are renamed to filename_hash.ext.

# Usage examples:
#   python ScanHDDnPullPhotos.py --source "D:\\" --dest "C:\\Photos" --json "C:\\Photos\\photo_data.json"
#   python ScanHDDnPullPhotos.py --source "C:\\Users\\Me\\" --dest ".\\out" --dry-run --verbose
# """

# import argparse
# import hashlib
# import json
# import logging
# import os
# import shutil
# import stat
# import sys
# import time
# from datetime import datetime
# import multiprocessing

# try:
#     from PIL import Image
#     from PIL.ExifTags import TAGS
#     PIL_AVAILABLE = True
# except Exception:
#     PIL_AVAILABLE = False

# try:
#     from tqdm import tqdm
#     TQDM_AVAILABLE = True
# except Exception:
#     TQDM_AVAILABLE = False

# # Optional: try to import torch/torchvision for content detection (ImageNet labels)
# try:
#     import torch
#     import torchvision.transforms as T
#     import torchvision.models as models
#     TORCH_AVAILABLE = True
# except Exception:
#     TORCH_AVAILABLE = False

# try:
#     import pytesseract
#     TESSERACT_AVAILABLE = True
# except Exception:
#     TESSERACT_AVAILABLE = False

# try:
#     import cv2
#     CV2_AVAILABLE = True
# except Exception:
#     CV2_AVAILABLE = False

# PHOTO_EXTS = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.heic'}
# VIDEO_EXTS = {'.mp4', '.mov', '.avi', '.mkv'}
# CHUNK_SIZE = 8192

# # Keywords used to detect photos related to a house extension/building work.
# HOUSE_EXTENSION_KEYWORDS = {
#     'house', 'extension', 'construction', 'renovation', 'building', 'site', 'works'
# }

# # Additional ImageNet label tokens that likely indicate construction/house extension scenes
# HOUSE_LABEL_TOKENS = {
#     'construction', 'site', 'scaffold', 'hardhat', 'hard hat', 'brick', 'concrete', 'bulldozer', 'excavator',
#     'trench', 'dumptruck', 'crane', 'cement', 'mortar'
# }


# def compute_file_hash(file_path, algorithm='sha256'):
#     h = hashlib.new(algorithm)
#     with open(file_path, 'rb') as f:
#         for chunk in iter(lambda: f.read(CHUNK_SIZE), b''):
#             h.update(chunk)
#     return h.hexdigest()


# def is_media(filename):
#     _, ext = os.path.splitext(filename.lower())
#     return ext in PHOTO_EXTS or ext in VIDEO_EXTS


# def _exif_get_date(file_path):
#     if not PIL_AVAILABLE:
#         return None
#     try:
#         img = Image.open(file_path)
#         exif = img._getexif()
#         if not exif:
#             return None
#         for tag_id, value in exif.items():
#             tag = TAGS.get(tag_id, tag_id)
#             if tag in ('DateTimeOriginal', 'DateTime'):
#                 # format: "YYYY:MM:DD HH:MM:SS"
#                 try:
#                     return datetime.strptime(value, '%Y:%m:%d %H:%M:%S')
#                 except Exception:
#                     return None
#     except Exception:
#         return None


# def file_date(file_path):
#     """Return a datetime for the file: prefer EXIF for images, otherwise use mtime."""
#     # Try EXIF for photos
#     _, ext = os.path.splitext(file_path.lower())
#     if ext in PHOTO_EXTS:
#         d = _exif_get_date(file_path)
#         if d:
#             return d
#     # Fallback to mtime
#     try:
#         mtime = os.path.getmtime(file_path)
#         return datetime.fromtimestamp(mtime)
#     except Exception:
#         return datetime.now()


# def _matches_house_extension(path, name):
#     """Return True if filename or path looks like building/house extension photos."""
#     combined = (path + ' ' + name).lower()
#     for kw in HOUSE_EXTENSION_KEYWORDS:
#         if kw in combined:
#             return True
#     return False


# def safe_copy(src, dst_dir, rename_to=None, dry_run=False):
#     os.makedirs(dst_dir, exist_ok=True)
#     if rename_to:
#         dst = os.path.join(dst_dir, rename_to)
#     else:
#         dst = os.path.join(dst_dir, os.path.basename(src))
#     if dry_run:
#         logging.info("DRY RUN: would copy %s -> %s", src, dst)
#         return dst
#     shutil.copy2(src, dst)
#     return dst


# def _init_image_classifier():
#     """Initialize a pretrained torchvision model and labels if available.

#     Returns (model, labels) or (None, None) if torch/torchvision isn't available.
#     """
#     if not TORCH_AVAILABLE:
#         return None, None
#     try:
#         model = models.resnet50(pretrained=True)
#         model.eval()
#         # load imagenet class names from online source (cached locally)
#         labels_path = os.path.join(os.path.expanduser('~'), '.cache', 'photosorter_imagenet_classes.txt')
#         if not os.path.exists(labels_path):
#             try:
#                 import urllib.request
#                 url = 'https://raw.githubusercontent.com/pytorch/hub/master/imagenet_classes.txt'
#                 os.makedirs(os.path.dirname(labels_path), exist_ok=True)
#                 urllib.request.urlretrieve(url, labels_path)
#             except Exception:
#                 # fallback: leave labels as None; we'll return numeric indices
#                 labels = None
#                 return model, labels
#         with open(labels_path, 'r', encoding='utf-8') as f:
#             labels = [line.strip() for line in f.readlines()]
#         return model, labels
#     except Exception:
#         return None, None


# def _detect_image_contents(image_path, model, labels, topk=5):
#     """Return topk ImageNet labels and scores for the image, or None if unavailable."""
#     if model is None:
#         return None
#     try:
#         img = Image.open(image_path).convert('RGB')
#     except Exception:
#         return None
#     # Preprocess
#     preprocess = T.Compose([
#         T.Resize(256),
#         T.CenterCrop(224),
#         T.ToTensor(),
#         T.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
#     ])
#     input_tensor = preprocess(img).unsqueeze(0)
#     try:
#         with torch.no_grad():
#             outputs = model(input_tensor)
#             probs = torch.nn.functional.softmax(outputs[0], dim=0)
#             topk_vals, topk_idx = torch.topk(probs, topk)
#             result = []
#             for v, idx in zip(topk_vals.tolist(), topk_idx.tolist()):
#                 label = labels[idx] if labels and idx < len(labels) else str(idx)
#                 result.append({'label': label, 'score': float(v)})
#             return result
#     except Exception:
#         return None


# def _is_house_extension_by_labels(label_list):
#     """Return True if any of the detected labels strongly indicate construction/site."""
#     if not label_list:
#         return False
#     for item in label_list:
#         lab = item.get('label', '').lower()
#         for token in HOUSE_LABEL_TOKENS:
#             if token in lab:
#                 return True
#     return False


# def _detect_ocr_text(image_path):
#     """Return detected text (str) or empty string. Requires pytesseract and Tesseract installed."""
#     if not TESSERACT_AVAILABLE:
#         return ''
#     try:
#         img = Image.open(image_path)
#         text = pytesseract.image_to_string(img)
#         return text or ''
#     except Exception:
#         return ''


# # Globals for worker processes
# WORKER_MODEL = None
# WORKER_LABELS = None
# WORKER_DETECT = False
# WORKER_CLASSIFY = False


# def _worker_init(detect_contents_flag, classify_flag):
#     """Initializer for worker processes: sets flags and initializes model if needed."""
#     global WORKER_MODEL, WORKER_LABELS, WORKER_DETECT, WORKER_CLASSIFY
#     WORKER_DETECT = bool(detect_contents_flag)
#     WORKER_CLASSIFY = bool(classify_flag)
#     if WORKER_DETECT and TORCH_AVAILABLE:
#         WORKER_MODEL, WORKER_LABELS = _init_image_classifier()


# def _process_file_worker(file_path):
#     """Worker function: compute hash, date, size, optionally OCR and label detection, and category.

#     Returns a serializable dict with keys: path, hash, date_ts, size, is_image, labels, ocr_text, category
#     """
#     global WORKER_MODEL, WORKER_LABELS, WORKER_DETECT, WORKER_CLASSIFY
#     try:
#         file_hash = compute_file_hash(file_path)
#     except Exception:
#         return None
#     try:
#         mtime = os.path.getmtime(file_path)
#     except Exception:
#         mtime = time.time()
#     try:
#         size = os.path.getsize(file_path)
#     except Exception:
#         size = None

#     _, ext = os.path.splitext(file_path.lower())
#     is_image = ext in PHOTO_EXTS

#     labels_detected = None
#     ocr_text = ''
#     category = None

#     if WORKER_CLASSIFY:
#         # For videos, try to extract a frame if OpenCV is available
#         tmp_img_path = None
#         if not is_image and CV2_AVAILABLE:
#             try:
#                 vidcap = cv2.VideoCapture(file_path)
#                 length = int(vidcap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
#                 target = max(0, length // 2)
#                 vidcap.set(cv2.CAP_PROP_POS_FRAMES, target)
#                 success, frame = vidcap.read()
#                 vidcap.release()
#                 if success:
#                     from PIL import Image as PILImage
#                     import numpy as np
#                     frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
#                     tmp_img = PILImage.fromarray(frame_rgb)
#                     # write to temp file
#                     import tempfile
#                     tf = tempfile.NamedTemporaryFile(delete=False, suffix='.jpg')
#                     tmp_img.save(tf.name, format='JPEG')
#                     tmp_img_path = tf.name
#             except Exception:
#                 tmp_img_path = None

#         # OCR detection
#         if TESSERACT_AVAILABLE:
#             try:
#                 if is_image:
#                     ocr_text = _detect_ocr_text(file_path) or ''
#                 elif tmp_img_path:
#                     ocr_text = _detect_ocr_text(tmp_img_path) or ''
#             except Exception:
#                 ocr_text = ''

#         # Label detection
#         if WORKER_DETECT and TORCH_AVAILABLE:
#             try:
#                 if is_image:
#                     labels_detected = _detect_image_contents(file_path, WORKER_MODEL, WORKER_LABELS, topk=5)
#                 elif tmp_img_path:
#                     labels_detected = _detect_image_contents(tmp_img_path, WORKER_MODEL, WORKER_LABELS, topk=5)
#             except Exception:
#                 labels_detected = None

#         # Decide category: OCR -> house-labels -> Family
#         if (is_image or tmp_img_path) and ocr_text and sum(1 for c in ocr_text if c.isalnum()) > 20:
#             category = 'WhatsappTexts'
#         elif _is_house_extension_by_labels(labels_detected):
#             category = 'HouseExtension'
#         else:
#             category = 'Family'

#         # cleanup tmp image file
#         if 'tmp_img_path' in locals() and locals().get('tmp_img_path'):
#             try:
#                 os.unlink(tmp_img_path)
#             except Exception:
#                 pass

#     return {
#         'path': file_path,
#         'hash': file_hash,
#         'date_ts': mtime,
#         'size': size,
#         'is_image': is_image,
#         'labels': labels_detected,
#         'ocr_text': ocr_text,
#         'category': category
#     }


# def organize_media(source_dir, dest_dir, json_path=None, dry_run=False, verbose=False, detect_contents=False, classify=True):
#     if verbose:
#         logging.getLogger().setLevel(logging.INFO)

#     media_index = {}
#     total = 0
#     skipped = 0
#     # Initialize classifier if requested
#     classifier_model = None
#     classifier_labels = None
#     if detect_contents:
#         classifier_model, classifier_labels = _init_image_classifier()
#     # Build list of media file paths
#     file_paths = []
#     for root, _, files in os.walk(source_dir):
#         for name in files:
#             if is_media(name):
#                 file_paths.append(os.path.join(root, name))
#             else:
#                 skipped += 1

#     total = len(file_paths)
#     progress = None
#     if TQDM_AVAILABLE:
#         progress = tqdm(total=total, desc='Processing files', unit='file')

#     # Process files in parallel to compute hashes, dates, OCR and labels
#     results = []
#     cpu_count = max(1, multiprocessing.cpu_count() - 1)
#     try:
#         with multiprocessing.Pool(processes=cpu_count, initializer=_worker_init, initargs=(detect_contents, classify)) as pool:
#             for res in pool.imap_unordered(_process_file_worker, file_paths):
#                 results.append(res)
#                 if progress:
#                     progress.update(1)
#     except Exception:
#         # fallback to sequential processing
#         for fp in file_paths:
#             res = _process_file_worker(fp)
#             results.append(res)
#             if progress:
#                 progress.update(1)

#     # Now handle file copies and build the media_index in the main process
#     for res in results:
#         if not res:
#             continue
#         src_path = res['path']
#         file_hash = res['hash']
#         dt = datetime.fromtimestamp(res.get('date_ts', time.time()))
#         year = f"{dt.year:04d}"
#         month = f"{dt.month:02d}"
#         day = f"{dt.day:02d}"
#         labels_detected = res.get('labels')
#         category = res.get('category') or 'Family'

#         entry = media_index.get(file_hash)
#         if not entry:
#             date_str = f"{year}/{month}/{day}"
#             media_index[file_hash] = {
#                 'original_path': src_path,
#                 'date': date_str,
#                 'size': res.get('size'),
#                 'duplicates': [],
#                 'projects': [],
#                 'labels': labels_detected,
#                 'category': category
#             }
#             dest_path_dir = os.path.join(dest_dir, year, month, day)
#             safe_copy(src_path, dest_path_dir, dry_run=dry_run)
#             logging.info("Copied: %s -> %s", src_path, dest_path_dir)
#             # Collate into category-specific folder for HouseExtension and WhatsappTexts
#             try:
#                 if classify and category in ('HouseExtension', 'WhatsappTexts'):
#                     collate_dir = os.path.join(dest_dir, category, year, month, day)
#                     safe_copy(src_path, collate_dir, dry_run=dry_run)
#                     media_index[file_hash]['projects'].append(category)
#                     logging.info("Also collated to %s: %s", category, collate_dir)
#             except Exception:
#                 logging.debug("Collation failed for %s", src_path)
#         else:
#             # Duplicate handling
#             media_index[file_hash]['duplicates'].append(src_path)
#             dest_dup_dir = os.path.join(dest_dir, year, month, day, 'duplicates')
#             name_no_ext, ext = os.path.splitext(os.path.basename(src_path))
#             safe_name = f"{name_no_ext}_{file_hash}{ext}"
#             safe_copy(src_path, dest_dup_dir, rename_to=safe_name, dry_run=dry_run)
#             logging.info("Duplicate copied: %s -> %s", src_path, dest_dup_dir)
#             # Collate duplicate into category folder if applicable
#             try:
#                 dup_category = media_index[file_hash].get('category') if classify else None
#                 if classify and dup_category in ('HouseExtension', 'WhatsappTexts'):
#                     collate_dup_dir = os.path.join(dest_dir, dup_category, year, month, day, 'duplicates')
#                     safe_copy(src_path, collate_dup_dir, rename_to=safe_name, dry_run=dry_run)
#                     if dup_category not in media_index[file_hash]['projects']:
#                         media_index[file_hash]['projects'].append(dup_category)
#                     logging.info("Also collated duplicate to %s: %s", dup_category, collate_dup_dir)
#             except Exception:
#                 logging.debug("Collation failed for duplicate %s", src_path)
#         # Ensure labels are recorded
#         if labels_detected and not media_index[file_hash].get('labels'):
#             media_index[file_hash]['labels'] = labels_detected

#     # Write JSON
#     if not json_path:
#         json_path = os.path.join(dest_dir, 'media_index.json')
#     if dry_run:
#         logging.info("DRY RUN: would write JSON to %s (entries: %d)", json_path, len(media_index))
#     else:
#         try:
#             os.makedirs(os.path.dirname(json_path) or '.', exist_ok=True)
#             with open(json_path, 'w', encoding='utf-8') as jf:
#                 json.dump(media_index, jf, indent=2)
#             logging.info("Wrote index to %s (entries: %d)", json_path, len(media_index))
#         except Exception as e:
#             logging.error("Failed to write JSON %s: %s", json_path, e)

#     if TQDM_AVAILABLE and progress:
#         progress.close()

#     return {
#         'scanned': total,
#         'skipped': skipped,
#         'unique_hashes': len(media_index),
#         'json': json_path
#     }


# def main(argv=None):
#     parser = argparse.ArgumentParser(description='Scan and organize photos/videos by date and hash')
#     parser.add_argument('--source', '-s', required=True, help='Source directory to scan')
#     parser.add_argument('--dest', '-d', required=True, help='Destination base directory')
#     parser.add_argument('--json', '-j', help='Path to write JSON index (default: <dest>/media_index.json)')
#     parser.add_argument('--dry-run', action='store_true', help='Do not actually copy files or write JSON')
#     parser.add_argument('--verbose', '-v', action='store_true', help='Verbose logging')
#     parser.add_argument('--hash', default='sha256', help='Hash algorithm to use (default sha256)')
#     parser.add_argument('--detect-contents', action='store_true', help='Run optional ImageNet-based content detection (requires torch/torchvision)')
#     parser.add_argument('--classify', action='store_true', help='Classify media into HouseExtension / WhatsappTexts / Family (uses OCR and/or label detection)')
#     args = parser.parse_args(argv)

#     logging.basicConfig(level=logging.INFO if args.verbose else logging.WARNING, format='%(levelname)s: %(message)s')

#     # Validate source
#     if not os.path.isdir(args.source):
#         logging.error('Source is not a directory: %s', args.source)
#         sys.exit(2)

#     # Set algorithm (only used if compute_file_hash supports it)
#     # NOTE: current compute_file_hash supports any algorithm name supported by hashlib.new
#     try:
#         hashlib.new(args.hash)
#     except Exception:
#         logging.error('Unsupported hash algorithm: %s', args.hash)
#         sys.exit(3)

#     # Delegate
#     result = organize_media(args.source, args.dest, json_path=args.json, dry_run=args.dry_run, verbose=args.verbose, detect_contents=args.detect_contents, classify=args.classify)
#     logging.info('Result: %s', result)


# if __name__ == '__main__':
#     main()


