"""
Simple NL2SQL Agent following ADK patterns from data science agent
"""
import os
import logging
from datetime import datetime
from typing import Dict, Any, List

from google.adk.agents import Agent
from google.adk.agents.callback_context import CallbackContext
from google.adk.tools import ToolContext
from google.genai import types, Client
from google.cloud import bigquery

from models.config_models import BigQueryConfig

logger = logging.getLogger(__name__)

# Initialize clients
vertex_project = os.getenv("GOOGLE_CLOUD_PROJECT", "gen-lang-client-0232642257")
location = os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1")

try:
    llm_client = Client(vertexai=True, project=vertex_project, location=location)
except Exception:
    # Fallback for development
    llm_client = None

bq_client = None

def get_bq_client():
    """Get BigQuery client."""
    global bq_client
    if bq_client is None:
        bq_client = bigquery.Client(project="gen-lang-client-0232642257")
    return bq_client

def get_database_settings():
    """Get database settings with schema information."""
    # For now, return the thelook_ecommerce schema
    schema = """
-- BigQuery thelook_ecommerce dataset schema

CREATE OR REPLACE TABLE `bigquery-public-data.thelook_ecommerce.orders` (
  order_id INTEGER,
  user_id INTEGER,
  status STRING,
  created_at TIMESTAMP,
  returned_at TIMESTAMP,
  shipped_at TIMESTAMP,
  delivered_at TIMESTAMP,
  num_of_item INTEGER
);

CREATE OR REPLACE TABLE `bigquery-public-data.thelook_ecommerce.products` (
  id INTEGER,
  cost FLOAT,
  category STRING,
  name STRING,
  brand STRING,
  retail_price FLOAT,
  department STRING,
  sku STRING,
  distribution_center_id INTEGER
);

CREATE OR REPLACE TABLE `bigquery-public-data.thelook_ecommerce.users` (
  id INTEGER,
  first_name STRING,
  last_name STRING,
  email STRING,
  age INTEGER,
  gender STRING,
  state STRING,
  street_address STRING,
  postal_code STRING,
  city STRING,
  country STRING,
  latitude FLOAT,
  longitude FLOAT,
  traffic_source STRING,
  created_at TIMESTAMP
);

CREATE OR REPLACE TABLE `bigquery-public-data.thelook_ecommerce.order_items` (
  id INTEGER,
  order_id INTEGER,
  user_id INTEGER,
  product_id INTEGER,
  inventory_item_id INTEGER,
  status STRING,
  created_at TIMESTAMP,
  shipped_at TIMESTAMP,
  delivered_at TIMESTAMP,
  returned_at TIMESTAMP,
  sale_price FLOAT
);

-- Example data:
-- orders table has ~100,000 orders
-- products table has ~30,000 products  
-- users table has ~100,000 users
-- order_items table has ~200,000 order items
"""
    
    return {
        "bq_project_id": "bigquery-public-data",
        "bq_dataset_id": "thelook_ecommerce", 
        "bq_ddl_schema": schema
    }

def nl2sql_tool(question: str, tool_context: ToolContext) -> str:
    """Generate SQL from natural language question."""
    
    prompt_template = """
You are a BigQuery SQL expert. Generate a SQL query to answer the user's question using the provided schema.

**Guidelines:**
- Use full table names with backticks: `bigquery-public-data.thelook_ecommerce.table_name`
- Return only the SQL query, no explanations
- Use proper BigQuery syntax
- Limit results to 1000 rows maximum
- For count queries, use COUNT(*) or COUNT(column_name)
- For date filters, use proper TIMESTAMP functions

**Schema:**
{SCHEMA}

**Question:** {QUESTION}

**SQL Query:**
"""

    database_settings = tool_context.state.get("database_settings", get_database_settings())
    schema = database_settings["bq_ddl_schema"]
    
    prompt = prompt_template.format(SCHEMA=schema, QUESTION=question)
    
    try:
        if llm_client:
            response = llm_client.models.generate_content(
                model="gemini-2.0-flash-exp",
                contents=prompt,
                config=types.GenerateContentConfig(temperature=0.1)
            )
            sql = response.text.replace("```sql", "").replace("```", "").strip()
        else:
            # Fallback for development - simple pattern matching
            sql = generate_simple_sql(question)
        
        # If SQL generation failed, use fallback
        if sql.startswith("Error generating SQL:"):
            logger.warning(f"LLM SQL generation failed, using fallback: {sql}")
            sql = generate_simple_sql(question)
        
        logger.info(f"Generated SQL: {sql}")
        tool_context.state["sql_query"] = sql
        return sql
        
    except Exception as e:
        logger.error(f"Error generating SQL: {e}")
        return f"Error generating SQL: {str(e)}"

def generate_simple_sql(question: str) -> str:
    """Simple fallback SQL generation for development."""
    question_lower = question.lower()
    
    if "total" in question_lower and "orders" in question_lower:
        if "2024" in question:
            return """
SELECT COUNT(*) as total_orders 
FROM `bigquery-public-data.thelook_ecommerce.orders` 
WHERE EXTRACT(YEAR FROM created_at) = 2024
"""
        else:
            return "SELECT COUNT(*) as total_orders FROM `bigquery-public-data.thelook_ecommerce.orders`"
    
    elif "users" in question_lower and ("count" in question_lower or "total" in question_lower):
        return "SELECT COUNT(*) as total_users FROM `bigquery-public-data.thelook_ecommerce.users`"
    
    elif "products" in question_lower and ("count" in question_lower or "total" in question_lower):
        return "SELECT COUNT(*) as total_products FROM `bigquery-public-data.thelook_ecommerce.products`"
    
    else:
        return "SELECT COUNT(*) as total_orders FROM `bigquery-public-data.thelook_ecommerce.orders`"

