import os
import mysql.connector


class Database:
    @staticmethod
    def get_connection():
        return mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD","Zombie6!"),
            database=os.getenv("DB_NAME", "WAMC"),
            port = 3306
        )