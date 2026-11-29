import psycopg
from app.core.config import settings


def test_database_connection():
    if not settings.database_url:
        raise ValueError("Database url is not configured")
    connection_str = settings.database_url.get_secret_value()
    try:
        with psycopg.connect(connection_str) as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT version();")
                result = cursor.fetchone()
                print("Database connection successfull!")
                print(f"Postgre SQL version: {result[0]}")
    except Exception:
        print("Database connection failed.")
        raise 

if __name__=="__main__":
    test_database_connection()

