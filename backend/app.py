"""
Main Flask application for BigQuery NL2SQL Agent
"""
import os
import logging
from flask import Flask
from flask_cors import CORS
from dotenv import load_dotenv

# Import custom modules
from middleware.auth import init_auth
from utils.error_handlers import register_error_handlers
from routes.api import api_bp
from routes.simple_api import simple_api_bp

# Load environment variables
load_dotenv()

def setup_logging():
    """Configure application logging"""
    log_level = os.getenv('LOG_LEVEL', 'INFO').upper()
    logging.basicConfig(
        level=getattr(logging, log_level),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('app.log') if os.getenv('LOG_TO_FILE') == 'true' else logging.NullHandler()
        ]
    )

def create_app():
    """Create and configure Flask application"""
    # Setup logging first
    setup_logging()
    logger = logging.getLogger(__name__)
    
    app = Flask(__name__)
    
    # Basic configuration
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key')
    app.config['DEBUG'] = os.getenv('FLASK_DEBUG', 'True').lower() == 'true'
    app.config['TESTING'] = False
    
    # Configure CORS
    frontend_url = os.getenv('FRONTEND_URL', 'http://localhost:3000')
    CORS(app, origins=[frontend_url], supports_credentials=True)
    
    # Initialize authentication
    try:
        init_auth(app)
        logger.info("Authentication initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize authentication: {e}")
    
    # Register error handlers
    register_error_handlers(app)
    logger.info("Error handlers registered")
    
    # Register blueprints
    app.register_blueprint(api_bp)
    app.register_blueprint(simple_api_bp)
    logger.info("API routes registered")
    
    # Initialize API components
    with app.app_context():
        from routes.api import init_api_components
        try:
            init_api_components()
            logger.info("API components initialized")
        except Exception as e:
            logger.warning(f"API components initialization failed: {e}")
    
    # Log application startup
    logger.info(f"Flask application created successfully")
    logger.info(f"Debug mode: {app.config['DEBUG']}")
    logger.info(f"CORS origins: {frontend_url}")
    
    return app

def run_app():
    """Run the Flask application"""
    app = create_app()
    
    host = os.getenv('API_HOST', '0.0.0.0')
    port = int(os.getenv('API_PORT', 5001))
    debug = os.getenv('FLASK_DEBUG', 'True').lower() == 'true'
    
    logger = logging.getLogger(__name__)
    logger.info(f"Starting Flask server on {host}:{port}")
    
    app.run(host=host, port=port, debug=debug)

if __name__ == '__main__':
    run_app()
