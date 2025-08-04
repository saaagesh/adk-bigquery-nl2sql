"""
Unit tests for Flask application setup and configuration
"""
import pytest
import os
from unittest.mock import patch, MagicMock
from flask import Flask
from app import create_app, setup_logging

class TestFlaskApplication:
    """Test Flask application creation and configuration"""
    
    def test_create_app_returns_flask_instance(self):
        """Test that create_app returns a Flask instance"""
        with patch('app.init_auth'), patch('app.register_error_handlers'):
            app = create_app()
            assert isinstance(app, Flask)
    
    def test_app_configuration(self):
        """Test application configuration settings"""
        with patch('app.init_auth'), patch('app.register_error_handlers'):
            app = create_app()
            
            # Test default configuration (SECRET_KEY comes from .env file)
            assert app.config['SECRET_KEY'] is not None
            assert app.config['DEBUG'] is True
            assert app.config['TESTING'] is False
    
    @patch.dict(os.environ, {
        'SECRET_KEY': 'test-secret',
        'FLASK_DEBUG': 'False'
    })
    def test_app_configuration_from_env(self):
        """Test application configuration from environment variables"""
        with patch('app.init_auth'), patch('app.register_error_handlers'):
            app = create_app()
            
            assert app.config['SECRET_KEY'] == 'test-secret'
            assert app.config['DEBUG'] is False
    
    def test_cors_configuration(self):
        """Test CORS configuration"""
        with patch('app.init_auth'), patch('app.register_error_handlers'), \
             patch('app.CORS') as mock_cors:
            
            create_app()
            mock_cors.assert_called_once()
            
            # Check CORS was called with correct parameters
            args, kwargs = mock_cors.call_args
            assert 'origins' in kwargs
            assert 'http://localhost:3000' in kwargs['origins']
    
    @patch.dict(os.environ, {'FRONTEND_URL': 'https://example.com'})
    def test_cors_custom_frontend_url(self):
        """Test CORS with custom frontend URL"""
        with patch('app.init_auth'), patch('app.register_error_handlers'), \
             patch('app.CORS') as mock_cors:
            
            create_app()
            
            args, kwargs = mock_cors.call_args
            assert 'https://example.com' in kwargs['origins']
    
    def test_authentication_initialization(self):
        """Test authentication initialization during app creation"""
        with patch('app.init_auth') as mock_init_auth, \
             patch('app.register_error_handlers'):
            
            app = create_app()
            mock_init_auth.assert_called_once_with(app)
    
    def test_error_handlers_registration(self):
        """Test error handlers registration during app creation"""
        with patch('app.init_auth'), \
             patch('app.register_error_handlers') as mock_register_handlers:
            
            create_app()
            mock_register_handlers.assert_called_once()
    
    def test_blueprint_registration(self):
        """Test API blueprint registration"""
        with patch('app.init_auth'), patch('app.register_error_handlers'):
            app = create_app()
            
            # Check that the API blueprint is registered
            blueprint_names = [bp.name for bp in app.blueprints.values()]
            assert 'api' in blueprint_names
    
    def test_authentication_initialization_failure(self):
        """Test app creation when authentication initialization fails"""
        with patch('app.init_auth', side_effect=Exception("Auth failed")), \
             patch('app.register_error_handlers'), \
             patch('app.logging.getLogger') as mock_logger:
            
            # App should still be created even if auth fails
            app = create_app()
            assert isinstance(app, Flask)
            
            # Check that error was logged
            mock_logger.return_value.error.assert_called()

class TestLoggingSetup:
    """Test logging configuration"""
    
    @patch('app.logging.basicConfig')
    def test_setup_logging_default(self, mock_basic_config):
        """Test default logging setup"""
        setup_logging()
        
        mock_basic_config.assert_called_once()
        args, kwargs = mock_basic_config.call_args
        
        assert kwargs['level'] == 20  # INFO level
        assert '%(asctime)s' in kwargs['format']
        assert len(kwargs['handlers']) == 2  # StreamHandler and NullHandler
    
    @patch.dict(os.environ, {'LOG_LEVEL': 'DEBUG'})
    @patch('app.logging.basicConfig')
    def test_setup_logging_debug_level(self, mock_basic_config):
        """Test logging setup with DEBUG level"""
        setup_logging()
        
        args, kwargs = mock_basic_config.call_args
        assert kwargs['level'] == 10  # DEBUG level
    
    @patch.dict(os.environ, {'LOG_TO_FILE': 'true'})
    @patch('app.logging.basicConfig')
    @patch('app.logging.FileHandler')
    def test_setup_logging_with_file(self, mock_file_handler, mock_basic_config):
        """Test logging setup with file handler"""
        setup_logging()
        
        mock_file_handler.assert_called_once_with('app.log')
        
        args, kwargs = mock_basic_config.call_args
        assert len(kwargs['handlers']) == 2  # StreamHandler and FileHandler

class TestAppIntegration:
    """Integration tests for the complete Flask application"""
    
    @pytest.fixture
    def app(self):
        """Create test Flask application"""
        with patch('app.init_auth'), patch('app.register_error_handlers'):
            app = create_app()
            app.config['TESTING'] = True
            return app
    
    @pytest.fixture
    def client(self, app):
        """Create test client"""
        return app.test_client()
    
    def test_app_runs_without_errors(self, app):
        """Test that the app can be created and configured without errors"""
        assert app is not None
        assert app.config['TESTING'] is True
    
    def test_api_blueprint_routes_registered(self, app):
        """Test that API routes are properly registered"""
        with app.test_request_context():
            # Check that API routes exist
            rules = [rule.rule for rule in app.url_map.iter_rules()]
            
            expected_routes = [
                '/api/health',
                '/api/query',
                '/api/config',
                '/api/trace/<query_id>'
            ]
            
            for route in expected_routes:
                assert any(route in rule for rule in rules), f"Route {route} not found"