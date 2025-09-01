import re
from typing import Dict, Any, List
from app.services.security import SQLSecurityValidator

class SQLGenerator:
    def __init__(self):
        self.security_validator = SQLSecurityValidator()
    
    def process_query(self, llm_response: Dict[str, Any]) -> Dict[str, Any]:
        """Process and validate the SQL query from LLM"""
        
        if "error" in llm_response and llm_response["error"]:
            return llm_response
        
        sql_query = llm_response.get("sql_query", "")
        
        is_safe, error_message = self.security_validator.validate_query(sql_query)
        if not is_safe:
            return {
                "error": True,
                "message": f"Requête non autorisée: {error_message}",
                "suggestions": ["Utilisez uniquement des requêtes SELECT"],
                "confidence": 0.0
            }
        
        if "LIMIT" not in sql_query.upper():
            sql_query = f"{sql_query.rstrip(';')} LIMIT 100"
        
        llm_response["sql_query"] = sql_query
        
        return llm_response
    
    def format_results(self, data: List[Dict[str, Any]], question: str) -> str:
        """Format query results for user-friendly display"""
        
        if not data:
            return "Aucun résultat trouvé pour votre requête."
        
        question_lower = question.lower()
        
        if any(word in question_lower for word in ["combien", "count", "nombre"]):
            if len(data) == 1 and len(data[0]) == 1:
                value = list(data[0].values())[0]
                return f"Le résultat est : **{value:,}**" if isinstance(value, (int, float)) else f"Le résultat est : {value}"
        
        elif any(word in question_lower for word in ["somme", "total", "chiffre"]):
            if len(data) == 1 and len(data[0]) == 1:
                value = list(data[0].values())[0]
                if isinstance(value, (int, float)):
                    return f"Le montant total est : **{value:,.2f} €**"
        
        elif any(word in question_lower for word in ["moyenne", "avg"]):
            if len(data) == 1 and len(data[0]) == 1:
                value = list(data[0].values())[0]
                if isinstance(value, (int, float)):
                    return f"La moyenne est : **{value:.2f}**"
        
        if len(data) <= 10:
            result_text = f"J'ai trouvé {len(data)} résultat(s):\n\n"
            for i, row in enumerate(data, 1):
                result_text += f"**{i}.** "
                result_text += " | ".join([f"{k}: {v}" for k, v in row.items()])
                result_text += "\n"
            return result_text
        else:
            return f"J'ai trouvé **{len(data)} résultats**. Voici les 5 premiers:\n\n" + \
                   "\n".join([f"• {' | '.join([f'{k}: {v}' for k, v in row.items()])}" 
                             for row in data[:5]]) + \
                   f"\n\n*Et {len(data) - 5} autres résultats...*"

sql_generator = SQLGenerator()