"""
Simple API routes using ADK-style agent
"""
import logging
from datetime import datetime
from flask import Blueprint, request, jsonify

from middleware.auth import require_bigquery_auth

logger = logging.getLogger(__name__)

# Create API blueprint
simple_api_bp = Blueprint('simple_api', __name__, url_prefix='/api/simple')



@simple_api_bp.route('/health', methods=['GET'])
def health_check():
    """Simple health check"""
    return jsonify({
        'status': 'healthy',
        'service': 'simple-nl2sql-agent',
        'timestamp': datetime.utcnow().isoformat()
    })

@simple_api_bp.route('/query', methods=['POST'])
@require_bigquery_auth
def process_simple_query():
    """Process query using simple ADK-style agent"""
    
    try:
        # Get request data
        data = request.get_json(force=True, silent=True)
        if not data or 'query' not in data:
            return jsonify({
                'error': 'Missing required field: query',
                'status': 'error'
            }), 400
        
        query_text = data.get('query', '').strip()
        user_id = data.get('user_id', 'api-user')
        
        logger.info(f"Processing simple query: {query_text}")
        
        # Use the tools directly for simplicity
        class SimpleToolContext:
            def __init__(self):
                self.state = {}
        
        tool_context = SimpleToolContext()
        
        # Process query using the tools directly
        from agents.simple_nl2sql_agent import nl2sql_tool, execute_sql_tool, generate_chart_recommendations_tool
        
        # Generate SQL
        sql_query = nl2sql_tool(query_text, tool_context)
        
        # Execute SQL
        query_result = execute_sql_tool(sql_query, tool_context)
        
        # Generate chart recommendations
        chart_recommendations = generate_chart_recommendations_tool(tool_context)
        
        # Create a simple response
        if query_result.get("status") == "success":
            row_count = query_result.get("row_count", 0)
            response_text = f"I found {row_count} result(s) for your query. The SQL query was: {sql_query}"
        else:
            response_text = f"There was an error executing your query: {query_result.get('error_message', 'Unknown error')}"
            
        # Format response
        result = {
            'query_id': f"simple_{datetime.utcnow().timestamp()}",
            'status': 'success' if query_result.get('status') == 'success' else 'error',
            'agent_response': response_text,
            'sql_query': {'sql': sql_query, 'explanation': response_text, 'confidence': 0.9},
            'query_result': query_result,
            'chart_recommendations': chart_recommendations,
            'timestamp': datetime.utcnow().isoformat()
        }
        
        logger.info(f"Simple query processed successfully")
        return jsonify(result), 200
            
    except Exception as e:
        logger.error(f"Error processing simple query: {e}", exc_info=True)
        return jsonify({
            'error': 'Internal server error',
            'details': str(e),
            'status': 'error',
            'timestamp': datetime.utcnow().isoformat()
        }), 500