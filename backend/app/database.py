from sqlalchemy import create_engine, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from app.config import settings

engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def execute_sql_query(query: str, params: dict = None):
    """Execute a SQL query safely"""
    with engine.connect() as connection:
        try:
            if not query.strip().upper().startswith('SELECT'):
                raise ValueError("Seules les requêtes SELECT sont autorisées")
            
            if 'LIMIT' not in query.upper():
                query = f"{query} LIMIT {settings.MAX_QUERY_RESULTS}"
            
            result = connection.execute(text(query), params or {})
            
            columns = result.keys()
            rows = []
            for row in result:
                rows.append(dict(zip(columns, row)))
            
            return {
                "success": True,
                "data": rows,
                "row_count": len(rows),
                "columns": list(columns)
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "data": None
            }

def get_database_schema():
    """Get the database schema"""
    query = """
    SELECT 
        t.table_name,
        array_agg(
            c.column_name || ' ' || c.data_type 
            ORDER BY c.ordinal_position
        ) as columns
    FROM information_schema.tables t
    JOIN information_schema.columns c 
        ON t.table_name = c.table_name
    WHERE t.table_schema = 'public'
        AND t.table_type = 'BASE TABLE'
    GROUP BY t.table_name
    ORDER BY t.table_name;
    """
    
    with engine.connect() as connection:
        result = connection.execute(text(query))
        schema = {}
        for row in result:
            schema[row[0]] = row[1]
        return schema