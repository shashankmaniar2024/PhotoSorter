# PhotoSorter — Scan & Organize Photos/Videos

This repository contains `ScanHDDnPullPhotos.py`, a CLI tool that scans a source directory for photos and videos, classifies them into three categories by **content** (HouseExtension, WhatsappTexts, Family), computes file hashes to detect duplicates, and organizes files accordingly. Family photos are organized by date (YYYY/MM/DD); HouseExtension and WhatsappTexts are copied into category-specific folders. Duplicates are renamed with a file hash suffix.

## Features
- **Content-based classification (default enabled):**
  - `WhatsappTexts`: images with legible text (detected via OCR with pytesseract)
  - `HouseExtension`: construction/building-related media (detected via ImageNet label matching)
  - `Family`: everything else
- **Multiprocessing**: parallelizes hashing, OCR, and label detection across CPU cores for faster processing of large collections
- Scans recursively for common photo/video extensions (jpg, png, mp4, mov, avi, mkv, ...)
- Computes file hashes (default `sha256`) to identify duplicates
- Uses EXIF `DateTimeOriginal` for image dates when available (Pillow), otherwise falls back to file modification time
- **Organization by category:**
  - Family photos: `DEST/YYYY/MM/DD/` and `DEST/YYYY/MM/DD/duplicates/`
  - HouseExtension & WhatsappTexts: `DEST/CATEGORY/` (no date subfolders) and duplicates into `.../duplicates/`
- Produces a JSON index mapping hash → metadata, category, and duplicates (default: `DEST/media_index.json`)
- `--dry-run` and `--verbose` flags for safe testing
- Progress bar (when tqdm installed) showing files processed in real time

## Classification (HouseExtension / WhatsappTexts / Family)

The script classifies media by **content only** (not filename or EXIF metadata) into three categories by default:

- **`WhatsappTexts`**: images containing legible text (>20 alphanumeric characters). Detected via OCR (pytesseract + Tesseract engine). Organized into `DEST/WhatsappTexts/` (no date subfolders).
- **`HouseExtension`**: construction/building-related media. Detected via ImageNet label matching (when `--detect-contents` is supplied). Videos are analyzed by extracting their middle frame. Organized into `DEST/HouseExtension/` (no date subfolders).
- **`Family`**: everything else. Organized into `DEST/YYYY/MM/DD/` by photo date.

Classification is **enabled by default**. The decision tree:
1. Run OCR (if pytesseract + Tesseract are installed) → if substantial text found, category = `WhatsappTexts`
2. Run ImageNet label detection (if `--detect-contents` is supplied and torch/torchvision are installed) → if construction-related labels match, category = `HouseExtension`
3. Otherwise → category = `Family`

Duplicates are organized in the same category folder as their original file.

**Example runs:**

```powershell
# Dry-run with full classification (OCR + label detection)
python ScanHDDnPullPhotos.py --source "E:\Test" --dest "E:\Output" --dry-run --verbose --detect-contents

# Real run (classification enabled by default)
python ScanHDDnPullPhotos.py --source "E:\SourcePhotos" --dest "E:\Organized"

# Classification with OCR only (no label detection)
python ScanHDDnPullPhotos.py --source "E:\SourcePhotos" --dest "E:\Organized"
```

**Notes on OCR and Tesseract:**

