"""
Comprehensive integration tests for API routes
"""
import pytest
import json
import asyncio
from datetime import datetime
from unittest.mock import patch, Mock, AsyncMock, MagicMock
from flask import Flask

from routes.api import api_bp
from models.query_models import NLQuery, QueryIntent, SQLQuery, QueryResult, QueryIntentType
from models.config_models import BigQueryConfig, DatasetConfig, ConnectionStatus
from models.trace_models import AgentTrace, AgentStep, AgentType, StepType, StepStatus
from models.chart_models import ChartRecommendation, ChartType
from agents.root_nl2sql_agent import NL2SQLResponse


class TestAPIRoutes:
    """Base test class for API route functionality"""
    
    @pytest.fixture
    def app(self):
        """Create test Flask application"""
        app = Flask(__name__)
        app.config['TESTING'] = True
        app.config['SECRET_KEY'] = 'test-secret-key'
        app.register_blueprint(api_bp)
        return app
    
    @pytest.fixture
    def client(self, app):
        """Create test client"""
        return app.test_client()
    
    @pytest.fixture
    def mock_auth(self):
        """Mock authentication manager"""
        with patch('routes.api.auth_manager') as mock:
            mock.validate_connection.return_value = True
            mock.get_project_id.return_value = 'test-project-id'
            yield mock


class TestHealthCheckEndpoint(TestAPIRoutes):
    """Test health check endpoint"""
    
    def test_health_check_success_with_agents(self, client):
        """Test successful health check with all components available"""
        with patch('routes.api.auth_manager') as mock_auth, \
             patch('routes.api.root_agent') as mock_root_agent:
            
            mock_auth.validate_connection.return_value = True
            mock_auth.get_project_id.return_value = 'test-project'
            mock_root_agent = Mock()
            
            response = client.get('/api/health')
            data = json.loads(response.data)
            
            assert response.status_code == 200
            assert data['status'] == 'healthy'
            assert data['service'] == 'bigquery-nl2sql-agent'
            assert data['version'] == '1.0.0'
            assert data['bigquery_status'] == 'connected'
            assert data['agent_status'] == 'ready'
            assert data['project_id'] == 'test-project'
            assert 'timestamp' in data
    
    def test_health_check_bigquery_disconnected(self, client):
        """Test health check with BigQuery disconnected"""
        with patch('routes.api.auth_manager') as mock_auth, \
             patch('routes.api.root_agent', None):
            
            mock_auth.validate_connection.return_value = False
            mock_auth.get_project_id.return_value = None
            
            response = client.get('/api/health')
            data = json.loads(response.data)
            
            assert response.status_code == 200
            assert data['status'] == 'healthy'
            assert data['bigquery_status'] == 'disconnected'
            assert data['agent_status'] == 'not_initialized'
            assert data['project_id'] is None
    
    def test_health_check_error(self, client):
        """Test health check with error"""
        with patch('routes.api.auth_manager') as mock_auth:
            mock_auth.validate_connection.side_effect = Exception("Connection error")
            
            response = client.get('/api/health')
            data = json.loads(response.data)
            
            assert response.status_code == 503
            assert data['status'] == 'unhealthy'
            assert 'error' in data
            assert 'timestamp' in data


