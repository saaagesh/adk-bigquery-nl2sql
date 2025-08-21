#!/usr/bin/env python3
"""
Test Runner for BigQuery NL2SQL Application
Provides a simple interface to run different types of tests
"""
import os
import sys
import subprocess
import argparse
from pathlib import Path

def run_command(command, cwd=None, description=""):
    """Run a command and return success status"""
    print(f"\n🔄 {description}")
    print(f"Command: {command}")
    
    try:
        result = subprocess.run(
            command, 
            shell=True, 
            cwd=cwd, 
            capture_output=False,  # Show output in real-time
            text=True
        )
        
        if result.returncode == 0:
            print(f"✅ {description} - SUCCESS")
            return True
        else:
            print(f"❌ {description} - FAILED (exit code: {result.returncode})")
            return False
            
    except Exception as e:
        print(f"❌ {description} - EXCEPTION: {e}")
        return False

def test_environment():
    """Test environment setup"""
    print("🔍 Testing Environment Setup...")
    
    # Check Python environment
    success = True
    success &= run_command("python --version", description="Python version check")
    success &= run_command("pip --version", description="Pip version check")
    
    # Check gcloud authentication
    success &= run_command("gcloud auth list", description="GCloud authentication check")
    success &= run_command("gcloud config get-value project", description="GCloud project check")
    
    return success

def test_dependencies():
    """Test Python dependencies"""
    print("\n📦 Testing Dependencies...")
    
    backend_dir = Path("adk-bigquery-nl2sql/backend")
    
    # Install dependencies
    success = run_command(
        "pip install -r requirements.txt",
        cwd=backend_dir,
        description="Installing Python dependencies"
    )
    
    if success:
        # Test key imports
        test_imports = [
            "import flask",
            "import google.cloud.bigquery",
            "import google.auth",
            "from google_adk import agent"
        ]
        
        for import_test in test_imports:
            success &= run_command(
                f"python -c \"{import_test}; print('✅ {import_test}')\"",
                cwd=backend_dir,
                description=f"Testing import: {import_test}"
            )
    
    return success

def test_bigquery_connection():
    """Test BigQuery connection and dataset access"""
    print("\n🔗 Testing BigQuery Connection...")
    
    backend_dir = Path("adk-bigquery-nl2sql/backend")
    
    return run_command(
        "python test_bigquery_integration.py",
        cwd=backend_dir,
        description="BigQuery integration test"
    )

def test_api_structure():
    """Test API structure and endpoints"""
    print("\n🌐 Testing API Structure...")
    
    backend_dir = Path("adk-bigquery-nl2sql/backend")
    
    success = True
    success &= run_command(
        "python test_api_simple.py",
        cwd=backend_dir,
        description="API structure test"
    )
    
    success &= run_command(
        "python test_api_integration.py",
        cwd=backend_dir,
        description="API integration test"
    )
    
    return success

def start_development_server():
    """Start the development server"""
    print("\n🚀 Starting Development Server...")
    
    backend_dir = Path("adk-bigquery-nl2sql/backend")
    
    print("Starting Flask development server...")
    print("Press Ctrl+C to stop the server")
    print("Server will be available at: http://localhost:5000")
    print("Health check: http://localhost:5000/api/health")
    
    try:
        subprocess.run(
            "python app.py",
            shell=True,
            cwd=backend_dir
        )
    except KeyboardInterrupt:
        print("\n🛑 Server stopped by user")

def run_quick_test():
    """Run a quick test to verify basic functionality"""
    print("⚡ Quick Test - Basic Functionality")
    print("=" * 40)
    
    backend_dir = Path("adk-bigquery-nl2sql/backend")
    
    # Test 1: Environment
    print("\n1. Environment Check:")
    run_command("python --version", description="Python version")
    run_command("gcloud auth list --filter=status:ACTIVE --format='value(account)'", 
                description="Active GCloud account")
    
    # Test 2: Basic imports
    print("\n2. Import Check:")
    run_command(
        "python -c \"from app import create_app; print('✅ Flask app import successful')\"",
        cwd=backend_dir,
        description="Flask app import"
    )
    
    # Test 3: BigQuery connection
    print("\n3. BigQuery Connection:")
    from backend.config.config_manager import ConfigManager
    config_manager = ConfigManager()
    config = config_manager.get_bigquery_config()
    run_command(
        f"python -c \"from google.cloud import bigquery; client = bigquery.Client(project='{config.project_id}'); print('✅ BigQuery client created')\"",
        cwd=backend_dir,
        description="BigQuery client creation"
    )
    
    print("\n✅ Quick test completed!")

def main():
    """Main test runner function"""
    parser = argparse.ArgumentParser(description="BigQuery NL2SQL Test Runner")
    parser.add_argument(
        "test_type",
        choices=["env", "deps", "bigquery", "api", "server", "quick", "all"],
        help="Type of test to run"
    )
    
    args = parser.parse_args()
    
    print("🧪 BigQuery NL2SQL Test Runner")
    print("=" * 40)
    print(f"Test Type: {args.test_type}")
    print(f"Working Directory: {os.getcwd()}")
    print("=" * 40)
    
    success = True
    
    if args.test_type == "env":
        success = test_environment()
    elif args.test_type == "deps":
        success = test_dependencies()
    elif args.test_type == "bigquery":
        success = test_bigquery_connection()
    elif args.test_type == "api":
        success = test_api_structure()
    elif args.test_type == "server":
        start_development_server()
        return  # Server runs indefinitely
    elif args.test_type == "quick":
        run_quick_test()
        return
    elif args.test_type == "all":
        success &= test_environment()
        success &= test_dependencies()
        success &= test_bigquery_connection()
        success &= test_api_structure()
    
    # Summary
    print("\n" + "=" * 40)
    if success:
        print("🎉 All tests passed!")
        print("\nNext steps:")
        print("1. Run 'python test_runner.py server' to start the development server")
        print("2. Test the API at http://localhost:5000/api/health")
        print("3. Use the frontend to interact with the NL2SQL system")
    else:
        from backend.config.config_manager import ConfigManager
        config_manager = ConfigManager()
        config = config_manager.get_bigquery_config()
        print("❌ Some tests failed. Please check the output above.")
        print("\nTroubleshooting:")
        print("1. Ensure gcloud is authenticated: gcloud auth login")
        print(f"2. Set the correct project: gcloud config set project {config.project_id}")
        print("3. Install dependencies: pip install -r adk-bigquery-nl2sql/backend/requirements.txt")
    
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()