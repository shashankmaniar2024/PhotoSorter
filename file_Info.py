from __future__ import annotations

from sqlalchemy import create_engine, Column, ForeignKey, Integer, String, DateTime, Table
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import Session, Mapped, mapped_column
#from sqlalchemy.orm import relation, sessionmaker

from typing import List

from sqlalchemy import ForeignKey
from sqlalchemy import Integer
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.orm import relationship
import configparser
from datetime import datetime   
from typing import Any
from typing import Dict
from typing import Type
import datetime
import decimal
import uuid
from sqlalchemy import types

Base = declarative_base()
# class Scans:
#     __tablename__ = 'Scans'
#     scan_id: Mapped[int] = mapped_column(primary_key=True)
#     start_time: Mapped[datetime] =mapped_column("StartTime", DateTime)
#     end_time: Mapped[datetime] =mapped_column("EndTime", DateTime)
#     source_path: Mapped[str] =mapped_column("SourcePath", String(255))
#     destination_path: Mapped[str] =mapped_column("DestinationPath", String(255))
#     status: Mapped[str] =mapped_column("Status", String(50))
#     folders: Mapped[List["ScanFolders"]] = relationship(back_populates="scan")
    
# class ScannedFolders:
#     __tablename__ = 'ScanFolders'
#     scan_folder_id = Column(int, primary_key=True)
#     scan_id = Column(int, ForeignKey('Scans.scan_id'))
#     folder_path = mapped_column("FolderPath", String(255))
#     number_of_files: mapped_column[int]
#     number_of_files_categorized: mapped_column[int]
#     number_of_files_duplicated: mapped_column[int]
#     files: Mapped[List["ScannedFiles"]] = relationship(back_populates="scan")  
#     scan = relationship("Scans", back_populates="folders")


# class ScannedFiles:
#     __tablename__ = 'ScannedFiles'
#     scan_file_id = Column(int, primary_key=True)
#     scan_folder_id = Column(int, ForeignKey('ScanFolders.scan_folder_id'))
#     file_name = mapped_column("fileName", String(255))
#     file_hash: Mapped[str] = mapped_column("FileHash", String(64),index=True)
#     file_path: Mapped[str] = mapped_column("FilePath", String(255)) 
#     category: Mapped["FileCategory"] = relationship("FileCategory")
#     file_date: Mapped[DateTime] = mapped_column("FileDate", DateTime)
#     is_duplicate: bool
#     scan_folder = relationship("ScanFolders", back_populates="files")
#     metadata: Mapped[List["FileMetadata"]] = relationship(back_populates="scan_file")


# class FileMetadata:
#     __tablename__ = 'FileMetadata'
#     file_metadata_id = Column(guid, primary_key=True)
#     attribute: str
#     value: str
    
# class FileCategory:
#     __tablename__ = 'FileCategories'
#     category_id = Column(int, primary_key=True)
#     category_name = mapped_column("CategoryName", String(100))
#     description = mapped_column("Description", String(255))


# class PhotoFileCache:
#     __tablename__ = 'PhotoFileCache'
#     photo_file_cache_id = Column(guid, primary_key=True)
#     file_name = mapped_column("FileName", String(255))
#     file_hash = Column(String(64), index=True)
#     file_path = mapped_column("FilePath", String(1000))
#     category: Mapped["FileCategory"] = relationship("FileCategory")


class Log(Base):
    __tablename__ = 'Logs'


    log_id = mapped_column(types.Uuid(),autoincrement=True, primary_key=True)
    timestamp = mapped_column("Timestamp", DateTime)
    level = mapped_column("Level", String(50))
    message = mapped_column("Message", String(2000))

class ExceptionLog(Base):
    __tablename__ = 'ExceptionLogs'
    exception_log_id = mapped_column(types.Uuid(),autoincrement=True, primary_key=  True)
    timestamp = mapped_column("Timestamp", DateTime)
    exception_type = mapped_column("ExceptionType", String(255),nullable=True)
    message = mapped_column("Message", String(2000),nullable=True)
    stack_trace = mapped_column("StackTrace", String,nullable=True)

    