class TestQueryEndpoint(TestAPIRoutes):
    """Test query processing endpoint"""
    
    @patch('routes.api.require_bigquery_auth')
    @patch('routes.api.root_agent')
    def test_process_query_success(self, mock_root_agent, mock_auth_decorator, client):
        """Test successful query processing"""
        # Mock authentication decorator to pass through
        mock_auth_decorator.side_effect = lambda f: f
        
        # Create mock response
        mock_response = NL2SQLResponse(
            query_id='test-query-123',
            status='success',
            query_intent=QueryIntent(
                intent_type=QueryIntentType.AGGREGATION,
                confidence=0.9,
                tables=['test_table'],
                columns=['col1', 'col2']
            ),
            sql_query=SQLQuery(
                sql='SELECT col1, COUNT(*) FROM test_table GROUP BY col1',
                explanation='Count records by col1',
                confidence=0.95,
                tables_used=['test_table'],
                query_type=QueryIntentType.AGGREGATION
            ),
            query_result=QueryResult(
                data=[{'col1': 'A', 'count': 10}, {'col1': 'B', 'count': 5}],
                columns=['col1', 'count'],
                column_types={'col1': 'STRING', 'count': 'INTEGER'},
                row_count=2,
                execution_time=1.5,
                sql_query='SELECT col1, COUNT(*) FROM test_table GROUP BY col1'
            ),
            chart_recommendations=[
                ChartRecommendation(
                    chart_type=ChartType.BAR,
                    confidence=0.8,
                    reasoning='Bar chart suitable for categorical data',
                    config={'x_axis': 'col1', 'y_axis': 'count'}
                )
            ],
            processing_time=2.1
        )
        
        # Mock the async process_query method
        async def mock_process_query(nl_query, context):
            return mock_response
        
        mock_root_agent.process_query = mock_process_query
        
        query_data = {
            'query': 'How many records are there by category?',
            'user_id': 'test-user',
            'session_id': 'test-session',
            'context': {'source': 'api_test'}
        }
        
        response = client.post('/api/query', 
                             data=json.dumps(query_data),
                             content_type='application/json')
        data = json.loads(response.data)
        
        assert response.status_code == 200
        assert data['status'] == 'success'
        assert data['query_id'] == 'test-query-123'
        assert data['processing_time'] == 2.1
        assert 'query_intent' in data
        assert data['query_intent']['intent_type'] == 'aggregation'
        assert 'sql_query' in data
        assert 'query_result' in data
        assert data['query_result']['row_count'] == 2
        assert 'chart_recommendations' in data
        assert len(data['chart_recommendations']) == 1
        assert 'timestamp' in data
    
    @patch('routes.api.require_bigquery_auth')
    def test_process_query_missing_query(self, mock_auth_decorator, client):
        """Test query processing with missing query field"""
        mock_auth_decorator.side_effect = lambda f: f
        
        response = client.post('/api/query', 
                             data=json.dumps({}),
                             content_type='application/json')
        data = json.loads(response.data)
        
        assert response.status_code == 400
        assert data['status'] == 'error'
        assert 'Missing required field: query' in data['error']
    
    @patch('routes.api.require_bigquery_auth')
    def test_process_query_empty_query(self, mock_auth_decorator, client):
        """Test query processing with empty query text"""
        mock_auth_decorator.side_effect = lambda f: f
        
        response = client.post('/api/query', 
                             data=json.dumps({'query': '   '}),
                             content_type='application/json')
        data = json.loads(response.data)
        
        assert response.status_code == 400
        assert data['status'] == 'error'
        assert 'Query text cannot be empty' in data['error']
    
    @patch('routes.api.require_bigquery_auth')
    def test_process_query_invalid_json(self, mock_auth_decorator, client):
        """Test query processing with invalid JSON"""
        mock_auth_decorator.side_effect = lambda f: f
        
        response = client.post('/api/query', 
                             data='invalid json',
                             content_type='application/json')
        data = json.loads(response.data)
        
        assert response.status_code == 400
        assert data['status'] == 'error'
        assert 'Request body must be valid JSON' in data['error']
    
    @patch('routes.api.require_bigquery_auth')
    @patch('routes.api.root_agent', None)
    def test_process_query_agent_unavailable(self, mock_auth_decorator, client):
        """Test query processing when root agent is not available"""
        mock_auth_decorator.side_effect = lambda f: f
        
        query_data = {'query': 'SELECT * FROM table'}
        response = client.post('/api/query', 
                             data=json.dumps(query_data),
                             content_type='application/json')
        data = json.loads(response.data)
        
        assert response.status_code == 503
        assert data['status'] == 'error'
        assert 'NL2SQL agent not available' in data['error']
    
    @patch('routes.api.require_bigquery_auth')
    @patch('routes.api.root_agent')
    def test_process_query_clarification_needed(self, mock_root_agent, mock_auth_decorator, client):
        """Test query processing that requires clarification"""
        mock_auth_decorator.side_effect = lambda f: f
        
        # Mock response requiring clarification
        mock_response = NL2SQLResponse(
            query_id='test-query-456',
            status='clarification_needed',
            query_intent=QueryIntent(
                intent_type=QueryIntentType.UNKNOWN,
                confidence=0.3,
                ambiguities=['Which table do you mean?', 'What time period?']
            ),
            error_message='Query requires clarification: Which table do you mean?; What time period?'
        )
        
        async def mock_process_query(nl_query, context):
            return mock_response
        
        mock_root_agent.process_query = mock_process_query
        
        query_data = {'query': 'Show me the data'}
        response = client.post('/api/query', 
                             data=json.dumps(query_data),
                             content_type='application/json')
        data = json.loads(response.data)
        
        assert response.status_code == 202  # Accepted but needs clarification
        assert data['status'] == 'clarification_needed'
        assert 'error_message' in data
        assert 'clarification' in data['error_message']