def execute_sql_tool(sql_query: str, tool_context: ToolContext) -> Dict[str, Any]:
    """Execute SQL query and return results."""
    
    try:
        logger.info(f"Executing SQL: {sql_query}")
        
        # Clean up SQL
        sql_query = sql_query.strip()
        if not sql_query.upper().startswith("SELECT"):
            return {"error": "Only SELECT queries are allowed"}
        
        # Add LIMIT if not present
        if "limit" not in sql_query.lower():
            sql_query += " LIMIT 1000"
        
        # Execute query
        client = get_bq_client()
        query_job = client.query(sql_query)
        results = query_job.result()
        
        # Convert results to list of dictionaries
        rows = []
        columns = []
        
        if results.schema:
            columns = [field.name for field in results.schema]
            for row in results:
                row_dict = {}
                for i, value in enumerate(row.values()):
                    if isinstance(value, datetime):
                        row_dict[columns[i]] = value.isoformat()
                    else:
                        row_dict[columns[i]] = value
                rows.append(row_dict)
        
        result = {
            "data": rows,
            "columns": [{"name": col, "type": "STRING"} for col in columns],
            "row_count": len(rows),
            "execution_time": 0.5,  # Placeholder
            "sql_query": sql_query,
            "status": "success"
        }
        
        tool_context.state["query_result"] = result
        logger.info(f"Query executed successfully: {len(rows)} rows returned")
        
        return result
        
    except Exception as e:
        error_msg = str(e)
        logger.error(f"SQL execution error: {error_msg}")
        
        result = {
            "data": [],
            "columns": [],
            "row_count": 0,
            "execution_time": 0.0,
            "sql_query": sql_query,
            "status": "error",
            "error_message": error_msg
        }
        
        tool_context.state["query_result"] = result
        return result

def generate_chart_recommendations_tool(tool_context: ToolContext) -> List[Dict[str, Any]]:
    """Generate chart recommendations based on query results."""
    
    query_result = tool_context.state.get("query_result")
    if not query_result or query_result.get("status") != "success":
        return []
    
    try:
        data = query_result.get("data", [])
        columns = query_result.get("columns", [])
        
        recommendations = []
        
        # Simple chart recommendation logic
        if len(columns) == 1 and len(data) == 1:
            # Single value - good for metric display or simple bar
            recommendations.append({
                "chart_type": "metric",
                "confidence": 0.9,
                "reasoning": "Single numeric value is best displayed as a metric",
                "config": {
                    "title": f"Total Count",
                    "value_column": columns[0]["name"]
                }
            })
            
        elif len(columns) == 2:
            # Two columns - good for bar chart, line chart, or pie chart
            recommendations.extend([
                {
                    "chart_type": "bar",
                    "confidence": 0.8,
                    "reasoning": "Two columns work well with bar charts for comparison",
                    "config": {
                        "x_column": columns[0]["name"],
                        "y_columns": [columns[1]["name"]],
                        "title": f"{columns[1]['name']} by {columns[0]['name']}"
                    }
                },
                {
                    "chart_type": "pie",
                    "confidence": 0.7,
                    "reasoning": "Can show distribution as pie chart if data represents parts of a whole",
                    "config": {
                        "label_column": columns[0]["name"],
                        "value_column": columns[1]["name"],
                        "title": f"Distribution of {columns[1]['name']}"
                    }
                }
            ])
            
        elif len(columns) > 2:
            # Multiple columns - good for table or multi-series charts
            recommendations.extend([
                {
                    "chart_type": "table",
                    "confidence": 0.9,
                    "reasoning": "Multiple columns are best displayed in a table format",
                    "config": {
                        "title": "Query Results",
                        "columns": [col["name"] for col in columns]
                    }
                },
                {
                    "chart_type": "bar",
                    "confidence": 0.6,
                    "reasoning": "Can create grouped bar chart with multiple series",
                    "config": {
                        "x_column": columns[0]["name"],
                        "y_columns": [col["name"] for col in columns[1:3]],  # Limit to 2 series
                        "title": "Multi-series Comparison"
                    }
                }
            ])
        
        # Limit to top 3 recommendations
        recommendations = recommendations[:3]
        
        tool_context.state["chart_recommendations"] = recommendations
        logger.info(f"Generated {len(recommendations)} chart recommendations")
        
        return recommendations
        
    except Exception as e:
        logger.error(f"Error generating chart recommendations: {e}")
        return []

def setup_before_agent_call(callback_context: CallbackContext):
    """Setup the agent before each call."""
    if "database_settings" not in callback_context.state:
        callback_context.state["database_settings"] = get_database_settings()

# Create the simple NL2SQL agent following ADK patterns
simple_nl2sql_agent = Agent(
    model="gemini-2.0-flash-exp",
    name="simple_nl2sql_agent",
    instruction="""
You are a helpful BigQuery NL2SQL assistant. Your job is to:

1. Take natural language questions about data
2. Generate appropriate SQL queries using the nl2sql_tool
3. Execute the queries using the execute_sql_tool  
4. Return the results in a clear, helpful format

Always use the tools provided to generate and execute SQL queries. 
Be helpful and explain what the results mean when appropriate.
""",
    tools=[nl2sql_tool, execute_sql_tool, generate_chart_recommendations_tool],
    before_agent_callback=setup_before_agent_call,
    generate_content_config=types.GenerateContentConfig(temperature=0.1),
)