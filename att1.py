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

from logger import setup_logging
from face_detector import face_identifier
from file_Info import fileInfo
from file_cache import file_cache

def scan_and_process(source_dir: str, dest_dir: str, classify: bool = True,
                     detect_contents: bool = True, dry_run: bool = False,
                     index_path: Optional[str] = None):
        # Setup logging for this run
        setup_logging(dest_dir)
        logging.info("=" * 80)
        logging.info(f"PhotoSorter Started - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logging.info("=" * 80)
        log_startup_info(source_dir, dest_dir, classify, detect_contents, dry_run)
        logging.info("=" * 80)
        hash_dict = {}
        model = None
        preprocess = None
    
        # if classify and detect_contents:
        #     try:
        #         logging.info("[MODEL_LOADING] Loading ResNet50 ImageNet model...")
        #         model = resnet50(weights=ResNet50_Weights.IMAGENET1K_V1)
        #         model.eval()
        #         preprocess = ResNet50_Weights.IMAGENET1K_V1.transforms()
        #         logging.info("[MODEL_LOADING] ✓ Model loaded successfully")
        #     except Exception as e:
        #         logging.warning(f"[MODEL_LOADING] ✗ Failed to load image classification model: {e}")
    
        # logging.info(f"[SCANNING] Scanning source directory for files...")
        # start_time = time.time()
        # all_files = []
        # for root, _, files in os.walk(source_dir):
        #     for file in files:
        #         all_files.append(os.path.join(root, file))
    
        # total_files = len(all_files)
        # logging.info(f"[SCANNING] ✓ Found {total_files} files to process")
        # moved_count = 0
        # duplicate_count = 0
        # logging.info("=" * 80)
        # logging.info("[PROCESSING] Starting file processing...")
        # logging.info("=" * 80)
        # for file_path in tqdm(all_files, desc="Processing files", unit="file"):
        #     category = "Family"
        #     if classify:
        #         category = classify_file(file_path, model, preprocess)
        #     moved, result_path, metadata = organize_and_move_file(file_path, dest_dir, category, hash_dict, dry_run)
        #     if moved:
        #         moved_count += 1
        #     else:
        #         duplicate_count += 1
    
        # elapsed_time = time.time() - start_time
        # log_processing_summary(total_files, moved_count, duplicate_count, elapsed_time)  
        # # Save index to JSON if path provided
        # if index_path:
        #     save_index_to_json(hash_dict, index_path)
        
        # logging.info(f"PhotoSorter finished at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        # logging.info("=" * 80)


# Entry point
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scan and organize photos and videos.")
    parser.add_argument('--source', '-s', required=True, help="Source directory to scan")
    parser.add_argument('--dest', '-d', required=True, help="Destination directory to organize files into")
    parser.add_argument('--idx', '-i', help="Path to save JSON index file (default: <dest>/media_index.json)")
    parser.add_argument('--classify', action='store_true', help="Enable classification into HouseExtension, WhatsappTexts, Family")
    parser.add_argument('--detect-contents', action='store_true', help="Enable content-based detection using image classification")
    parser.add_argument('--dry-run', action='store_true', help="Perform a dry run without moving files")
    parser.add_argument('--verbose', '-v', action='store_true', help="Enable verbose logging")
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Set default JSON path if not provided
    index_path =  os.path.join(args.dest, 'media_index.json')
    
    scan_and_process(args.source, args.dest, args.classify, args.detect_contents, args.dry_run, index_path)    
    