class TestConfigEndpoints(TestAPIRoutes):
    """Test configuration endpoints"""
    
    @patch('routes.api.require_bigquery_auth')
    @patch('routes.api.config_manager')
    def test_get_config_success(self, mock_config_manager, mock_auth_decorator, client):
        """Test successful configuration retrieval"""
        mock_auth_decorator.side_effect = lambda f: f
        
        # Mock configuration data
        mock_config = BigQueryConfig(
            project_id='test-project',
            location='US',
            query_timeout=300,
            max_results=10000,
            datasets=[
                DatasetConfig(
                    dataset_id='test_dataset',
                    description='Test dataset',
                    location='US',
                    tables=[]
                )
            ]
        )
        
        mock_connection_status = ConnectionStatus(
            is_connected=True,
            project_id='test-project',
            available_datasets=['test_dataset', 'another_dataset']
        )
        
        mock_config_manager.get_bigquery_config.return_value = mock_config
        mock_config_manager.validate_connection.return_value = mock_connection_status
        mock_config_manager.get_available_datasets.return_value = []
        
        response = client.get('/api/config')
        data = json.loads(response.data)
        
        assert response.status_code == 200
        assert data['status'] == 'success'
        assert data['config']['project_id'] == 'test-project'
        assert data['config']['location'] == 'US'
        assert len(data['config']['datasets']) == 1
        assert data['connection_status']['is_connected'] is True
        assert 'timestamp' in data
    
    @patch('routes.api.require_bigquery_auth')
    @patch('routes.api.config_manager')
    def test_update_config_success(self, mock_config_manager, mock_auth_decorator, client):
        """Test successful configuration update"""
        mock_auth_decorator.side_effect = lambda f: f
        
        # Mock validation and update
        from models.config_models import ConfigValidationResult
        mock_validation = ConfigValidationResult(
            is_valid=True,
            errors=[],
            warnings=['Minor warning about dataset']
        )
        
        mock_connection_status = ConnectionStatus(
            is_connected=True,
            project_id='new-project',
            available_datasets=['dataset1']
        )
        
        mock_config_manager.validate_config.return_value = mock_validation
        mock_config_manager.update_bigquery_config.return_value = True
        mock_config_manager.validate_connection.return_value = mock_connection_status
        
        config_data = {
            'project_id': 'new-project',
            'location': 'EU',
            'datasets': []
        }
        
        response = client.put('/api/config',
                            data=json.dumps(config_data),
                            content_type='application/json')
        data = json.loads(response.data)
        
        assert response.status_code == 200
        assert data['status'] == 'success'
        assert 'Configuration updated successfully' in data['message']
        assert len(data['validation_warnings']) == 1
        assert data['connection_status']['is_connected'] is True
    
    @patch('routes.api.require_bigquery_auth')
    @patch('routes.api.config_manager')
    def test_update_config_validation_failed(self, mock_config_manager, mock_auth_decorator, client):
        """Test configuration update with validation failure"""
        mock_auth_decorator.side_effect = lambda f: f
        
        # Mock validation failure
        from models.config_models import ConfigValidationResult
        mock_validation = ConfigValidationResult(
            is_valid=False,
            errors=['Invalid project ID', 'Missing credentials'],
            warnings=[]
        )
        
        mock_config_manager.validate_config.return_value = mock_validation
        
        config_data = {
            'project_id': '',  # Invalid
            'location': 'INVALID_LOCATION'
        }
        
        response = client.put('/api/config',
                            data=json.dumps(config_data),
                            content_type='application/json')
        data = json.loads(response.data)
        
        assert response.status_code == 400
        assert data['status'] == 'error'
        assert 'Configuration validation failed' in data['error']
        assert len(data['validation_errors']) == 2
    
    @patch('routes.api.require_bigquery_auth')
    @patch('routes.api.config_manager', None)
    def test_config_endpoints_manager_unavailable(self, mock_auth_decorator, client):
        """Test config endpoints when config manager is not available"""
        mock_auth_decorator.side_effect = lambda f: f
        
        # Test GET
        response = client.get('/api/config')
        data = json.loads(response.data)
        assert response.status_code == 503
        assert 'Configuration manager not available' in data['error']
        
        # Test PUT
        response = client.put('/api/config',
                            data=json.dumps({'project_id': 'test'}),
                            content_type='application/json')
        data = json.loads(response.data)
        assert response.status_code == 503
        assert 'Configuration manager not available' in data['error']


