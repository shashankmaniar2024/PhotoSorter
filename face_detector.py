
try:
    import face_recognition
    FACE_RECOGNITION_AVAILABLE = True
except Exception:
    face_recognition = None
    FACE_RECOGNITION_AVAILABLE = False

class face_identifier:
    known_faces: Dict[str,Any]=dict[str,any]
    def __init__(self, faces_dir):
        known_faces=load_known_faces(faces_dir)
   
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

        def recognize_faces_in_image(image,  tolerance: float = 0.6) -> List[str]:
            #"""Return list of recognized names found in a PIL Image. Uses `face_recognition` if available."""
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


