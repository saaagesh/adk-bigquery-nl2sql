#!/usr/bin/env python3
"""
Integration test script for API endpoints
"""
import json
from flask import Flask
from unittest.mock import patch, Mock, MagicMock
from routes.api import api_bp

def test_api_endpoints():
    """Test all API endpoints with mocked authentication"""
    
    app = Flask(__name__)
    app.config['TESTING'] = True
    app.register_blueprint(api_bp)
    
    # Mock the auth manager at the middleware level
    with patch('middleware.auth.auth_manager') as mock_auth_manager, \
         patch('routes.api.config_manager') as mock_config_manager, \
         patch('routes.api.root_agent') as mock_root_agent, \
         patch('routes.api.trace_agent') as mock_trace_agent:
        
        # Setup auth manager mock
        mock_client = Mock()
        mock_auth_manager.get_client.return_value = mock_client
        mock_auth_manager.get_project_id.return_value = 'test-project'
        mock_auth_manager.validate_connection.return_value = True
        
        # Mock config manager
        from models.config_models import BigQueryConfig, ConnectionStatus
        mock_config = BigQueryConfig(project_id='test-project', datasets=[])
        mock_connection_status = ConnectionStatus(is_connected=True, project_id='test-project')
        
        mock_config_manager.get_bigquery_config.return_value = mock_config
        mock_config_manager.validate_connection.return_value = mock_connection_status
        mock_config_manager.get_available_datasets.return_value = []
        
        # Mock root agent
        from agents.root_nl2sql_agent import NL2SQLResponse
        from models.query_models import QueryIntent, QueryIntentType
        
        mock_response = NL2SQLResponse(
            query_id='test-123',
            status='success',
            query_intent=QueryIntent(
                intent_type=QueryIntentType.AGGREGATION,
                confidence=0.9,
                tables=['test_table'],
                columns=['col1']
            )
        )
        
        async def mock_process_query(nl_query, context):
            return mock_response
        
        mock_root_agent.process_query = mock_process_query
        
        # Mock trace agent
        from models.trace_models import AgentTrace, StepStatus
        mock_trace = AgentTrace(
            query_id='test-123',
            user_id='test-user',
            query_text='test query',
            status=StepStatus.COMPLETED
        )
        
        async def mock_get_trace(query_id):
            return mock_trace
        
        async def mock_query_traces(query):
            return [mock_trace]
        
        mock_trace_agent.get_trace = mock_get_trace
        mock_trace_agent.query_traces = mock_query_traces
        
        with app.test_client() as client:
            print("Testing API endpoints...")
            
            # Test health endpoint
            print("\n1. Testing health endpoint...")
            response = client.get('/api/health')
            print(f"   Status: {response.status_code}")
            data = response.get_json()
            print(f"   Response: {data['status']} - {data['service']}")
            assert response.status_code == 200
            assert data['status'] == 'healthy'
            
            # Test query endpoint
            print("\n2. Testing query endpoint...")
            query_data = {
                'query': 'How many records are there?',
                'user_id': 'test-user'
            }
            response = client.post('/api/query',
                                 data=json.dumps(query_data),
                                 content_type='application/json')
            print(f"   Status: {response.status_code}")
            data = response.get_json()
            print(f"   Query ID: {data.get('query_id')}")
            print(f"   Status: {data.get('status')}")
            assert response.status_code == 200
            assert data['status'] == 'success'
            
            # Test config GET endpoint
            print("\n3. Testing config GET endpoint...")
            response = client.get('/api/config')
            print(f"   Status: {response.status_code}")
            data = response.get_json()
            print(f"   Project ID: {data['config']['project_id']}")
            print(f"   Connection: {data['connection_status']['is_connected']}")
            assert response.status_code == 200
            assert data['status'] == 'success'
            
            # Test config PUT endpoint
            print("\n4. Testing config PUT endpoint...")
            config_data = {
                'project_id': 'new-test-project',
                'location': 'US',
                'datasets': []
            }
            
            # Mock validation and update
            from models.config_models import ConfigValidationResult
            mock_validation = ConfigValidationResult(is_valid=True, errors=[], warnings=[])
            mock_config_manager.validate_config.return_value = mock_validation
            mock_config_manager.update_bigquery_config.return_value = True
            
            response = client.put('/api/config',
                                data=json.dumps(config_data),
                                content_type='application/json')
            print(f"   Status: {response.status_code}")
            data = response.get_json()
            print(f"   Message: {data.get('message')}")
            assert response.status_code == 200
            assert data['status'] == 'success'
            
            # Test trace endpoint
            print("\n5. Testing trace endpoint...")
            response = client.get('/api/trace/test-123')
            print(f"   Status: {response.status_code}")
            data = response.get_json()
            print(f"   Trace ID: {data['trace']['trace_id']}")
            print(f"   Query ID: {data['trace']['query_id']}")
            assert response.status_code == 200
            assert data['status'] == 'success'
            
            # Test traces query endpoint
            print("\n6. Testing traces query endpoint...")
            response = client.get('/api/traces?limit=5&include_steps=false')
            print(f"   Status: {response.status_code}")
            data = response.get_json()
            print(f"   Count: {data['count']}")
            print(f"   Limit: {data['limit']}")
            assert response.status_code == 200
            assert data['status'] == 'success'
            
            print("\n✅ All API endpoints tested successfully!")
            
            # Test error cases
            print("\n7. Testing error cases...")
            
            # Test query with missing data
            response = client.post('/api/query',
                                 data=json.dumps({}),
                                 content_type='application/json')
            print(f"   Empty query status: {response.status_code}")
            assert response.status_code == 400
            
            # Test trace not found
            async def mock_get_trace_none(query_id):
                return None
            
            mock_trace_agent.get_trace = mock_get_trace_none
            response = client.get('/api/trace/nonexistent')
            print(f"   Trace not found status: {response.status_code}")
            assert response.status_code == 404
            
            print("\n✅ Error cases tested successfully!")

if __name__ == '__main__':
    test_api_endpoints()