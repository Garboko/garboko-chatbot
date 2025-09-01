import re
from typing import Tuple, List

class SQLSecurityValidator:
    def __init__(self):
        self.forbidden_keywords = [
            'INSERT', 'UPDATE', 'DELETE', 'DROP', 'CREATE', 'ALTER', 
            'TRUNCATE', 'EXEC', 'EXECUTE', 'GRANT', 'REVOKE',
            'SHUTDOWN', 'BACKUP', 'RESTORE', 'MERGE', 'CALL',
            'RENAME', 'REPLACE', 'LOCK', 'UNLOCK'
        ]
        
        self.dangerous_patterns = [
            r';\s*--',  
            r'xp_.*',  
            r'sp_.*',  
            r'0x[0-9a-fA-F]+',  
            r'OR\s+1\s*=\s*1',  
            r'OR\s+\'1\'\s*=\s*\'1\'',  
            r'WAITFOR\s+DELAY',  
            r'BENCHMARK', 
        ]
        
        self.allowed_functions = [
            'COUNT', 'SUM', 'AVG', 'MIN', 'MAX', 'ROUND',
            'DATE', 'YEAR', 'MONTH', 'DAY', 'NOW', 'CURRENT_DATE',
            'UPPER', 'LOWER', 'LENGTH', 'SUBSTR', 'CONCAT',
            'COALESCE', 'CAST', 'CONVERT', 'DISTINCT',
            'DATE_TRUNC', 'EXTRACT', 'TO_CHAR'
        ]
    
    def validate_query(self, query: str) -> Tuple[bool, str]:
        """
        Validate SQL query for security issues
        Returns: (is_safe, error_message)
        """
        if not query:
            return False, "Requête vide"
        
        query_upper = query.upper().strip()
        
        query_clean = ' '.join(query_upper.split())
        
        if not (query_clean.startswith('SELECT') or query_clean.startswith('WITH')):
            return False, "Seules les requêtes SELECT sont autorisées (WITH accepté pour les CTE)"
        
        if query_clean.startswith('WITH'):
            if 'SELECT' not in query_clean:
                return False, "Les CTE (WITH) doivent contenir une requête SELECT"
            
            if not re.search(r'WITH\s+\w+\s+AS\s*\([^)]+\)\s*SELECT', query_clean):
                if not re.search(r'WITH\s+\w+\s+AS', query_clean):
                    return False, "Format de CTE invalide"
        
        for keyword in self.forbidden_keywords:
            pattern = r'\b' + keyword + r'\b'
            if re.search(pattern, query_upper):
                return False, f"Mot-clé interdit détecté: {keyword}"
        
        for pattern in self.dangerous_patterns:
            if re.search(pattern, query, re.IGNORECASE):
                return False, "Pattern SQL dangereux détecté"
        
        
        semicolons = [i for i, c in enumerate(query) if c == ';']
        if semicolons and semicolons[-1] != len(query.strip()) - 1:
            if not self._is_in_string(query, semicolons):
                return False, "Requêtes multiples non autorisées"
        
        if query.count('(') != query.count(')'):
            return False, "Parenthèses non équilibrées"
        
        single_quotes = query.count("'") % 2
        double_quotes = query.count('"') % 2
        if single_quotes != 0 or double_quotes != 0:
            return False, "Guillemets non équilibrés"
        
        return True, ""
    
    def _is_in_string(self, query: str, positions: List[int]) -> bool:
        """Vérifie si les positions sont dans une chaîne de caractères"""
        for pos in positions:
            before = query[:pos]
            single_quotes_before = before.count("'")
            if single_quotes_before % 2 == 1:
                return True
        return False
    
    def sanitize_input(self, user_input: str) -> str:
        """Sanitize user input before processing"""
        sanitized = ' '.join(user_input.split())
        
        lines = sanitized.split('\n')
        cleaned_lines = []
        for line in lines:
            comment_pos = line.find('--')
            if comment_pos >= 0:
                before = line[:comment_pos]
                if before.count("'") % 2 == 0:
                    line = line[:comment_pos]
            cleaned_lines.append(line)
        sanitized = ' '.join(cleaned_lines)
        
        sanitized = re.sub(r'\/\*.*?\*\/', '', sanitized, flags=re.DOTALL)
        
        max_length = 2000 
        if len(sanitized) > max_length:
            sanitized = sanitized[:max_length]
        
        return sanitized
    
    def get_safe_parameters(self, params: dict) -> dict:
        """Validate and sanitize parameters"""
        safe_params = {}
        
        for key, value in params.items():
            if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', key):
                continue
            
            if isinstance(value, str):
                value = value.replace("'", "''")
                value = value.replace(";", "")
                value = value.replace("--", "")
                safe_params[key] = value[:255] 
            elif isinstance(value, (int, float)):
                safe_params[key] = value
            elif isinstance(value, bool):
                safe_params[key] = value
            elif value is None:
                safe_params[key] = None
        
        return safe_params