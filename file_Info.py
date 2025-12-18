class fileInfo:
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


class fileClassifier():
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