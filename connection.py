# database/connection.py
import pyodbc
import logging
from typing import Optional, List, Tuple, Any
import config

logger = logging.getLogger(__name__)

class Database:
    def __init__(self):
        self.connection: Optional[pyodbc.Connection] = None
        self.cursor: Optional[pyodbc.Cursor] = None

    def connect(self) -> bool:
        try:
            if 'trusted_connection' in config.DB_CONFIG:
                conn_str = (
                    f"DRIVER={config.DB_CONFIG['driver']};"
                    f"SERVER={config.DB_CONFIG['server']};"
                    f"DATABASE={config.DB_CONFIG['database']};"
                    f"Trusted_Connection={config.DB_CONFIG['trusted_connection']};"
                    f"Timeout={config.DB_CONFIG['timeout']}"
                )
            else:
                conn_str = (
                    f"DRIVER={config.DB_CONFIG['driver']};"
                    f"SERVER={config.DB_CONFIG['server']};"
                    f"DATABASE={config.DB_CONFIG['database']};"
                    f"UID={config.DB_CONFIG['username']};"
                    f"PWD={config.DB_CONFIG['password']};"
                    f"Timeout={config.DB_CONFIG['timeout']}"
                )
            self.connection = pyodbc.connect(conn_str)
            self.cursor = self.connection.cursor()
            logger.info("Подключение к БД установлено")
            return True
        except Exception as e:
            logger.error(f"Ошибка подключения к БД: {e}")
            return False

    def disconnect(self):
        try:
            if self.cursor:
                self.cursor.close()
            if self.connection:
                self.connection.close()
            logger.info("Соединение с БД закрыто")
        except Exception as e:
            logger.error(f"Ошибка при отключении БД: {e}")

    def execute_query(self, query: str, params: Tuple = ()) -> List[Tuple]:
        try:
            self.cursor.execute(query, params)
            return self.cursor.fetchall()
        except Exception as e:
            logger.error(f"Ошибка выполнения запроса: {e}\nЗапрос: {query}\nПараметры: {params}")
            return []

    def execute_non_query(self, query: str, params: Tuple = ()) -> bool:
        try:
            self.cursor.execute(query, params)
            self.connection.commit()
            return True
        except Exception as e:
            logger.error(f"Ошибка выполнения не-запроса: {e}\n{query}\n{params}")
            self.connection.rollback()
            return False

    def call_procedure(self, proc_name: str, params: Tuple = ()) -> Tuple[bool, Any]:
        try:
            query = f"EXEC {proc_name} " + ", ".join(["?" for _ in params])
            self.cursor.execute(query, params)
            if self.cursor.description:
                result = self.cursor.fetchall()
                self.connection.commit()
                return True, result
            else:
                self.connection.commit()
                return True, None
        except Exception as e:
            logger.error(f"Ошибка вызова процедуры {proc_name}: {e}")
            self.connection.rollback()
            return False, str(e)

    def get_columns(self, table_name: str) -> List[str]:
        query = """
        SELECT COLUMN_NAME 
        FROM INFORMATION_SCHEMA.COLUMNS 
        WHERE TABLE_NAME = ? 
        ORDER BY ORDINAL_POSITION
        """
        rows = self.execute_query(query, (table_name,))
        return [row[0] for row in rows if not row[0].endswith('ID') or row[0] == table_name + 'ID']