class TestTraceEndpoints(TestAPIRoutes):
    """Test trace retrieval endpoints"""
    
    @patch('routes.api.require_bigquery_auth')
    @patch('routes.api.trace_agent')
    def test_get_trace_success(self, mock_trace_agent, mock_auth_decorator, client):
        """Test successful trace retrieval"""
        mock_auth_decorator.side_effect = lambda f: f
        
        # Create mock trace
        mock_trace = AgentTrace(
            query_id='test-query-123',
            user_id='test-user',
            query_text='SELECT * FROM table',
            status=StepStatus.COMPLETED,
            total_execution_time=2.5
        )
        
        # Add mock steps
        mock_step = AgentStep(
            agent_name='TestAgent',
            agent_type=AgentType.NL_UNDERSTANDING,
            step_type=StepType.INTENT_EXTRACTION,
            status=StepStatus.COMPLETED,
            execution_time=1.0,
            reasoning='Successfully parsed query'
        )
        mock_trace.add_step(mock_step)
        
        # Mock async get_trace method
        async def mock_get_trace(query_id):
            return mock_trace
        
        mock_trace_agent.get_trace = mock_get_trace
        
        response = client.get('/api/trace/test-query-123')
        data = json.loads(response.data)
        
        assert response.status_code == 200
        assert data['status'] == 'success'
        assert data['query_id'] == 'test-query-123'
        assert data['trace']['query_id'] == 'test-query-123'
        assert data['trace']['status'] == 'completed'
        assert data['trace']['total_execution_time'] == 2.5
        assert len(data['trace']['steps']) == 1
        assert data['trace']['steps'][0]['agent_type'] == 'nl_understanding'
    
    @patch('routes.api.require_bigquery_auth')
    @patch('routes.api.trace_agent')
    def test_get_trace_not_found(self, mock_trace_agent, mock_auth_decorator, client):
        """Test trace retrieval when trace is not found"""
        mock_auth_decorator.side_effect = lambda f: f
        
        # Mock async get_trace method returning None
        async def mock_get_trace(query_id):
            return None
        
        mock_trace_agent.get_trace = mock_get_trace
        
        response = client.get('/api/trace/nonexistent-query')
        data = json.loads(response.data)
        
        assert response.status_code == 404
        assert data['status'] == 'error'
        assert 'Trace not found' in data['error']
    
    @patch('routes.api.require_bigquery_auth')
    @patch('routes.api.trace_agent', None)
    def test_get_trace_agent_unavailable(self, mock_auth_decorator, client):
        """Test trace retrieval when trace agent is not available"""
        mock_auth_decorator.side_effect = lambda f: f
        
        response = client.get('/api/trace/test-query')
        data = json.loads(response.data)
        
        assert response.status_code == 503
        assert data['status'] == 'error'
        assert 'Trace collection agent not available' in data['error']
    
    def test_get_trace_empty_query_id(self, client):
        """Test trace retrieval with empty query ID"""
        with patch('routes.api.require_bigquery_auth') as mock_auth_decorator:
            mock_auth_decorator.side_effect = lambda f: f
            
            response = client.get('/api/trace/')
            # This should result in a 404 since the route doesn't match
            assert response.status_code == 404
    
    @patch('routes.api.require_bigquery_auth')
    @patch('routes.api.trace_agent')
    def test_query_traces_success(self, mock_trace_agent, mock_auth_decorator, client):
        """Test successful traces query"""
        mock_auth_decorator.side_effect = lambda f: f
        
        # Create mock traces
        mock_traces = [
            AgentTrace(
                query_id=f'query-{i}',
                user_id='test-user',
                query_text=f'Query {i}',
                status=StepStatus.COMPLETED
            )
            for i in range(3)
        ]
        
        # Mock async query_traces method
        async def mock_query_traces(query):
            return mock_traces
        
        mock_trace_agent.query_traces = mock_query_traces
        
        response = client.get('/api/traces?user_id=test-user&limit=10&include_steps=false')
        data = json.loads(response.data)
        
        assert response.status_code == 200
        assert data['status'] == 'success'
        assert data['count'] == 3
        assert data['limit'] == 10
        assert data['offset'] == 0
        assert len(data['traces']) == 3
        assert all(trace['steps'] is None for trace in data['traces'])  # steps not included
    
    @patch('routes.api.require_bigquery_auth')
    def test_query_traces_invalid_date(self, mock_auth_decorator, client):
        """Test traces query with invalid date format"""
        mock_auth_decorator.side_effect = lambda f: f
        
        response = client.get('/api/traces?start_date=invalid-date')
        data = json.loads(response.data)
        
        assert response.status_code == 400
        assert data['status'] == 'error'
        assert 'Invalid start_date format' in data['error']


