import os
import traceback

import mysql.connector
from dotenv import load_dotenv

# load database credentials from .env
load_dotenv()

# folder with the numbered SQL scripts, one level up from ingest/
SQL_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sql")


def create_database_schema():
    # connect without a database name, because script 000 creates the database
    conn = None
    try:
        conn = mysql.connector.connect(host=os.getenv("DB_HOST"), user=os.getenv("DB_USER"),
                                       password=os.getenv("DB_PWD"))
    except Exception:
        traceback.print_exc()
        exit(1)

    try:
        with (conn.cursor() as cursor):
            # run every .sql file in name order, so 000 runs before 001, and so on
            for file_name in sorted(os.listdir(SQL_DIR)):
                if not file_name.endswith(".sql"):
                    continue

                print(f"running {file_name}")
                with open(
                        os.path.join(SQL_DIR, file_name),
                        encoding="utf-8-sig"
                ) as f:
                    script = f.read()

                try:
                    # execute the entire SQL script
                    cursor.execute(script)

                    # consume all result sets before continuing
                    while True:
                        if cursor.with_rows:
                            cursor.fetchall()
                        if not cursor.nextset():
                            break

                except Exception:
                    print(f"failed in {file_name}")
                    raise

            conn.commit()
            print("database setup complete")

    except Exception as e:
        traceback.print_exc()

        if conn is not None and conn.is_connected():
            conn.rollback()

    finally:
        if conn is not None:
            conn.close()


def main():
    create_database_schema()


if __name__ == "__main__":
    main()