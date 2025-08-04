#!/usr/bin/env python3
"""
Verification script to ensure the project setup is complete and working
"""
import os
import sys
import subprocess
import json

def check_file_exists(filepath, description):
    """Check if a file exists"""
    if os.path.exists(filepath):
        print(f"✓ {description}: {filepath}")
        return True
    else:
        print(f"✗ {description}: {filepath} - NOT FOUND")
        return False

def check_directory_exists(dirpath, description):
    """Check if a directory exists"""
    if os.path.isdir(dirpath):
        print(f"✓ {description}: {dirpath}")
        return True
    else:
        print(f"✗ {description}: {dirpath} - NOT FOUND")
        return False

def run_command(command, cwd=None, description=""):
    """Run a command and return success status"""
    try:
        result = subprocess.run(command, shell=True, cwd=cwd, capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✓ {description}")
            return True
        else:
            print(f"✗ {description} - FAILED")
            print(f"  Error: {result.stderr}")
            return False
    except Exception as e:
        print(f"✗ {description} - EXCEPTION: {e}")
        return False

def main():
    """Main verification function"""
    print("BigQuery NL2SQL Agent - Project Setup Verification")
    print("=" * 50)
    
    success_count = 0
    total_checks = 0
    
    # Check project structure
    print("\n1. Project Structure:")
    checks = [
        ("adk-bigquery-nl2sql", "Main project directory"),
        ("adk-bigquery-nl2sql/backend", "Backend directory"),
        ("adk-bigquery-nl2sql/frontend", "Frontend directory"),
        ("adk-bigquery-nl2sql/README.md", "Project README"),
    ]
    
    for path, desc in checks:
        total_checks += 1
        if os.path.isdir(path):
            success_count += check_directory_exists(path, desc)
        else:
            success_count += check_file_exists(path, desc)
    
    # Check backend files
    print("\n2. Backend Files:")
    backend_files = [
        ("adk-bigquery-nl2sql/backend/app.py", "Flask application"),
        ("adk-bigquery-nl2sql/backend/requirements.txt", "Python dependencies"),
        ("adk-bigquery-nl2sql/backend/.env", "Environment variables"),
        ("adk-bigquery-nl2sql/backend/.env.example", "Environment template"),
        ("adk-bigquery-nl2sql/backend/config/settings.py", "Configuration settings"),
        ("adk-bigquery-nl2sql/backend/tests/test_app.py", "Backend tests"),
    ]
    
    for path, desc in backend_files:
        total_checks += 1
        success_count += check_file_exists(path, desc)
    
    # Check frontend files
    print("\n3. Frontend Files:")
    frontend_files = [
        ("adk-bigquery-nl2sql/frontend/package.json", "Node.js dependencies"),
        ("adk-bigquery-nl2sql/frontend/.env", "Frontend environment variables"),
        ("adk-bigquery-nl2sql/frontend/.env.example", "Frontend environment template"),
        ("adk-bigquery-nl2sql/frontend/tsconfig.json", "TypeScript configuration"),
        ("adk-bigquery-nl2sql/frontend/src/App.tsx", "Main React component"),
    ]
    
    for path, desc in frontend_files:
        total_checks += 1
        success_count += check_file_exists(path, desc)
    
    # Check dependencies
    print("\n4. Dependencies:")
    
    # Check if package.json has required dependencies
    try:
        with open("adk-bigquery-nl2sql/frontend/package.json", "r") as f:
            package_data = json.load(f)
            required_deps = ["axios", "chart.js", "react-chartjs-2", "typescript"]
            
            for dep in required_deps:
                total_checks += 1
                if dep in package_data.get("dependencies", {}):
                    print(f"✓ Frontend dependency: {dep}")
                    success_count += 1
                else:
                    print(f"✗ Frontend dependency: {dep} - NOT FOUND")
    except Exception as e:
        print(f"✗ Could not check frontend dependencies: {e}")
    
    # Check Python imports
    print("\n5. Python Environment:")
    total_checks += 1
    if run_command("python -c 'from app import create_app; print(\"Flask app creation: OK\")'", 
                   cwd="adk-bigquery-nl2sql/backend", 
                   description="Flask app creation test"):
        success_count += 1
    
    # Summary
    print("\n" + "=" * 50)
    print(f"Verification Summary: {success_count}/{total_checks} checks passed")
    
    if success_count == total_checks:
        print("🎉 All checks passed! Project setup is complete.")
        return 0
    else:
        print(f"⚠️  {total_checks - success_count} checks failed. Please review the issues above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())