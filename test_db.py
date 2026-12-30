"""Optional database connectivity check. Run with: python test_db.py"""
import psycopg

from config import DB_CONFIG, validate_db_config


if __name__ == '__main__':
    try:
        validate_db_config()
        with psycopg.connect(**DB_CONFIG) as conn:
            with conn.cursor() as cursor:
                cursor.execute('SELECT version();')
                print('Successfully connected to PostgreSQL!')
                print('PostgreSQL version:', cursor.fetchone()[0])
    except Exception as error:
        print('Database connection failed:', error)
