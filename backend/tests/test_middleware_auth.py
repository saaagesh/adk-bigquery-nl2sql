"""
Unit tests for authentication middleware
"""
import pytest
import os
from unittest.mock import patch, MagicMock, Mock
from google.auth.exceptions import DefaultCredentialsError
from google.cloud.exceptions import GoogleCloudError

from middleware.auth import (
    BigQueryAuthManager, 
    AuthenticationError, 
    require_bigquery_auth,
    init_auth,
    auth_manager
)

class TestBigQueryAuthManager:
    """Test BigQuery authentication manager"""
    
    def test_init(self):
        """Test AuthManager initialization"""
        manager = BigQueryAuthManager()
        assert manager._client is None
        assert manager._credentials is None
        assert manager._project_id is None
    
    @patch('middleware.auth.default')
    @patch('middleware.auth.bigquery.Client')
    def test_initialize_credentials_success(self, mock_client, mock_default):
        """Test successful credential initialization"""
        # Mock credentials and project
        mock_credentials = Mock()
        mock_project = 'test-project'
        mock_default.return_value = (mock_credentials, mock_project)
        
        manager = BigQueryAuthManager()
        result = manager.initialize_credentials()
        
        assert result is True
        assert manager._credentials == mock_credentials
        assert manager._project_id == mock_project
        mock_client.assert_called_once()
    
    @patch('middleware.auth.default')
    @patch('middleware.auth.bigquery.Client')
    @patch.dict(os.environ, {'BIGQUERY_PROJECT_ID': 'env-project'})
    def test_initialize_credentials_with_env_project(self, mock_client, mock_default):
        """Test credential initialization with project from environment"""
        mock_credentials = Mock()
        mock_default.return_value = (mock_credentials, None)  # No project from credentials
        
        manager = BigQueryAuthManager()
        result = manager.initialize_credentials()
        
        assert result is True
        assert manager._project_id == 'env-project'
    
    @patch('middleware.auth.default')
    def test_initialize_credentials_no_project(self, mock_default):
        """Test credential initialization failure when no project available"""
        mock_credentials = Mock()
        mock_default.return_value = (mock_credentials, None)
        
        manager = BigQueryAuthManager()
        
        with pytest.raises(AuthenticationError, match="No BigQuery project ID found"):
            manager.initialize_credentials()
    
    @patch('middleware.auth.default')
    def test_initialize_credentials_default_error(self, mock_default):
        """Test credential initialization with DefaultCredentialsError"""
        mock_default.side_effect = DefaultCredentialsError("No credentials found")
        
        manager = BigQueryAuthManager()
        
        with pytest.raises(AuthenticationError, match="Failed to authenticate with BigQuery"):
            manager.initialize_credentials()
    
    @patch('middleware.auth.default')
    def test_initialize_credentials_generic_error(self, mock_default):
        """Test credential initialization with generic error"""
        mock_default.side_effect = Exception("Unexpected error")
        
        manager = BigQueryAuthManager()
        
        with pytest.raises(AuthenticationError, match="Authentication error"):
            manager.initialize_credentials()
    
    def test_get_client_initializes_if_needed(self):
        """Test get_client initializes credentials if not already done"""
        manager = BigQueryAuthManager()
        mock_client = Mock()
        
        with patch.object(manager, 'initialize_credentials') as mock_init:
            mock_init.return_value = True
            # Simulate initialization setting the client
            def set_client():
                manager._client = mock_client
                return True
            mock_init.side_effect = set_client
            
            client = manager.get_client()
            assert client == mock_client
            mock_init.assert_called_once()
    
    def test_get_client_returns_existing(self):
        """Test get_client returns existing client without reinitializing"""
        manager = BigQueryAuthManager()
        mock_client = Mock()
        manager._client = mock_client
        
        with patch.object(manager, 'initialize_credentials') as mock_init:
            client = manager.get_client()
            assert client == mock_client
            mock_init.assert_not_called()
    
    def test_get_project_id_initializes_if_needed(self):
        """Test get_project_id initializes credentials if not already done"""
        manager = BigQueryAuthManager()
        
        with patch.object(manager, 'initialize_credentials') as mock_init:
            mock_init.return_value = True
            # Simulate initialization setting the project_id
            def set_project():
                manager._project_id = 'test-project'
                return True
            mock_init.side_effect = set_project
            
            project_id = manager.get_project_id()
            assert project_id == 'test-project'
            mock_init.assert_called_once()
    
    def test_validate_connection_success(self):
        """Test successful connection validation"""
        manager = BigQueryAuthManager()
        mock_client = Mock()
        mock_job = Mock()
        mock_result = Mock()
        mock_result.test_connection = 1
        mock_job.result.return_value = [mock_result]
        mock_client.query.return_value = mock_job
        
        with patch.object(manager, 'get_client', return_value=mock_client):
            result = manager.validate_connection()
            assert result is True
            mock_client.query.assert_called_once_with("SELECT 1 as test_connection")
    
    def test_validate_connection_failure(self):
        """Test connection validation failure"""
        manager = BigQueryAuthManager()
        
        with patch.object(manager, 'get_client', side_effect=Exception("Connection failed")):
            result = manager.validate_connection()
            assert result is False

