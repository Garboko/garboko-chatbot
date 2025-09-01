import json
from typing import Dict, Any, List
from app.config import settings
from app.database import get_database_schema, engine
from sqlalchemy import text

class LLMService:
    def __init__(self):
        self.provider = settings.LLM_PROVIDER
        self.schema = None
        self.db_insights = None  
        
        try:
            if self.provider == "groq":
                from groq import Groq
                if not settings.GROQ_API_KEY or settings.GROQ_API_KEY == "your_groq_api_key_here":
                    print("Groq API key not configured. Using mock mode.")
                    self.client = None
                else:
                    self.client = Groq(api_key=settings.GROQ_API_KEY)
                    print("Groq configuré avec succès!")
                    self._learn_database_structure()
            elif self.provider == "openai":
                import openai
                if not settings.OPENAI_API_KEY or settings.OPENAI_API_KEY == "your_openai_api_key_here":
                    print("OpenAI API key not configured. Using mock mode.")
                    self.client = None
                else:
                    self.client = openai.OpenAI(api_key=settings.OPENAI_API_KEY)
                    self._learn_database_structure()
            elif self.provider == "anthropic":
                import anthropic
                if not settings.ANTHROPIC_API_KEY or settings.ANTHROPIC_API_KEY == "your_anthropic_api_key_here":
                    print("Anthropic API key not configured. Using mock mode.")
                    self.client = None
                else:
                    self.client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
                    self._learn_database_structure()
            else:
                print(f"Provider {self.provider} non supporté. Using mock mode.")
                self.client = None
        except Exception as e:
            print(f"Erreur lors de l'initialisation du LLM: {e}. Using mock mode.")
            self.client = None

    def _learn_database_structure(self):
        """Apprend la structure et le contenu de la base de données au démarrage"""
        print("Apprentissage de la structure de la base de données...")
        
        if not self.schema:
            self.schema = get_database_schema()
        
        self.db_insights = {
            "tables": {},
            "relationships": [],
            "sample_data": {},
            "value_patterns": {}
        }
        
        with engine.connect() as conn:
            for table_name, columns in self.schema.items():
                count_query = text(f"SELECT COUNT(*) FROM {table_name}")
                count_result = conn.execute(count_query).scalar()
                
                self.db_insights["tables"][table_name] = {
                    "columns": columns,
                    "row_count": count_result
                }
                
                if count_result > 0:
                    sample_query = text(f"SELECT * FROM {table_name} LIMIT 5")
                    sample_result = conn.execute(sample_query)
                    samples = []
                    for row in sample_result:
                        samples.append(dict(row._mapping))
                    self.db_insights["sample_data"][table_name] = samples
                    
                    for col in columns:
                        col_name = col.split()[0] 
                        
                        if col_name.endswith('_id') and col_name != 'id':
                            ref_table = col_name.replace('_id', '')
                            if ref_table + 's' in self.schema:
                                ref_table = ref_table + 's'
                            elif ref_table in self.schema:
                                pass
                            else:
                                if ref_table == 'client':
                                    ref_table = 'clients'
                                elif ref_table == 'produit':
                                    ref_table = 'produits'
                                elif ref_table == 'commande':
                                    ref_table = 'commandes'
                                elif ref_table == 'employe':
                                    ref_table = 'employes'
                                elif ref_table == 'categorie':
                                    ref_table = 'categories'
                            
                            self.db_insights["relationships"].append({
                                "from_table": table_name,
                                "from_column": col_name,
                                "to_table": ref_table,
                                "to_column": "id"
                            })
                        
                        if table_name in ['produits', 'categories', 'clients'] and col_name in ['nom', 'prenom']:
                            try:
                                unique_query = text(f"SELECT DISTINCT {col_name} FROM {table_name} LIMIT 20")
                                unique_result = conn.execute(unique_query)
                                unique_values = [row[0] for row in unique_result if row[0]]
                                
                                if table_name not in self.db_insights["value_patterns"]:
                                    self.db_insights["value_patterns"][table_name] = {}
                                self.db_insights["value_patterns"][table_name][col_name] = unique_values
                                
                                if table_name == 'produits' and col_name == 'nom':
                                    print(f"Produits trouvés: {unique_values[:5]}...")
                            except Exception as e:
                                print(f"Erreur lors de l'analyse de {table_name}.{col_name}: {e}")
        
        print(f"Apprentissage terminé: {len(self.schema)} tables analysées")
        print(f"Relations détectées: {len(self.db_insights['relationships'])}")
        
    def get_system_prompt(self, context: str = None) -> str:
        if not self.schema:
            self.schema = get_database_schema()
        
        if not self.db_insights:
            self._learn_database_structure()
        
        schema_text = "SCHÉMA COMPLET DE LA BASE DE DONNÉES:\n"
        schema_text += "=" * 50 + "\n\n"
        
        for table, info in self.db_insights["tables"].items():
            schema_text += f"TABLE: {table} ({info['row_count']} enregistrements)\n"
            schema_text += f"   Colonnes:\n"
            for col in info['columns']:
                schema_text += f"   - {col}\n"
            
            if table in self.db_insights["value_patterns"]:
                schema_text += f"   Exemples de valeurs:\n"
                for col_name, values in self.db_insights["value_patterns"][table].items():
                    if values:
                        sample_values = ", ".join([f"'{v}'" for v in values[:3]])
                        schema_text += f"   - {col_name}: {sample_values}...\n"
            schema_text += "\n"
        
        relations_text = "RELATIONS ENTRE TABLES (clés étrangères):\n"
        for rel in self.db_insights["relationships"]:
            relations_text += f"- {rel['from_table']}.{rel['from_column']} → {rel['to_table']}.{rel['to_column']}\n"
        
        data_insights = "\nINSIGHTS SUR LES DONNÉES:\n"
        if 'produits' in self.db_insights["value_patterns"]:
            produits = self.db_insights["value_patterns"]['produits'].get('nom', [])
            if produits:
                data_insights += f"- Produits disponibles incluent: {', '.join(produits[:5])}...\n"
                iphone_products = [p for p in produits if 'iphone' in p.lower()]
                if iphone_products:
                    data_insights += f"- Produits iPhone trouvés: {', '.join(iphone_products)}\n"
        
        return f"""Tu es un expert SQL qui comprend parfaitement cette base de données.

{schema_text}

{relations_text}

{data_insights}

RÈGLES CRITIQUES POUR GÉNÉRER DES REQUÊTES SQL:

CONTRAINTE ABSOLUE - REQUÊTES SIMPLES UNIQUEMENT:
   - UTILISE UNIQUEMENT des requêtes SELECT simples
   - N'UTILISE JAMAIS WITH (CTE), CREATE, INSERT, UPDATE, DELETE
   - N'UTILISE JAMAIS de sous-requêtes complexes
   - PRÉFÈRE les JOIN simples et les GROUP BY directs
   - Exemple INTERDIT: WITH vente_produits AS (...)
   - Exemple CORRECT: SELECT p.nom, SUM(ci.quantite) FROM...

1. RECHERCHE DE TEXTE - TRÈS IMPORTANT:
   - Utilise TOUJOURS ILIKE pour les recherches insensibles à la casse
   - OU utilise LOWER(colonne) LIKE LOWER('%terme%')
   - Exemple: WHERE nom ILIKE '%iphone%' trouvera 'iPhone', 'IPHONE', 'iphone'

2. JOINTURES SIMPLES:
   - Pour lier un client à ses commandes: clients.id = commandes.client_id
   - Pour lier une commande à ses items: commandes.id = commande_items.commande_id
   - Pour lier un item à son produit: commande_items.produit_id = produits.id
   - Pour "qui a commandé X", tu dois joindre: clients → commandes → commande_items → produits

3. REQUÊTES FRÉQUENTES - FORMAT SIMPLE:
   - "Produit le plus vendu":
     SELECT p.nom, SUM(ci.quantite) as total_vendu
     FROM commande_items ci
     JOIN produits p ON ci.produit_id = p.id
     GROUP BY p.id, p.nom
     ORDER BY total_vendu DESC
     LIMIT 1

   - "Qui a commandé [produit]?":
     SELECT DISTINCT c.nom, c.prenom
     FROM clients c
     JOIN commandes cmd ON c.id = cmd.client_id
     JOIN commande_items ci ON cmd.id = ci.commande_id
     JOIN produits p ON ci.produit_id = p.id
     WHERE p.nom ILIKE '%produit%'

   - "Chiffre d'affaires": SELECT SUM(montant) FROM commandes
   - "Top 5 produits": Utilise ORDER BY + LIMIT, pas de CTE

4. BONNES PRATIQUES:
   - Ajoute LIMIT 100 sauf pour les agrégations (SUM, COUNT, AVG)
   - Utilise des alias courts pour les tables (c pour clients, p pour produits)
   - Pour les dates du "mois en cours": WHERE date_commande >= DATE_TRUNC('month', CURRENT_DATE)
   - Garde les requêtes plates et directes

EXEMPLES DE SYNTAXE INTERDITE:
 WITH products_sales AS (...) SELECT * FROM products_sales
 SELECT * FROM (SELECT ...) AS subquery
 CREATE TEMP TABLE ...
 INSERT INTO ... SELECT ...

EXEMPLES DE SYNTAXE CORRECTE:
 SELECT p.nom, SUM(ci.quantite) FROM produits p JOIN commande_items ci ...
 SELECT c.nom FROM clients c WHERE c.ville = 'Paris' LIMIT 50
 SELECT AVG(montant) FROM commandes WHERE date_commande > '2024-01-01'

FORMAT DE RÉPONSE (JSON strict):
{{
    "sql_query": "Ta requête SELECT simple",
    "explanation": "Explication de la requête",
    "parameters": {{}},
    "confidence": 0.0 à 1.0
}}

Si impossible:
{{
    "error": true,
    "message": "Raison",
    "suggestions": ["Alternative 1", "Alternative 2"],
    "confidence": 0.0
}}

RAPPEL FINAL: 
- JAMAIS de WITH, CTE, ou sous-requêtes complexes
- Toujours des SELECT ... FROM ... JOIN ... GROUP BY ... ORDER BY simples
- Les noms de produits peuvent avoir des majuscules, utilise ILIKE !"""

    def generate_sql(self, question: str, context: str = None) -> Dict[str, Any]:
        system_prompt = self.get_system_prompt(context)
        
        if self.client is None:
            return self._generate_mock_sql(question)
        
        try:
            if self.provider == "groq":
                if any(phrase in question.lower() for phrase in [
                    "produit le plus vendu", "produit qui se vend le plus", 
                    "meilleur produit", "top produit", "produit populaire"
                ]):
                    enhanced_question = f"""Question utilisateur: "{question}"

L'utilisateur demande le(s) produit(s) le(s) plus vendu(s).

RAPPEL CRITIQUE: Génère UNIQUEMENT une requête SELECT simple, PAS de WITH/CTE !

Structure recommandée:
SELECT p.nom, SUM(ci.quantite) as total_vendu
FROM commande_items ci
JOIN produits p ON ci.produit_id = p.id
GROUP BY p.id, p.nom
ORDER BY total_vendu DESC
LIMIT 1

Génère la requête SQL simple (pas de WITH !) et réponds UNIQUEMENT avec un JSON valide."""
                
                else:
                    enhanced_question = f"""Question utilisateur: "{question}"

IMPORTANT: L'utilisateur peut faire référence à une conversation précédente.
- Si la question mentionne "la suite", "afficher plus", génère avec OFFSET
- Génère UNIQUEMENT des requêtes SELECT simples
- N'utilise JAMAIS WITH, CTE, ou sous-requêtes complexes
- Utilise des JOIN directs et GROUP BY simples

RAPPEL: Réponds UNIQUEMENT avec un JSON valide, rien d'autre.
Génère une requête SQL SELECT simple."""
                
                response = self.client.chat.completions.create(
                    model="llama-3.3-70b-versatile",
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": enhanced_question}
                    ],
                    temperature=0.1,
                    max_tokens=800,
                    response_format={"type": "json_object"}
                )
                content = response.choices[0].message.content
                
            elif self.provider == "openai":
                response = self.client.chat.completions.create(
                    model="gpt-4-turbo-preview",
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": f"Question: {question}\n\nGénère UNIQUEMENT une requête SELECT simple, pas de WITH ou CTE."}
                    ],
                    response_format={"type": "json_object"},
                    temperature=0.1,
                    max_tokens=500
                )
                content = response.choices[0].message.content
                
            elif self.provider == "anthropic":
                response = self.client.messages.create(
                    model="claude-3-opus-20240229",
                    messages=[
                        {"role": "user", "content": f"{system_prompt}\n\nQuestion: {question}\n\nIMPORTANT: Génère UNIQUEMENT une requête SELECT simple, pas de WITH ou CTE."}
                    ],
                    max_tokens=500,
                    temperature=0.1
                )
                content = response.content[0].text
            
            if content.startswith("```json"):
                content = content.replace("```json", "").replace("```", "").strip()
            
            result = json.loads(content)
            
            if "error" in result and result["error"]:
                return result
            
            if not all(key in result for key in ["sql_query", "explanation", "confidence"]):
                raise ValueError("Réponse invalide du LLM")
            
            sql_upper = result["sql_query"].upper().strip()
            if sql_upper.startswith("WITH"):
                print(f"Requête WITH détectée, conversion en requête simple...")
                result = self._convert_cte_to_simple_query(result, question)
            
            print(f"Question: {question}")
            print(f"SQL généré: {result['sql_query']}")
            
            return result
            
        except json.JSONDecodeError as e:
            print(f"Erreur JSON: {e}")
            print(f"Content reçu: {content if 'content' in locals() else 'N/A'}")
            return {
                "error": True,
                "message": "Erreur lors du parsing de la réponse",
                "suggestions": ["Reformulez votre question", "Soyez plus spécifique"],
                "confidence": 0.0
            }
        except Exception as e:
            print(f"Erreur LLM: {e}")
            return {
                "error": True,
                "message": f"Erreur: {str(e)}",
                "suggestions": ["Vérifiez votre configuration API", "Réessayez"],
                "confidence": 0.0
            }

    def _convert_cte_to_simple_query(self, result: Dict[str, Any], question: str) -> Dict[str, Any]:
        """Convertit une requête WITH en requête SELECT simple"""
        question_lower = question.lower()
        
        # Pattern pour produit le plus vendu
        if any(phrase in question_lower for phrase in [
            "produit le plus vendu", "produit qui se vend le plus", 
            "meilleur produit", "top produit"
        ]):
            simple_query = """SELECT p.nom, SUM(ci.quantite) as total_vendu
FROM commande_items ci
JOIN produits p ON ci.produit_id = p.id
GROUP BY p.id, p.nom
ORDER BY total_vendu DESC
LIMIT 1"""
            
            return {
                "sql_query": simple_query,
                "explanation": "Recherche du produit le plus vendu en calculant la somme des quantités vendues",
                "parameters": {},
                "confidence": 0.9
            }
        
        # Pattern générique : essayer de simplifier
        return {
            "sql_query": "SELECT 'Requête trop complexe, reformulez votre question' as message",
            "explanation": "La requête générée était trop complexe. Veuillez reformuler votre question.",
            "parameters": {},
            "confidence": 0.1
        }

    def _generate_mock_sql(self, question: str) -> Dict[str, Any]:
        """Génère une requête SQL basique sans LLM pour les tests"""
        question_lower = question.lower()
        
        if any(phrase in question_lower for phrase in [
            "produit le plus vendu", "produit qui se vend le plus"
        ]):
            return {
                "sql_query": """SELECT p.nom, SUM(ci.quantite) as total_vendu
FROM commande_items ci
JOIN produits p ON ci.produit_id = p.id
GROUP BY p.id, p.nom
ORDER BY total_vendu DESC
LIMIT 1""",
                "explanation": "Recherche du produit le plus vendu",
                "parameters": {},
                "confidence": 0.85
            }
        elif "iphone" in question_lower and "commandé" in question_lower:
            return {
                "sql_query": """SELECT DISTINCT c.nom, c.prenom, c.email 
                FROM clients c
                JOIN commandes cmd ON c.id = cmd.client_id
                JOIN commande_items ci ON cmd.id = ci.commande_id
                JOIN produits p ON ci.produit_id = p.id
                WHERE p.nom ILIKE '%iphone%'""",
                "explanation": "Recherche des clients ayant commandé un iPhone (insensible à la casse)",
                "parameters": {},
                "confidence": 0.85
            }
        elif "client" in question_lower:
            return {
                "sql_query": "SELECT * FROM clients LIMIT 10",
                "explanation": "Liste des clients",
                "parameters": {},
                "confidence": 0.5
            }
        elif "vente" in question_lower or "commande" in question_lower:
            return {
                "sql_query": "SELECT * FROM commandes ORDER BY date_commande DESC LIMIT 10",
                "explanation": "Liste des commandes récentes",
                "parameters": {},
                "confidence": 0.5
            }
        else:
            return {
                "sql_query": "SELECT 'Mode test - Configurez Groq API' as message",
                "explanation": "Mode test sans LLM",
                "parameters": {},
                "confidence": 0.3
            }

llm_service = LLMService()