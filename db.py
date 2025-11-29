import mysql.connector
from mysql.connector import pooling

DB_CONFIG = {
    "host": "MiuSama.mysql.pythonanywhere-services.com",
    "user": "MiuSama",
    "password": "//////", 
    "database": "MiuSama$ferrari",
    "autocommit": True,
}

connection_pool = pooling.MySQLConnectionPool(
    pool_name="project_pool",
    pool_size=5,
    **DB_CONFIG,
)

def get_connection():
    
    return connection_pool.get_connection()

def get_dict_cursor(conn):
  
    return conn.cursor(dictionary=True)
