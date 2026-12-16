import os
import pymysql
import pymysql.cursors

def connexion_mysql():
    return pymysql.connect(
        host=os.getenv("MYSQL_HOST", "localhost"),
        port=int(os.getenv("MYSQL_PORT", 3306)),
        user=os.getenv("MYSQL_USER", "root"),
        password=os.getenv("MYSQL_PASSWORD", ""),
        database="pipeline_dedup",
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
    )
    