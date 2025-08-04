"""
API routes for BigQuery NL2SQL Agent
"""
import logging
import asyncio
from datetime import datetime
from flask import Blueprint, request, jsonify, current_app
from pydantic import ValidationError
from google.adk.agents.invocation_context import InvocationContext
from google.adk.sessions import Session, BaseSessionService

from middleware.auth import require_bigquery_auth, auth_manager
# Using simple agent approach - minimal imports needed

logger = logging.getLogger(__name__)

# Create API blueprint
api_bp = Blueprint('api', __name__, url_prefix='/api')

# Simple approach - no complex initialization needed
def init_api_components():
    """Initialize API components - simple approach"""
    logger.info("Simple API components initialized successfully")

@api_bp.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint for system monitoring"""
    try:
        # Check BigQuery connection
        bigquery_status = 'disconnected'
        project_id = None
        
        if auth_manager:
            bigquery_status = 'connected' if auth_manager.validate_connection() else 'disconnected'
            project_id = auth_manager.get_project_id() if bigquery_status == 'connected' else None
        
        # Check agent status - simple approach always ready
        agent_status = 'ready'
        
        return jsonify({
            'status': 'healthy',
            'service': 'bigquery-nl2sql-agent',
            'version': '1.0.0',
            'bigquery_status': bigquery_status,
            'agent_status': agent_status,
            'project_id': project_id,
            'timestamp': datetime.utcnow().isoformat()
        }), 200
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return jsonify({
            'status': 'unhealthy',
            'service': 'bigquery-nl2sql-agent',
            'error': str(e),
            'timestamp': datetime.utcnow().isoformat()
        }), 503

@api_bp.route('/query', methods=['POST'])
@require_bigquery_auth
def process_query():
    """Process natural language queries using simple approach"""
    try:
        # Validate request data
        data = request.get_json(force=True, silent=True)
        
        if not data:
            return jsonify({
                'error': 'Request body must be valid JSON',
                'status': 'error'
            }), 400
        
        if 'query' not in data:
            return jsonify({
                'error': 'Missing required field: query',
                'status': 'error'
            }), 400
        
        query_text = data.get('query', '').strip()
        if not query_text:
            return jsonify({
                'error': 'Query text cannot be empty',
                'status': 'error'
            }), 400
        
        user_id = data.get('user_id', 'anonymous')
        
        logger.info(f"Processing query from user {user_id}: {query_text}")
        
        # Use the simple tools directly
        class SimpleToolContext:
            def __init__(self):
                self.state = {}
        
        tool_context = SimpleToolContext()
        
        # Import and use the simple tools
        from agents.simple_nl2sql_agent import nl2sql_tool, execute_sql_tool, generate_chart_recommendations_tool
        
        # Generate SQL
        sql_query = nl2sql_tool(query_text, tool_context)
        
        # Execute SQL
        query_result = execute_sql_tool(sql_query, tool_context)
        
        # Generate chart recommendations
        chart_recommendations = generate_chart_recommendations_tool(tool_context)
        
        # Format response to match expected frontend format
        response_data = {
            'query_id': f"query_{datetime.utcnow().timestamp()}",
            'status': 'success' if query_result.get('status') == 'success' else 'error',
            'processing_time': query_result.get('execution_time', 0.0),
            'timestamp': datetime.utcnow().isoformat()
        }
        
        # Add SQL query info
        if sql_query:
            response_data['sql_query'] = {
                'sql': sql_query,
                'explanation': f"Generated SQL query to answer: {query_text}",
                'confidence': 0.9,
                'tables_used': ['orders'] if 'orders' in sql_query else []
            }
        
        # Add query result
        if query_result:
            response_data['query_result'] = query_result
        
        # Add chart recommendations
        if chart_recommendations:
            response_data['chart_recommendations'] = chart_recommendations
        
        # Add error message if present
        if query_result.get('status') == 'error':
            response_data['error_message'] = query_result.get('error_message', 'Query execution failed')
        
        status_code = 200 if response_data['status'] == 'success' else 422
        
        logger.info(f"Query processed successfully: {response_data['query_id']}")
        return jsonify(response_data), status_code
        
    except Exception as e:
        logger.error(f"Error processing query: {e}", exc_info=True)
        return jsonify({
            'error': 'Internal server error while processing query',
            'details': str(e),
            'status': 'error',
            'timestamp': datetime.utcnow().isoformat()
        }), 500

@api_bp.route('/config', methods=['GET', 'PUT'])
@require_bigquery_auth
def handle_config():
    """Handle system configuration - GET to retrieve, PUT to update"""
    if request.method == 'GET':
        return get_config()
    elif request.method == 'PUT':
        return update_config()

def get_config():
    """Get current system configuration"""
    try:
        if not config_manager:
            return jsonify({
                'error': 'Configuration manager not available',
                'status': 'error'
            }), 503
        
        # Get current configuration
        config = config_manager.get_bigquery_config()
        
        # Get connection status
        connection_status = config_manager.validate_connection()
        
        # Get available datasets
        available_datasets = []
        if connection_status.is_connected:
            try:
                available_datasets = config_manager.get_available_datasets()
            except Exception as e:
                logger.warning(f"Could not retrieve available datasets: {e}")
        
        response_data = {
            'status': 'success',
            'config': {
                'project_id': config.project_id,
                'location': config.location,
                'query_timeout': config.query_timeout,
                'max_results': config.max_results,
                'datasets': [
                    {
                        'dataset_id': ds.dataset_id,
                        'description': ds.description,
                        'location': ds.location,
                        'table_count': len(ds.tables),
                        'tables': [
                            {
                                'table_id': tbl.table_id,
                                'description': tbl.description,
                                'column_count': len(tbl.columns),
                                'row_count': tbl.row_count,
                                'sample_queries': tbl.sample_queries
                            }
                            for tbl in ds.tables
                        ]
                    }
                    for ds in config.datasets
                ]
            },
            'connection_status': {
                'is_connected': connection_status.is_connected,
                'project_id': connection_status.project_id,
                'error_message': connection_status.error_message,
                'last_checked': connection_status.last_checked.isoformat(),
                'available_datasets': connection_status.available_datasets
            },
            'discovered_datasets': [
                {
                    'dataset_id': ds.dataset_id,
                    'project_id': ds.project_id,
                    'location': ds.location,
                    'description': ds.description,
                    'table_count': ds.table_count,
                    'creation_time': ds.creation_time.isoformat() if ds.creation_time else None,
                    'last_modified': ds.last_modified.isoformat() if ds.last_modified else None
                }
                for ds in available_datasets
            ],
            'timestamp': datetime.utcnow().isoformat()
        }
        
        return jsonify(response_data), 200
        
    except Exception as e:
        logger.error(f"Error getting configuration: {e}")
        return jsonify({
            'error': 'Failed to retrieve configuration',
            'details': str(e),
            'status': 'error',
            'timestamp': datetime.utcnow().isoformat()
        }), 500

def update_config():
    """Update system configuration"""
    try:
        if not config_manager:
            return jsonify({
                'error': 'Configuration manager not available',
                'status': 'error'
            }), 503
        
        # Validate request data
        data = request.get_json(force=True, silent=True)
        
        if not data:
            return jsonify({
                'error': 'Request body must be valid JSON',
                'status': 'error'
            }), 400
        
        # Create BigQuery config object
        try:
            new_config = BigQueryConfig(**data)
        except ValidationError as e:
            return jsonify({
                'error': 'Invalid configuration data',
                'details': e.errors(),
                'status': 'error'
            }), 400
        
        # Validate configuration
        validation_result = config_manager.validate_config(new_config)
        
        if not validation_result.is_valid:
            return jsonify({
                'error': 'Configuration validation failed',
                'validation_errors': validation_result.errors,
                'validation_warnings': validation_result.warnings,
                'status': 'error'
            }), 400
        
        # Save configuration
        success = config_manager.update_bigquery_config(new_config)
        
        if not success:
            return jsonify({
                'error': 'Failed to save configuration',
                'status': 'error'
            }), 500
        
        # Test connection with new configuration
        connection_status = config_manager.validate_connection()
        
        # Reinitialize root agent with new configuration
        global root_agent
        try:
            root_agent = RootNL2SQLAgent(
                bigquery_config=new_config,
                enable_tracing=True
            )
            logger.info("Root agent reinitialized with new configuration")
        except Exception as e:
            logger.warning(f"Failed to reinitialize root agent: {e}")
        
        response_data = {
            'status': 'success',
            'message': 'Configuration updated successfully',
            'validation_warnings': validation_result.warnings,
            'connection_status': {
                'is_connected': connection_status.is_connected,
                'project_id': connection_status.project_id,
                'error_message': connection_status.error_message,
                'available_datasets': connection_status.available_datasets
            },
            'timestamp': datetime.utcnow().isoformat()
        }
        
        return jsonify(response_data), 200
        
    except Exception as e:
        logger.error(f"Error updating configuration: {e}")
        return jsonify({
            'error': 'Failed to update configuration',
            'details': str(e),
            'status': 'error',
            'timestamp': datetime.utcnow().isoformat()
        }), 500

@api_bp.route('/trace/<query_id>', methods=['GET'])
@require_bigquery_auth
def get_trace(query_id):
    """Get execution trace for a query"""
    try:
        if not trace_agent:
            return jsonify({
                'error': 'Trace collection agent not available',
                'status': 'error'
            }), 503
        
        # Validate query_id
        if not query_id or not query_id.strip():
            return jsonify({
                'error': 'Query ID cannot be empty',
                'status': 'error'
            }), 400
        
        # Get trace from trace agent
        logger.info(f"Retrieving trace for query: {query_id}")
        
        # Run async method in sync context
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            trace = loop.run_until_complete(trace_agent.get_trace(query_id))
        finally:
            loop.close()
        
        if not trace:
            return jsonify({
                'error': f'Trace not found for query ID: {query_id}',
                'status': 'error'
            }), 404
        
        # Format trace for response
        response_data = {
            'query_id': query_id,
            'status': 'success',
            'trace': {
                'trace_id': trace.trace_id,
                'query_id': trace.query_id,
                'user_id': trace.user_id,
                'session_id': trace.session_id,
                'query_text': trace.query_text,
                'status': trace.status.value,
                'start_time': trace.start_time.isoformat(),
                'end_time': trace.end_time.isoformat() if trace.end_time else None,
                'total_execution_time': trace.total_execution_time,
                'error_summary': trace.error_summary,
                'performance_metrics': trace.performance_metrics,
                'steps': [
                    {
                        'step_id': step.step_id,
                        'agent_name': step.agent_name,
                        'agent_type': step.agent_type.value,
                        'step_type': step.step_type.value,
                        'status': step.status.value,
                        'start_time': step.start_time.isoformat(),
                        'end_time': step.end_time.isoformat() if step.end_time else None,
                        'execution_time': step.execution_time,
                        'input_data': step.input_data,
                        'output_data': step.output_data,
                        'reasoning': step.reasoning,
                        'confidence': step.confidence,
                        'error_message': step.error_message,
                        'parent_step_id': step.parent_step_id
                    }
                    for step in trace.steps
                ]
            },
            'timestamp': datetime.utcnow().isoformat()
        }
        
        logger.info(f"Trace retrieved successfully for query: {query_id}")
        return jsonify(response_data), 200
        
    except Exception as e:
        logger.error(f"Error getting trace for query {query_id}: {e}")
        return jsonify({
            'error': 'Failed to retrieve trace',
            'details': str(e),
            'status': 'error',
            'timestamp': datetime.utcnow().isoformat()
        }), 500

# Additional utility endpoints

@api_bp.route('/traces', methods=['GET'])
@require_bigquery_auth
def query_traces():
    """Query traces with filtering options"""
    try:
        if not trace_agent:
            return jsonify({
                'error': 'Trace collection agent not available',
                'status': 'error'
            }), 503
        
        # Parse query parameters
        user_id = request.args.get('user_id')
        session_id = request.args.get('session_id')
        status = request.args.get('status')
        limit = min(int(request.args.get('limit', 100)), 1000)  # Cap at 1000
        offset = int(request.args.get('offset', 0))
        include_steps = request.args.get('include_steps', 'true').lower() == 'true'
        
        # Parse date filters
        start_date = None
        end_date = None
        
        if request.args.get('start_date'):
            try:
                start_date = datetime.fromisoformat(request.args.get('start_date'))
            except ValueError:
                return jsonify({
                    'error': 'Invalid start_date format. Use ISO format (YYYY-MM-DDTHH:MM:SS)',
                    'status': 'error'
                }), 400
        
        if request.args.get('end_date'):
            try:
                end_date = datetime.fromisoformat(request.args.get('end_date'))
            except ValueError:
                return jsonify({
                    'error': 'Invalid end_date format. Use ISO format (YYYY-MM-DDTHH:MM:SS)',
                    'status': 'error'
                }), 400
        
        # Create trace query
        try:
            trace_query = TraceQuery(
                user_id=user_id,
                session_id=session_id,
                status=status,
                start_date=start_date,
                end_date=end_date,
                limit=limit,
                offset=offset,
                include_steps=include_steps
            )
        except ValidationError as e:
            return jsonify({
                'error': 'Invalid query parameters',
                'details': e.errors(),
                'status': 'error'
            }), 400
        
        # Query traces
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            traces = loop.run_until_complete(trace_agent.query_traces(trace_query))
        finally:
            loop.close()
        
        # Format response
        response_data = {
            'status': 'success',
            'count': len(traces),
            'limit': limit,
            'offset': offset,
            'traces': [
                {
                    'trace_id': trace.trace_id,
                    'query_id': trace.query_id,
                    'user_id': trace.user_id,
                    'session_id': trace.session_id,
                    'query_text': trace.query_text,
                    'status': trace.status.value,
                    'start_time': trace.start_time.isoformat(),
                    'end_time': trace.end_time.isoformat() if trace.end_time else None,
                    'total_execution_time': trace.total_execution_time,
                    'error_summary': trace.error_summary,
                    'step_count': len(trace.steps) if include_steps else None,
                    'steps': [
                        {
                            'step_id': step.step_id,
                            'agent_type': step.agent_type.value,
                            'step_type': step.step_type.value,
                            'status': step.status.value,
                            'execution_time': step.execution_time,
                            'reasoning': step.reasoning
                        }
                        for step in trace.steps
                    ] if include_steps else None
                }
                for trace in traces
            ],
            'timestamp': datetime.utcnow().isoformat()
        }
        
        return jsonify(response_data), 200
        
    except Exception as e:
        logger.error(f"Error querying traces: {e}")
        return jsonify({
            'error': 'Failed to query traces',
            'details': str(e),
            'status': 'error',
            'timestamp': datetime.utcnow().isoformat()
        }), 500

# Note: Component initialization is handled in app.py during app creation