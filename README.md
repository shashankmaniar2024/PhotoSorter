# PhotoSorter — Scan & Organize Photos/Videos

This repository contains `ScanHDDnPullPhotos.py`, a small CLI tool that scans a source directory for photos and videos, computes file hashes to detect duplicates, and copies files into a destination directory organized by date (YYYY/MM/DD). Duplicates are copied into a `duplicates` subfolder and renamed to include the file hash.

## Features
- Scans recursively for common photo/video extensions (jpg, png, mp4, mov, ...)
- Computes file hashes (default `sha256`) to identify duplicates
- Uses EXIF `DateTimeOriginal` for image dates when available (requires Pillow), otherwise falls back to file modification time
- Copies unique files to `DEST/YYYY/MM/DD/`
- Copies duplicates to `DEST/YYYY/MM/DD/duplicates/` and renames them to `filename_hash.ext`
- Produces a JSON index mapping hash → metadata and duplicates (default: `DEST/media_index.json`)
- `--dry-run` and `--verbose` flags for safe testing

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
- Recommended: create and activate a virtualenv

Install the optional dependencies for EXIF parsing and progress bars:

```powershell
python -m pip install -r requirements.txt
```

`requirements.txt` currently lists:

- `Pillow` (for EXIF DateTimeOriginal parsing; optional)
- `tqdm` (for a progress bar during long runs; optional)

If you don't install `Pillow`, the script will still run but EXIF-based dates will not be used. If you don't install `tqdm`, the script falls back to logging without a progress bar.

## Usage

Basic dry run (safe, no files copied):

```powershell
python ScanHDDnPullPhotos.py --source "D:\" --dest "C:\Photos" --dry-run --verbose
```

Real run (copies files):

```powershell
python ScanHDDnPullPhotos.py --source "D:\CameraDump" --dest "C:\Photos"
```

If files match the HouseExtension keywords they will also be copied into `C:\Photos\HouseExtension\YYYY\MM\DD` (or the `duplicates` subfolder when applicable).

Custom JSON index path:

```powershell
python ScanHDDnPullPhotos.py -s "D:\PhotosRaw" -d "C:\Organized" -j "C:\Organized\index.json"
```

Change hash algorithm (must be supported by Python's `hashlib`):

```powershell
python ScanHDDnPullPhotos.py -s "D:\" -d "C:\Photos" --hash md5
```

## Output JSON structure

Each entry in the JSON index is keyed by the file hash and includes:
- `original_path`: path where the first-seen file lived
- `date`: `YYYY/MM/DD` used for organization
- `size`: file size in bytes
- `duplicates`: array of duplicate file paths (if any)

Additionally, entries may include:
- `projects`: array of project names the file was collated into (e.g. `{"projects": ["HouseExtension"]}`)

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