- Installing the Python wrapper: `pip install pytesseract` (already included in `requirements.txt`).
- You must also install the Tesseract engine on your system:
  - **Windows**: install from https://github.com/tesseract-ocr/tesseract/releases and add to PATH
  - **macOS**: `brew install tesseract`
  - **Linux**: `sudo apt install tesseract-ocr` (or your distro's package manager)

**Notes on label-based detection (ImageNet):**

- Requires `--detect-contents` flag and working `torch`/`torchvision` install (see install instructions below).
- The script uses a pretrained ResNet50 model and matches predicted labels against construction-related tokens (e.g., "brick", "construction", "scaffold").
- **Videos**: the script extracts a representative frame (middle of the video) and analyzes that frame if OpenCV is installed; otherwise videos default to `Family` classification.
- **Performance**: label detection can be slow on CPU for large collections. Use multiprocessing (enabled by default) to speed up batch processing.

## New / Recent Behavior
- Progress display: when `tqdm` is installed the script shows a progress bar while scanning and copying files (install `tqdm` to enable this). This makes it easier to monitor large runs.
- Project collation: files that look like they belong to a building/house extension project are automatically collated into `DEST/HouseExtension/YYYY/MM/DD/` (duplicates go into `.../duplicates/`). Detection is heuristic (filename/path keyword matching — see "HouseExtension detection" below). Matched files are also recorded in the JSON index under the `projects` array for the file's hash.

## HouseExtension detection
The script uses a simple keyword-based heuristic to detect building-work / house-extension photos. By default the keywords are: `house`, `extension`, `construction`, `renovation`, `building`, `site`, `works`. The detection scans the filename and its source path (case-insensitive). If a match is found the file is:

- copied to the normal date-based location `DEST/YYYY/MM/DD/`
- additionally copied to `DEST/HouseExtension/YYYY/MM/DD/` (or `.../duplicates/` for duplicates)
- the JSON index entry for that hash gets a `projects` list containing `"HouseExtension"`

If you want different keywords or behavior, edit the `HOUSE_EXTENSION_KEYWORDS` set near the top of `ScanHDDnPullPhotos.py`, or ask me to add a CLI-configurable keywords file.

## Classification (HouseExtension / WhatsappTexts / Family)
The script classifies media by content (not filename or EXIF) into three categories by default:

- `HouseExtension`: construction/building related media, detected via image-label heuristics
- `WhatsappTexts`: images that contain legible text, detected with OCR (pytesseract)
- `Family`: everything else; family photos are organized only by date (YYYY/MM/DD)

By default classification is enabled. The script uses OCR first (if `pytesseract` + Tesseract engine are installed) to detect text-heavy images (WhatsappTexts). If no text is found and `--detect-contents` is supplied with a working PyTorch/torchvision install, the script runs an ImageNet classifier and matches labels against construction-related tokens to detect `HouseExtension` media. If detection libraries are missing the script falls back to classifying as `Family`.

Example (dry-run):

```powershell
python ScanHDDnPullPhotos.py --source "E:\Test" --dest "E:\Output" --classify --detect-contents --dry-run --verbose
```

Notes on OCR and Tesseract:

- Installing the Python wrapper: `pip install pytesseract` (already included in `requirements.txt`).
- You must also install the Tesseract engine on your system:
	- Windows: install from https://github.com/tesseract-ocr/tesseract/releases and add to PATH
	- macOS: `brew install tesseract`
	- Linux: `sudo apt install tesseract-ocr` (or your distro's package manager)

Notes on label-based detection:

- The ImageNet classifier (ResNet50) is used when `--detect-contents` is provided and `torch`/`torchvision` are installed. This is optional but recommended for better `HouseExtension` detection.
- Video files: the script will attempt to extract a representative frame using OpenCV (`opencv-python`) if it's installed; otherwise videos default to `Family` category.

## Prerequisites

- Python 3.8+
- Highly recommended: create and activate a virtualenv

**Core dependencies (from `requirements.txt`):**

```powershell
python -m pip install -r requirements.txt
```

This installs:
- `Pillow` (for EXIF date parsing)
- `tqdm` (for progress bars)
- `pytesseract` (Python wrapper for OCR)

**Optional dependencies for enhanced detection:**

```powershell
# For ImageNet-based HouseExtension label detection:
python -m pip install torch torchvision

# For video frame extraction:
python -m pip install opencv-python
```

**Installation notes:**

- `torch` and `torchvision` can be large; use the official PyTorch installer at https://pytorch.org to select CPU or GPU versions for your system.
- If `torch` is not installed, the script skips `--detect-contents` and classifies based on OCR alone.
- If `opencv-python` is not installed, video frame extraction is skipped and videos default to `Family` category.
- If `pytesseract` or Tesseract engine is not installed, OCR is skipped.

The script gracefully handles missing optional dependencies.

## Usage

**Basic dry-run** (safe, no files copied):

```powershell
python ScanHDDnPullPhotos.py --source "D:\SourcePhotos" --dest "C:\Organized" --dry-run --verbose
```

**Real run** (classifies and organizes files):

```powershell
python ScanHDDnPullPhotos.py --source "D:\SourcePhotos" --dest "C:\Organized"
```

**With full detection** (OCR + ImageNet labels):

```powershell
python att2.py --source "E:\Test" --dest "E:\Output" --json "E:\Output\index.json" --detect-contents --classify
```

**Custom JSON index path:**

```powershell
python ScanHDDnPullPhotos.py -s "E:\Test" -d "E:\Output" -j "E:\Output\index.json" v
```

**Available CLI options:**

```
--source PATH              Source directory to scan (required)
--dest PATH                Destination directory (required)
--json PATH                JSON index output path (default: <dest>/media_index.json)
--dry-run                  Preview changes without copying files
--verbose                  Verbose logging output
--detect-contents          Run ImageNet label detection (requires torch/torchvision)
--hash ALGORITHM           Hash algorithm (default: sha256)
```

## Output JSON structure

Each entry in `media_index.json` is keyed by the file hash and includes:
- `original_path`: absolute path to the first-seen file
- `date`: `YYYY/MM/DD` extracted from EXIF or file mtime
- `size`: file size in bytes
- `category`: one of `Family`, `WhatsappTexts`, or `HouseExtension`
- `labels`: array of top-5 ImageNet labels with scores (if `--detect-contents` was used)
- `duplicates`: array of paths for duplicate files (same hash)
- `projects`: array of category names (e.g., `["WhatsappTexts"]` or `["HouseExtension"]`)

**Example JSON entry:**

```json
{
  "abc123def456": {
    "original_path": "D:\\SourcePhotos\\IMG_2024.jpg",
    "date": "2024/01/15",
    "size": 2048576,
    "category": "Family",
    "labels": null,
    "duplicates": [],
    "projects": []
  },
  "xyz789abc123": {
    "original_path": "D:\\SourcePhotos\\screenshot.png",
    "date": "2024/01/20",
    "size": 512000,
    "category": "WhatsappTexts",
    "labels": null,
    "duplicates": ["D:\\SourcePhotos\\Screenshot2.png"],
    "projects": ["WhatsappTexts"]
  }
}
```

## Notes & Recommendations
- Run with `--dry-run` first to verify destination paths and behavior.
- For large collections, consider running on a subset first and/or using a fast SSD for the destination.
- Back up the destination or test on a small copy before running at scale.
- The script uses `shutil.copy2` which preserves file metadata where possible.

## Notes & Recommendations
- Run with `--dry-run` first to verify destination paths and behavior.
- For large collections, consider running on a subset first and/or using a fast SSD for the destination.
- Back up the destination or test on a small copy before running at scale.
- The HouseExtension detection is a heuristic. If you want deterministic rules (e.g. rely on EXIF captions or a filename whitelist), I can add those.

## Next steps you might want me to do
- Add a `README` section about performance tuning (multiprocessing hashing)
- Add unit tests or a small sample dataset for integration testing
- Update the existing `Requirements.txt` (capitalized) to match `requirements.txt`

If you'd like, I can also:

- Add a CLI flag to enable/disable HouseExtension collation (e.g. `--no-collate-houseextension`).
- Make keywords configurable via a small JSON/YAML file.
- Add a short sample dataset and a test harness demonstrating a dry-run and the resulting JSON.

If you'd like, I can also run a local dry run on a small sample directory and show the generated JSON.