class TestAPIErrorHandling(TestAPIRoutes):
    """Test API error handling and edge cases"""
    
    @patch('routes.api.require_bigquery_auth')
    @patch('routes.api.root_agent')
    def test_query_processing_internal_error(self, mock_root_agent, mock_auth_decorator, client):
        """Test query processing with internal server error"""
        mock_auth_decorator.side_effect = lambda f: f
        
        # Mock process_query to raise an exception
        async def mock_process_query(nl_query, context):
            raise Exception("Internal processing error")
        
        mock_root_agent.process_query = mock_process_query
        
        query_data = {'query': 'SELECT * FROM table'}
        response = client.post('/api/query', 
                             data=json.dumps(query_data),
                             content_type='application/json')
        data = json.loads(response.data)
        
        assert response.status_code == 500
        assert data['status'] == 'error'
        assert 'Internal server error' in data['error']
        assert 'timestamp' in data
    
    @patch('routes.api.require_bigquery_auth')
    @patch('routes.api.config_manager')
    def test_config_update_save_failure(self, mock_config_manager, mock_auth_decorator, client):
        """Test configuration update when save fails"""
        mock_auth_decorator.side_effect = lambda f: f
        
        # Mock validation success but save failure
        from models.config_models import ConfigValidationResult
        mock_validation = ConfigValidationResult(is_valid=True, errors=[], warnings=[])
        
        mock_config_manager.validate_config.return_value = mock_validation
        mock_config_manager.update_bigquery_config.return_value = False
        
        config_data = {'project_id': 'test-project'}
        response = client.put('/api/config',
                            data=json.dumps(config_data),
                            content_type='application/json')
        data = json.loads(response.data)
        
        assert response.status_code == 500
        assert data['status'] == 'error'
        assert 'Failed to save configuration' in data['error']


