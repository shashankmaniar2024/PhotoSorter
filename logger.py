"""Logging helpers for PhotoSorter

Provides `setup_logging(output_folder)` to configure file-only logging to Process.log
inside the destination folder.
"""
import logging
import os


def setup_logging(output_folder: str):
    """Configure file-only logging to Process.log inside `output_folder`."""
    os.makedirs(output_folder, exist_ok=True)
    log_file = os.path.join(output_folder, 'Process.log')

    # Remove existing handlers
    for h in logging.root.handlers[:]:
        logging.root.removeHandler(h)

    file_handler = logging.FileHandler(log_file, mode='w', encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    fmt = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
    file_handler.setFormatter(fmt)

    logging.basicConfig(level=logging.DEBUG)
    logging.getLogger('').addHandler(file_handler)
    logging.info(f"Logging initialized. Log file: {log_file}")