class TestRequireBigQueryAuthDecorator:
    """Test the require_bigquery_auth decorator"""
    
    @pytest.fixture
    def app(self):
        """Create test Flask application"""
        from flask import Flask
        app = Flask(__name__)
        app.config['TESTING'] = True
        return app
    
    def test_decorator_success(self, app):
        """Test decorator with successful authentication"""
        mock_client = Mock()
        mock_project = 'test-project'
        
        @require_bigquery_auth
        def test_endpoint():
            from flask import request
            return {
                'client': hasattr(request, 'bigquery_client'),
                'project': hasattr(request, 'bigquery_project_id')
            }
        
        with app.test_request_context():
            with patch.object(auth_manager, 'get_client', return_value=mock_client), \
                 patch.object(auth_manager, 'get_project_id', return_value=mock_project):
                
                result = test_endpoint()
                
                # Check that the request attributes were set
                assert result['client'] is True
                assert result['project'] is True
    
    def test_decorator_auth_error(self, app):
        """Test decorator with authentication error"""
        @require_bigquery_auth
        def test_endpoint():
            return {'success': True}
        
        with app.test_request_context():
            with patch.object(auth_manager, 'get_client', side_effect=AuthenticationError("Auth failed")):
                response, status_code = test_endpoint()
                
                assert status_code == 401
                assert response.json['error'] == 'Auth failed'
                assert response.json['status'] == 'authentication_error'
    
    def test_decorator_no_client(self, app):
        """Test decorator when no client is available"""
        @require_bigquery_auth
        def test_endpoint():
            return {'success': True}
        
        with app.test_request_context():
            with patch.object(auth_manager, 'get_client', return_value=None):
                response, status_code = test_endpoint()
                
                assert status_code == 401
                assert 'BigQuery authentication not available' in response.json['error']
    
    def test_decorator_generic_error(self, app):
        """Test decorator with generic error"""
        @require_bigquery_auth
        def test_endpoint():
            raise Exception("Unexpected error")
        
        mock_client = Mock()
        with app.test_request_context():
            with patch.object(auth_manager, 'get_client', return_value=mock_client), \
                 patch.object(auth_manager, 'get_project_id', return_value='test-project'):
                
                response, status_code = test_endpoint()
                
                assert status_code == 500
                assert response.json['error'] == 'Internal server error'

class TestInitAuth:
    """Test authentication initialization function"""
    
    def test_init_auth_success(self):
        """Test successful authentication initialization"""
        mock_app = Mock()
        
        with patch.object(auth_manager, 'initialize_credentials') as mock_init:
            init_auth(mock_app)
            mock_init.assert_called_once()
    
    def test_init_auth_authentication_error(self):
        """Test authentication initialization with AuthenticationError"""
        mock_app = Mock()
        
        with patch.object(auth_manager, 'initialize_credentials', 
                         side_effect=AuthenticationError("Auth failed")), \
             patch('middleware.auth.logger') as mock_logger:
            
            # Should not raise exception
            init_auth(mock_app)
            mock_logger.warning.assert_called()
    
    def test_init_auth_generic_error(self):
        """Test authentication initialization with generic error"""
        mock_app = Mock()
        
        with patch.object(auth_manager, 'initialize_credentials', 
                         side_effect=Exception("Unexpected error")), \
             patch('middleware.auth.logger') as mock_logger:
            
            # Should not raise exception
            init_auth(mock_app)
            mock_logger.error.assert_called()