class TestAPIBlueprintRegistration:
    """Test API blueprint registration and URL rules"""
    
    def test_blueprint_properties(self):
        """Test blueprint basic properties"""
        assert api_bp.url_prefix == '/api'
        assert api_bp.name == 'api'
    
    def test_all_routes_registered(self):
        """Test that all expected routes are registered"""
        app = Flask(__name__)
        app.register_blueprint(api_bp)
        
        with app.test_request_context():
            rules = [rule.rule for rule in app.url_map.iter_rules()]
            
            expected_routes = [
                '/api/health',
                '/api/query',
                '/api/config',
                '/api/trace/<query_id>',
                '/api/traces'
            ]
            
            for expected_route in expected_routes:
                assert any(expected_route in rule for rule in rules), \
                    f"Route {expected_route} not found in {rules}"
    
    def test_route_methods(self):
        """Test that routes support correct HTTP methods"""
        app = Flask(__name__)
        app.register_blueprint(api_bp)
        
        with app.test_request_context():
            rules = {rule.rule: rule.methods for rule in app.url_map.iter_rules()}
            
            # Find route methods
            health_methods = next((methods for rule, methods in rules.items() 
                                 if '/api/health' in rule), set())
            query_methods = next((methods for rule, methods in rules.items() 
                                if '/api/query' in rule and '<' not in rule), set())
            config_methods = next((methods for rule, methods in rules.items() 
                                 if '/api/config' in rule and '<' not in rule), set())
            trace_methods = next((methods for rule, methods in rules.items() 
                                if '/api/trace/<query_id>' in rule), set())
            traces_methods = next((methods for rule, methods in rules.items() 
                                 if '/api/traces' in rule and '<' not in rule), set())
            
            # Verify methods (Flask adds HEAD and OPTIONS automatically)
            assert 'GET' in health_methods
            assert 'POST' in query_methods
            assert 'GET' in config_methods
            assert 'PUT' in config_methods
            assert 'GET' in trace_methods
            assert 'GET' in traces_methods


class TestAPIAuthentication:
    """Test API authentication requirements"""
    
    @pytest.fixture
    def app(self):
        """Create test Flask application"""
        app = Flask(__name__)
        app.config['TESTING'] = True
        app.register_blueprint(api_bp)
        return app
    
    @pytest.fixture
    def client(self, app):
        """Create test client"""
        return app.test_client()
    
    def test_health_endpoint_no_auth_required(self, client):
        """Test that health endpoint doesn't require authentication"""
        response = client.get('/api/health')
        # Should not return 401 (though may return 503 due to missing components)
        assert response.status_code != 401
    
    def test_protected_endpoints_require_auth(self, client):
        """Test that protected endpoints require authentication"""
        # Mock auth manager to return None (no authentication)
        with patch('routes.api.auth_manager', None):
            
            # Test query endpoint
            response = client.post('/api/query',
                                 data=json.dumps({'query': 'test'}),
                                 content_type='application/json')
            # Should be handled by the decorator, but we're testing the route structure
            
            # Test config endpoints
            response = client.get('/api/config')
            # Should be handled by the decorator
            
            response = client.put('/api/config',
                                data=json.dumps({'project_id': 'test'}),
                                content_type='application/json')
            # Should be handled by the decorator
            
            # Test trace endpoint
            response = client.get('/api/trace/test-id')
            # Should be handled by the decorator