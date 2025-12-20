"""
Database manager for Talk to Data application.
Handles database connections, query execution, and schema introspection.
"""
from sqlalchemy import create_engine, text, inspect, MetaData
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
from typing import List, Dict, Any, Optional
from loguru import logger
import os

from backend.config import settings


class DatabaseManager:
    """Manages database connections and query execution."""

    def __init__(self):
        """Initialize database connection."""
        self.engine = None
        self.SessionLocal = None
        self.metadata = MetaData()
        self._initialize_engine()

    def _initialize_engine(self):
        """Create database engine based on configuration."""
        try:
            if settings.database_type == "sqlite":
                # Ensure database directory exists
                db_path = settings.database_url.replace("sqlite:///", "")
                os.makedirs(os.path.dirname(db_path), exist_ok=True)

                self.engine = create_engine(
                    settings.database_url,
                    connect_args={"check_same_thread": False},
                    poolclass=StaticPool,
                    echo=False
                )
            else:  # postgresql
                self.engine = create_engine(
                    settings.database_url,
                    pool_size=5,
                    max_overflow=10,
                    echo=False
                )

            self.SessionLocal = sessionmaker(
                autocommit=False,
                autoflush=False,
                bind=self.engine
            )

            logger.info(f"Database engine initialized: {settings.database_type}")

        except Exception as e:
            logger.error(f"Failed to initialize database engine: {e}")
            raise

    def get_session(self) -> Session:
        """Get a new database session."""
        return self.SessionLocal()

    def execute_query(
        self,
        query: str,
        params: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Execute a SQL query and return results.

        Args:
            query: SQL query string
            params: Optional query parameters

        Returns:
            Dictionary with columns, data, and metadata
        """
        session = self.get_session()

        try:
            # Execute query with timeout
            result = session.execute(
                text(query),
                params or {}
            )

            # Fetch results
            if result.returns_rows:
                columns = list(result.keys())
                rows = result.fetchmany(settings.max_query_rows)
                data = [dict(zip(columns, row)) for row in rows]

                return {
                    "success": True,
                    "columns": columns,
                    "data": data,
                    "row_count": len(data),
                    "message": f"Query executed successfully. {len(data)} rows returned."
                }
            else:
                return {
                    "success": True,
                    "columns": [],
                    "data": [],
                    "row_count": 0,
                    "message": "Query executed successfully."
                }

        except Exception as e:
            logger.error(f"Query execution failed: {e}")
            return {
                "success": False,
                "columns": [],
                "data": [],
                "row_count": 0,
                "message": f"Query execution failed: {str(e)}"
            }
        finally:
            session.close()

    def get_schema(self) -> Dict[str, Any]:
        """
        Get database schema information.

        Returns:
            Dictionary with tables and their columns
        """
        try:
            inspector = inspect(self.engine)
            schema = {}

            for table_name in inspector.get_table_names():
                columns = []
                for column in inspector.get_columns(table_name):
                    columns.append({
                        "name": column["name"],
                        "type": str(column["type"]),
                        "nullable": column.get("nullable", True),
                        "primary_key": column.get("primary_key", False)
                    })

                # Get foreign keys
                foreign_keys = []
                for fk in inspector.get_foreign_keys(table_name):
                    foreign_keys.append({
                        "column": fk["constrained_columns"][0],
                        "referenced_table": fk["referred_table"],
                        "referenced_column": fk["referred_columns"][0]
                    })

                schema[table_name] = {
                    "columns": columns,
                    "foreign_keys": foreign_keys
                }

            logger.info(f"Retrieved schema for {len(schema)} tables")
            return {
                "success": True,
                "tables": schema,
                "table_count": len(schema)
            }

        except Exception as e:
            logger.error(f"Failed to retrieve schema: {e}")
            return {
                "success": False,
                "tables": {},
                "table_count": 0,
                "message": f"Failed to retrieve schema: {str(e)}"
            }

    def initialize_schema(self, schema_file: str):
        """
        Initialize database schema from SQL file.

        Args:
            schema_file: Path to SQL schema file
        """
        try:
            with open(schema_file, 'r') as f:
                schema_sql = f.read()

            # Split by semicolons and execute each statement
            statements = [s.strip() for s in schema_sql.split(';') if s.strip()]

            session = self.get_session()
            try:
                for statement in statements:
                    session.execute(text(statement))
                session.commit()
                logger.info(f"Schema initialized from {schema_file}")
            except Exception as e:
                session.rollback()
                raise e
            finally:
                session.close()

        except Exception as e:
            logger.error(f"Failed to initialize schema: {e}")
            raise

    def table_exists(self, table_name: str) -> bool:
        """Check if a table exists in the database."""
        inspector = inspect(self.engine)
        return table_name in inspector.get_table_names()


# Global database manager instance
db_manager = DatabaseManager()

