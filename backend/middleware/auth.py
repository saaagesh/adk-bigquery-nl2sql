"""
Authentication middleware for BigQuery credential handling
"""
import os
import logging
from functools import wraps
from flask import request, jsonify, current_app
from google.auth import default
from google.auth.exceptions import DefaultCredentialsError
from google.cloud import bigquery

logger = logging.getLogger(__name__)

class AuthenticationError(Exception):
    """Custom exception for authentication errors"""
    pass

class BigQueryAuthManager:
    """Manages BigQuery authentication and credentials"""
    
    def __init__(self):
        self._client = None
        self._credentials = None
        self._project_id = None
    
    def initialize_credentials(self):
        """Initialize BigQuery credentials"""
        try:
            # Try to get default credentials
            credentials, project_id = default()
            self._credentials = credentials
            self._project_id = project_id or os.getenv('BIGQUERY_PROJECT_ID')
            
            if not self._project_id:
                raise AuthenticationError("No BigQuery project ID found in credentials or environment")
            
            # Create BigQuery client
            self._client = bigquery.Client(
                credentials=credentials,
                project=self._project_id,
                location=os.getenv('BIGQUERY_LOCATION', 'US')
            )
            
            logger.info(f"BigQuery authentication successful for project: {self._project_id}")
            return True
            
        except DefaultCredentialsError as e:
            logger.error(f"BigQuery authentication failed: {e}")
            raise AuthenticationError(f"Failed to authenticate with BigQuery: {e}")
        except Exception as e:
            logger.error(f"Unexpected error during BigQuery authentication: {e}")
            raise AuthenticationError(f"Authentication error: {e}")
    
    def get_client(self):
        """Get authenticated BigQuery client"""
        if not self._client:
            self.initialize_credentials()
        return self._client
    
    def get_project_id(self):
        """Get the authenticated project ID"""
        if not self._project_id:
            self.initialize_credentials()
        return self._project_id
    
    def validate_connection(self):
        """Validate BigQuery connection by making a simple query"""
        try:
            client = self.get_client()
            # Simple query to test connection
            query = "SELECT 1 as test_connection"
            query_job = client.query(query)
            results = list(query_job.result())
            return len(results) == 1 and results[0].test_connection == 1
        except Exception as e:
            logger.error(f"BigQuery connection validation failed: {e}")
            return False

# Global auth manager instance
auth_manager = BigQueryAuthManager()

def require_bigquery_auth(f):
    """Decorator to require BigQuery authentication for endpoints"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        try:
            # Ensure BigQuery client is available
            client = auth_manager.get_client()
            if not client:
                return jsonify({
                    'error': 'BigQuery authentication not available',
                    'status': 'error'
                }), 401
            
            # Add client to request context for use in endpoint
            request.bigquery_client = client
            request.bigquery_project_id = auth_manager.get_project_id()
            
            return f(*args, **kwargs)
            
        except AuthenticationError as e:
            logger.error(f"Authentication error in {f.__name__}: {e}")
            return jsonify({
                'error': str(e),
                'status': 'authentication_error'
            }), 401
        except Exception as e:
            logger.error(f"Unexpected error in {f.__name__}: {e}")
            return jsonify({
                'error': 'Internal server error',
                'status': 'error'
            }), 500
    
    return decorated_function

def init_auth(app):
    """Initialize authentication for the Flask app"""
    try:
        auth_manager.initialize_credentials()
        logger.info("Authentication middleware initialized successfully")
    except AuthenticationError as e:
        logger.warning(f"Authentication initialization failed: {e}")
        # Don't fail app startup, but log the issue
    except Exception as e:
        logger.error(f"Unexpected error during auth initialization: {e}")