#     id = Column(Integer, autoincrement=True, primary_key=True)
#     name = Column(String(50))
#     _parent_id = Column(Integer, ForeignKey('person.id'))
#     parent = relation('Person', remote_side=[id])
#     children = relation('Person', remote_side=[_parent_id], uselist=True)

#     def __repr__(self):
#         return f"<Person(id={self.id}, name='{self.name}'>)"

# class FileSchema(BaseModel):
#     fileName: str
#     filePath: str 
#     fileHash: str 

# class FileInfo:

# #  'original_path': metadata['original_path'],
# #                     'file_size': metadata['file_size'],
# #                     'category': metadata['category'],
# #                     'date': metadata['date'],
# #                     'destination_path': metadata['destination_path'],
# #                     'duplicates': metadata.get('duplicates', []





#     def get_video_date(file_path: str) -> Optional[datetime]:
#         # Best-effort: many video containers don't expose reliable timestamps via OpenCV
#         if not CV2_AVAILABLE:
#             return None
#         try:
#             cap = cv2.VideoCapture(file_path)
#             if cap.isOpened():
#                 # CAP_PROP_POS_MSEC is position of the current frame in milliseconds
#                 metadata = cap.get(cv2.CAP_PROP_POS_MSEC)
#                 if metadata and metadata > 0:
#                     return datetime.fromtimestamp(metadata / 1000.0)
#         except Exception as e:
#             logging.debug(f"Failed to get video date for {file_path}: {e}")
#         return None


#     def compute_file_hash(file_path: str) -> str:
#         h = hashlib.sha256()
#         with open(file_path, 'rb') as f:
#             for chunk in iter(lambda: f.read(8192), b''):
#                 h.update(chunk)
#         return h.hexdigest()


#     def get_image_date(file_path: str) -> Optional[datetime]:
#         try:
#             image = Image.open(file_path)
#             exif = image.getexif()
#             if exif:
#                 date_str = exif.get(36867) or exif.get(306)
#                 if date_str:
#                     return datetime.strptime(str(date_str), '%Y:%m:%d %H:%M:%S')
#         except Exception as e:
#             logging.debug(f"Failed to get EXIF date for {file_path}: {e}")
#         return None


# class fileClassifier():
#     def classify_file(file_path: str, model=None, preprocess=None, known_faces: Optional[Dict[str, Any]] = None) -> str:
#         ext = os.path.splitext(file_path)[1].lower()
#         is_image = ext in IMAGE_EXTENSIONS
#         is_video = ext in VIDEO_EXTENSIONS

#         image = None
#         if is_image:
#             try:
#                 image = Image.open(file_path)
#             except Exception:
#                 return 'Family'
#         elif is_video:
#             image = extract_video_frame(file_path)
#             if image is None:
#                 return 'Family'
#         else:
#             return 'Family'

#         if image is not None and contains_text(image, file_path):
#             return 'WhatsappTexts'

#         if model and preprocess and classify_image_content(image, file_path, model, preprocess, HOUSE_EXTENSION_KEYWORDS):
#             return 'HouseExtension'

#         return 'Family'
def get_connection_string():
    config = configparser.ConfigParser()
    config.read('config.ini')
    driver_name = '{ODBC Driver 18 for SQL Server}'
    server_name = config['DATABASE']['server']
    database_name =  config['DATABASE']['database']
    connection_string = f'Driver={driver_name};Server={server_name};Database={database_name};UID={config["DATABASE"]["username"]};PWD={config["DATABASE"]["password"]};' \
        'Encrypt=yes;TrustServerCertificate=no;Connection Timeout=30'
    return connection_string
if __name__ == "__main__":
    #engine = create_engine('sqlite:///photo_file_cache.db')
   
    engine = create_engine(f"mssql+pyodbc:///?odbc_connect={ get_connection_string()}")
    Base.metadata.create_all(engine)
    print("Database and tables created.")
    session = Session(engine)
    session.add(Log(timestamp=datetime.datetime.now(), level="INFO", message="Database initialized"))
    session.add(ExceptionLog(timestamp=datetime.datetime.now(), exception_type="None", message="No exceptions", stack_trace=""))    
    session.add(Log(timestamp=datetime.datetime.now(), level="INFO", message="Second log entry"))
    session.commit()