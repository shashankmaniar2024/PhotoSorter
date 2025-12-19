#class to update cloud cache in Azure SQL Database
from sqlalchemy import create_engine, Table, Column, Integer, String, MetaData
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker
import urllib
import configparser
class DBHelper:
    def __init__(self):
        params = self.get_connection_string()

        self.engine = create_engine(f"mssql+pyodbc:///?odbc_connect={params}")
        self.metadata = MetaData()
        self.photos_table = Table(
            'photos', self.metadata,
            Column('id', Integer, primary_key=True),
            Column('file_hash', String, unique=True),
            Column('file_path', String),
            Column('cloud_url', String)
        )
        self.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)

    def get_connection_string(self):
        config = configparser.ConfigParser()
        config.read('config.ini')
        driver_name = '{ODBC Driver 18 for SQL Server}'
        server_name = config['DATABASE']['server']
        database_name =  config['DATABASE']['database']
        connection_string = f'Driver={driver_name};Server={server_name};Database={database_name};UID={config["DATABASE"]["username"]};PWD={config["DATABASE"]["password"]};' \
            'Encrypt=yes;TrustServerCertificate=no;Connection Timeout=30'
        return connection_string

 

    def insert_photo(self, file_path, cloud_url):
        session = self.Session()
        try:
            insert_stmt = self.photos_table.insert().values(file_path=file_path, cloud_url=cloud_url)
            session.execute(insert_stmt)
            session.commit()
        except SQLAlchemyError as e:
            session.rollback()
            print(f"Error inserting photo: {e}")
        finally:
            session.close()

    def get_photo(self, file_path):
        session = self.Session()
        try:
            select_stmt = self.photos_table.select().where(self.photos_table.c.file_path == file_path)
            result = session.execute(select_stmt).fetchone()
            return result
        except SQLAlchemyError as e:
            print(f"Error retrieving photo: {e}")
            return None
        finally:
            session.close()
    def update_photo(self, file_path, cloud_url):
        session = self.Session()
        try:
            update_stmt = self.photos_table.update().where(
                self.photos_table.c.file_path == file_path
            ).values(cloud_url=cloud_url)
            session.execute(update_stmt)
            session.commit()
        except SQLAlchemyError as e:
            session.rollback()
            print(f"Error updating photo: {e}")
        finally:
            session.close()
    def delete_photo(self, file_path):
        session = self.Session()
        try:
            delete_stmt = self.photos_table.delete().where(self.photos_table.c.file_path == file_path)
            session.execute(delete_stmt)
            session.commit()
        except SQLAlchemyError as e:
            session.rollback()
            print(f"Error deleting photo: {e}")
        finally:
            session.close()
# Example usage:
# db_helper = DBHelper('your_server', 'your_database', 'your_username', 'your_password')
# db_helper.insert_photo('/path/to/photo.jpg', 'https://cloudstorage/photo.jpg')

if __name__ == "__main__":
    #read credentials from config file
    
    # config = configparser.ConfigParser()
    # config.read('config.ini')
    # driver_name = '{ODBC Driver 18 for SQL Server}'
    # server_name = 'sql-fg-database-s4ujd'
    # database_name = 'sqldb-fg-database-s4ujd'

    # connection_string = 'Driver={};Server=tcp:{}.database.windows.net,1433;Database={};Encrypt=yes;TrustServerCertificate=no;Connection Timeout=30'.format(driver_name, server_name, database_name)





    db_helper = DBHelper()
    

    
    db_helper.insert_photo('/path/to/photo.jpg', 'https://cloudstorage/photo.jpg')
    photo = db_helper.get_photo('/path/to/photo.jpg')
    print(photo)
    db_helper.update_photo('/path/to/photo.jpg', 'https://cloudstorage/updated_photo.jpg')
    db_helper.delete_photo('/path/to/photo.jpg')
