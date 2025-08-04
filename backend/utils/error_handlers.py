"""
Error handling utilities for Flask application
"""
import logging
from flask import jsonify, request
from werkzeug.exceptions import HTTPException
from google.cloud.exceptions import GoogleCloudError
from google.auth.exceptions import GoogleAuthError

logger = logging.getLogger(__name__)

def register_error_handlers(app):
    """Register error handlers for the Flask application"""
    
    @app.errorhandler(400)
    def bad_request(error):
        """Handle bad request errors"""
        logger.warning(f"Bad request: {error} - URL: {request.url}")
        return jsonify({
            'error': 'Bad request',
            'message': str(error.description) if hasattr(error, 'description') else 'Invalid request',
            'status': 'error'
        }), 400
    
    @app.errorhandler(401)
    def unauthorized(error):
        """Handle unauthorized errors"""
        logger.warning(f"Unauthorized access: {error} - URL: {request.url}")
        return jsonify({
            'error': 'Unauthorized',
            'message': 'Authentication required',
            'status': 'error'
        }), 401
    
    @app.errorhandler(403)
    def forbidden(error):
        """Handle forbidden errors"""
        logger.warning(f"Forbidden access: {error} - URL: {request.url}")
        return jsonify({
            'error': 'Forbidden',
            'message': 'Access denied',
            'status': 'error'
        }), 403
    
    @app.errorhandler(404)
    def not_found(error):
        """Handle not found errors"""
        logger.info(f"Not found: {request.url}")
        return jsonify({
            'error': 'Not found',
            'message': 'The requested resource was not found',
            'status': 'error'
        }), 404
    
    @app.errorhandler(405)
    def method_not_allowed(error):
        """Handle method not allowed errors"""
        logger.warning(f"Method not allowed: {request.method} {request.url}")
        return jsonify({
            'error': 'Method not allowed',
            'message': f'Method {request.method} is not allowed for this endpoint',
            'status': 'error'
        }), 405
    
    @app.errorhandler(500)
    def internal_server_error(error):
        """Handle internal server errors"""
        logger.error(f"Internal server error: {error} - URL: {request.url}")
        return jsonify({
            'error': 'Internal server error',
            'message': 'An unexpected error occurred',
            'status': 'error'
        }), 500
    
    @app.errorhandler(GoogleCloudError)
    def handle_google_cloud_error(error):
        """Handle Google Cloud specific errors"""
        logger.error(f"Google Cloud error: {error}")
        return jsonify({
            'error': 'Google Cloud error',
            'message': str(error),
            'status': 'error'
        }), 500
    
    @app.errorhandler(GoogleAuthError)
    def handle_google_auth_error(error):
        """Handle Google Auth specific errors"""
        logger.error(f"Google Auth error: {error}")
        return jsonify({
            'error': 'Authentication error',
            'message': 'Failed to authenticate with Google services',
            'status': 'error'
        }), 401
    
    @app.errorhandler(HTTPException)
    def handle_http_exception(error):
        """Handle generic HTTP exceptions"""
        logger.warning(f"HTTP exception: {error}")
        return jsonify({
            'error': error.name,
            'message': error.description,
            'status': 'error'
        }), error.code
    
    @app.errorhandler(Exception)
    def handle_generic_exception(error):
        """Handle any unhandled exceptions"""
        logger.error(f"Unhandled exception: {error}", exc_info=True)
        return jsonify({
            'error': 'Internal server error',
            'message': 'An unexpected error occurred',
            'status': 'error'
        }), 500