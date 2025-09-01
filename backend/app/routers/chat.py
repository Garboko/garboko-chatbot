from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
import time
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field

from app.database import get_db, execute_sql_query
from app.schemas import QueryRequest, QueryResult, ErrorResponse
from app.models import QueryHistory
from app.services.llm_service import llm_service
from app.services.sql_generator import sql_generator
from app.services.security import SQLSecurityValidator

router = APIRouter()
security_validator = SQLSecurityValidator()

conversation_memory: Dict[str, List[Dict]] = {}

class ConversationContext(BaseModel):
    """Contexte de conversation pour garder l'historique"""
    session_id: Optional[str] = Field(default="default", description="ID de session pour maintenir le contexte")
    
class QueryRequestWithContext(QueryRequest):
    """Requête avec contexte de conversation"""
    session_id: Optional[str] = Field(default="default", description="ID de session")

@router.post("/query", response_model=QueryResult)
async def process_query(
    request: QueryRequestWithContext,
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Process a natural language query and execute the generated SQL
    """
    start_time = time.time()
    session_id = request.session_id or "default"
    
    if session_id not in conversation_memory:
        conversation_memory[session_id] = []
    
    conversation_history = conversation_memory[session_id]
    
    try:
        sanitized_question = security_validator.sanitize_input(request.question)
        
        enriched_question = sanitized_question
        
        follow_up_keywords = [
            "suite", "reste", "autres", "encore", "plus", 
            "continue", "affiche", "montre", "voir",
            "et puis", "ensuite", "après"
        ]
        
        is_follow_up = any(keyword in sanitized_question.lower() for keyword in follow_up_keywords)
        
        if is_follow_up and conversation_history:
            last_query = conversation_history[-1] if conversation_history else None
            
            if last_query:
                context_info = f"""
                CONTEXTE DE LA CONVERSATION:
                Question précédente: "{last_query.get('question', '')}"
                Requête SQL précédente: {last_query.get('sql_query', '')}
                Résultats précédents: {last_query.get('row_count', 0)} lignes retournées
                
                L'utilisateur demande maintenant: "{sanitized_question}"
                
                INTERPRÉTATION POSSIBLE:
                """
                
                if "suite" in sanitized_question.lower() or "reste" in sanitized_question.lower():
                    if last_query.get('row_count', 0) > 10:
                        context_info += "L'utilisateur veut voir plus de résultats de la requête précédente. Modifie le LIMIT et/ou l'OFFSET."
                    else:
                        context_info += "L'utilisateur veut voir la suite des résultats. Utilise OFFSET pour paginer."
                
                elif "plus" in sanitized_question.lower() and "détail" in sanitized_question.lower():
                    context_info += "L'utilisateur veut plus de détails. Ajoute plus de colonnes ou de jointures à la requête précédente."
                
                elif any(word in sanitized_question.lower() for word in ["filtrer", "seulement", "uniquement"]):
                    context_info += "L'utilisateur veut filtrer les résultats précédents. Ajoute une clause WHERE supplémentaire."
                
                else:
                    context_info += "Adapte la requête précédente selon la nouvelle demande de l'utilisateur."
                
                enriched_question = context_info + "\n\nGénère la requête SQL appropriée."
        
        llm_response = llm_service.generate_sql(
            question=enriched_question,
            context=request.context
        )
        
        if "error" in llm_response and llm_response["error"]:
            if is_follow_up:
                return QueryResult(
                    success=False,
                    sql_response={
                        "sql_query": "",
                        "explanation": "Pour afficher la suite, je vais utiliser la pagination",
                        "confidence": 0.0,
                        "parameters": {}
                    },
                    error="Précisez ce que vous voulez voir : 'la suite des résultats', 'plus de détails', ou 'filtrer par...'",
                    execution_time_ms=int((time.time() - start_time) * 1000)
                )
            
            return QueryResult(
                success=False,
                sql_response={
                    "sql_query": "",
                    "explanation": llm_response.get("message", "Erreur"),
                    "confidence": 0.0,
                    "parameters": {}
                },
                error=llm_response.get("message"),
                execution_time_ms=int((time.time() - start_time) * 1000)
            )
        
        processed_response = sql_generator.process_query(llm_response)
        
        if "error" in processed_response and processed_response["error"]:
            return QueryResult(
                success=False,
                sql_response={
                    "sql_query": "",
                    "explanation": processed_response.get("message", "Erreur"),
                    "confidence": 0.0,
                    "parameters": {}
                },
                error=processed_response.get("message"),
                execution_time_ms=int((time.time() - start_time) * 1000)
            )
        
        sql_query = processed_response["sql_query"]
        parameters = processed_response.get("parameters", {})
        
        safe_params = security_validator.get_safe_parameters(parameters)
        
        query_result = execute_sql_query(sql_query, safe_params)
        
        execution_time = int((time.time() - start_time) * 1000)
        
        conversation_memory[session_id].append({
            "question": sanitized_question,
            "sql_query": sql_query,
            "row_count": query_result.get("row_count", 0),
            "success": query_result["success"],
            "timestamp": time.time()
        })
        
        if len(conversation_memory[session_id]) > 10:
            conversation_memory[session_id] = conversation_memory[session_id][-10:]
        
        history = QueryHistory(
            user_question=sanitized_question,
            generated_sql=sql_query,
            execution_success=query_result["success"],
            error_message=query_result.get("error"),
            confidence_score=processed_response.get("confidence", 0.0),
            response_time_ms=execution_time
        )
        db.add(history)
        db.commit()
        
        return QueryResult(
            success=query_result["success"],
            sql_response={
                "sql_query": sql_query,
                "explanation": processed_response.get("explanation", ""),
                "confidence": processed_response.get("confidence", 0.0),
                "parameters": safe_params
            },
            data=query_result.get("data"),
            error=query_result.get("error"),
            row_count=query_result.get("row_count"),
            columns=query_result.get("columns"),
            execution_time_ms=execution_time
        )
        
    except Exception as e:
        execution_time = int((time.time() - start_time) * 1000)
        
        history = QueryHistory(
            user_question=request.question,
            generated_sql="",
            execution_success=False,
            error_message=str(e),
            confidence_score=0.0,
            response_time_ms=execution_time
        )
        db.add(history)
        db.commit()
        
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/history")
async def get_query_history(
    limit: int = 10,
    session_id: str = "default",
    db: Session = Depends(get_db)
):
    """Get query history"""
    history = db.query(QueryHistory)\
        .order_by(QueryHistory.created_at.desc())\
        .limit(limit)\
        .all()
    
    conversation_context = conversation_memory.get(session_id, [])
    
    return {
        "history": [
            {
                "id": h.id,
                "question": h.user_question,
                "sql": h.generated_sql,
                "success": h.execution_success,
                "confidence": h.confidence_score,
                "created_at": h.created_at.isoformat(),
                "response_time_ms": h.response_time_ms
            }
            for h in history
        ],
        "conversation_context": conversation_context[-5:] if conversation_context else []  
    }

@router.post("/clear-context")
async def clear_conversation_context(session_id: str = "default"):
    """Clear conversation context for a session"""
    if session_id in conversation_memory:
        conversation_memory[session_id] = []
    return {"message": f"Context cleared for session {session_id}"}

@router.get("/schema")
async def get_schema():
    """Get database schema"""
    from app.database import get_database_schema
    schema = get_database_schema()
    return {"schema": schema}