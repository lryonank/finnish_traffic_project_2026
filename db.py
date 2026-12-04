# this file connects the project to the correct database

import os

from dotenv import load_dotenv

import mysql.connector

load_dotenv()


def connect_to_db():
    conn = mysql.connector.connect(host=os.getenv("HOST"),
                                   user=os.getenv("DB_USER"),
                                   password=os.getenv("DB_PWD"),
                                   database=os.getenv("DB_NAME"),
                                   port=os.getenv("DB_PORT", "3306"))
    try:

        yield conn
    finally:

        if conn is not None:
            conn.close()