"""Index manager utilities for PhotoSorter

Provides functions to produce and write the index (JSON) and (in future)
save/load to a database.
"""
from typing import Any, Dict
import json
import logging
import os


def format_index(hash_dict: Dict[str, Any]) -> Dict[str, Any]:
    """Create a serializable index dict from the internal hash_dict."""
    out = {}
    for h, meta in hash_dict.items():
        out[h] = {
            'original_path': meta.get('original_path'),
            'file_size': meta.get('file_size'),
            'category': meta.get('category'),
            'date': meta.get('date'),
            'destination_path': meta.get('destination_path'),
            'duplicates': meta.get('duplicates', []),
            'faces': meta.get('faces', [])
        }
    return out


def save_index_to_json(hash_dict: Dict[str, Any], index_path: str) -> None:
    """Write the index to `index_path` as JSON.

    Overwrites the file if it exists.
    """
    try:
        logging.info(f"[JSON] Writing index with {len(hash_dict)} entries to {index_path}")
        out = format_index(hash_dict)
        os.makedirs(os.path.dirname(index_path) or '.', exist_ok=True)
        with open(index_path, 'w', encoding='utf-8') as f:
            json.dump(out, f, indent=2, ensure_ascii=False, default=str)
        logging.info(f"[JSON] Index saved: {index_path}")
    except Exception as e:
        logging.error(f"[JSON] Failed to write index: {e}")
        raise
