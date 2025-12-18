#Cache file to check if the file already exists in the cache.

class FileCache:
    def __init__(self,index_file_path):
        self.index_file_path = index_file_path
        hash_dict: dict=dict
    
    
    def IsDuplicateFile(file_name, metadata) -> bool:
        return True
    
    # Function to save index to JSON file
    def save_index_to_json( index_path: str):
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


if __name__ == "__main__":
    c = FileCache("C:\\Test")
    print(c.IsDuplicateFile())
