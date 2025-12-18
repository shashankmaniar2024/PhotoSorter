#class to a) search for jpeg,mov,mp4,avi files in a directory tree and 
# b) Compute the file hash and metadata such as file size, date time etc.
# c) classify the file into 3 categories: Family & WhatsappTrash
# d) Identify duplicate file based on file hash from postgres database
# f) Move non duplicates files to desination folder in year/month/day structure. 
#           Create individual sub folder within  the day folder and move photos clicked Club photos clicked during the a period within 2-3 hours in the same folder 
# g) Move duplicate files to a within the duplicates folder in year/month/day/Duplicates structures folder structure similar to non duplicates.
# h) Create a index of all files with metadata and save to postgres database and json file.
#i) create log of all operations performed and store it in a log file and postgres logging table and output to console.
#j) Creat progress bar to show progress of file processing.

import json          

import os
import logging
from typing import Any, Dict, Optional
from PIL import Image
import torch
from torchvision.models import resnet50, ResNet50_Weights
import cv2
import hashlib
from datetime import datetime
from photo_categoriser import fileClassifier, IMAGE_EXTENSIONS, VIDEO_EXTENSIONS
from index_manager import save_index_to_json, format_index  
from file_Info import compute_file_hash, get_file_size, get_file_date
from tqdm import tqdm

class FileCollator:
    def __init__(self, source_dir: str, dest_dir: str, index_path: str):
        self.source_dir = source_dir
        self.dest_dir = dest_dir
        self.index_path = index_path
        self.hash_dict: Dict[str, Any] = {}
        self.model = None
        self.preprocess = None
        if torch and resnet50 and ResNet50_Weights:
            self.model = resnet50(weights=ResNet50_Weights.IMAGENET1K_V1)
            self.model.eval()
            self.preprocess = ResNet50_Weights.IMAGENET1K_V1.transforms()
    
    def check_duplicate(self, file_hash: str) -> bool:
        #check the file_has in the postgres database
        



    def process_files(self):
        for root, _, files in os.walk(self.source_dir):
            for file_name in tqdm(files, desc="Processing files"):
                file_path = os.path.join(root, file_name)
                ext = os.path.splitext(file_name)[1].lower()
                if ext not in IMAGE_EXTENSIONS and ext not in VIDEO_EXTENSIONS:
                    continue
                
                file_hash = compute_file_hash(file_path)
                if file_hash in self.hash_dict:
                    self.hash_dict[file_hash]['duplicates'].append(file_path)
                    continue
                
                file_size = get_file_size(file_path)
                file_date = get_file_date(file_path) or datetime.now()
                category = fileClassifier.classify_file(file_path, self.model, self.preprocess)
                
                dest_subdir = os.path.join(self.dest_dir, str(file_date.year), f"{file_date.month:02}", f"{file_date.day:02}")
                os.makedirs(dest_subdir, exist_ok=True)
                dest_path = os.path.join(dest_subdir, file_name)
                
                os.rename(file_path, dest_path)
                
                self.hash_dict[file_hash] = {
                    'original_path': file_path,
                    'file_size': file_size,
                    'category': category,
                    'date': file_date,
                    'destination_path': dest_path,
                    'duplicates': []
                }
        
        save_index_to_json(self.hash_dict, self.index_path)
if __name__ == "__main__":
    source_directory = "path_to_source_directory"
    destination_directory = "path_to_destination_directory"
    index_file_path = "path_to_index_file.json"
    
    collator = FileCollator(source_directory, destination_directory, index_file_path)
    collator.process_files()
