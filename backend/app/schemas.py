from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime

class QueryRequest(BaseModel):
    question: str = Field(..., description="Question en langage naturel")
    context: Optional[str] = Field(None, description="Contexte métier (e-commerce, RH, etc.)")

class SQLResponse(BaseModel):
    sql_query: str = Field(..., description="Requête SQL générée")
    explanation: str = Field(..., description="Explication de la requête")
    confidence: float = Field(..., ge=0, le=1, description="Score de confiance")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="Paramètres de la requête")

class QueryResult(BaseModel):
    success: bool
    sql_response: SQLResponse
    data: Optional[List[Dict[str, Any]]] = None
    error: Optional[str] = None
    row_count: Optional[int] = None
    columns: Optional[List[str]] = None
    execution_time_ms: Optional[int] = None

class ErrorResponse(BaseModel):
    error: bool = True
    message: str
    suggestions: List[str] = []
    confidence: float = 0.0

class HealthResponse(BaseModel):
    status: str
    database: str
    llm_provider: str