#!/usr/bin/env python3
"""
Simple API endpoint structure test
"""
import json
from flask import Flask
from routes.api import api_bp

def test_api_structure():
    """Test API endpoint structure and basic functionality"""
    
    app = Flask(__name__)
    app.config['TESTING'] = True
    app.register_blueprint(api_bp)
    
    with app.test_client() as client:
        print("Testing API endpoint structure...")
        
        # Test health endpoint (no auth required)
        print("\n1. Testing health endpoint...")
        response = client.get('/api/health')
        print(f"   Status: {response.status_code}")
        data = response.get_json()
        print(f"   Service: {data.get('service')}")
        print(f"   Status: {data.get('status')}")
        assert response.status_code in [200, 503]  # 503 is ok if components not initialized
        assert data['service'] == 'bigquery-nl2sql-agent'
        
        # Test protected endpoints return 401 without auth
        print("\n2. Testing protected endpoints without auth...")
        
        # Query endpoint
        response = client.post('/api/query',
                             data=json.dumps({'query': 'test'}),
                             content_type='application/json')
        print(f"   Query endpoint status: {response.status_code}")
        assert response.status_code == 401
        
        # Config GET endpoint
        response = client.get('/api/config')
        print(f"   Config GET endpoint status: {response.status_code}")
        assert response.status_code == 401
        
        # Config PUT endpoint
        response = client.put('/api/config',
                            data=json.dumps({'project_id': 'test'}),
                            content_type='application/json')
        print(f"   Config PUT endpoint status: {response.status_code}")
        assert response.status_code == 401
        
        # Trace endpoint
        response = client.get('/api/trace/test-id')
        print(f"   Trace endpoint status: {response.status_code}")
        assert response.status_code == 401
        
        # Traces query endpoint
        response = client.get('/api/traces')
        print(f"   Traces query endpoint status: {response.status_code}")
        assert response.status_code == 401
        
        print("\n3. Testing error handling...")
        
        # Test invalid JSON
        response = client.post('/api/query',
                             data='invalid json',
                             content_type='application/json')
        print(f"   Invalid JSON status: {response.status_code}")
        # Should be 401 due to auth, not 400 for JSON
        assert response.status_code == 401
        
        # Test non-existent endpoint
        response = client.get('/api/nonexistent')
        print(f"   Non-existent endpoint status: {response.status_code}")
        assert response.status_code == 404
        
        print("\n✅ API structure tests passed!")

def test_route_registration():
    """Test that all routes are properly registered"""
    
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
        
        print("\n4. Testing route registration...")
        for expected_route in expected_routes:
            found = any(expected_route in rule for rule in rules)
            print(f"   Route {expected_route}: {'✓' if found else '✗'}")
            assert found, f"Route {expected_route} not found"
        
        print("\n✅ Route registration tests passed!")

def test_http_methods():
    """Test that routes support correct HTTP methods"""
    
    app = Flask(__name__)
    app.register_blueprint(api_bp)
    
    with app.test_request_context():
        rules = {rule.rule: rule.methods for rule in app.url_map.iter_rules()}
        
        print("\n5. Testing HTTP methods...")
        
        # Find and test each route's methods
        for rule, methods in rules.items():
            if '/api/health' in rule:
                print(f"   Health endpoint methods: {methods}")
                assert 'GET' in methods
            elif '/api/query' in rule and '<' not in rule:
                print(f"   Query endpoint methods: {methods}")
                assert 'POST' in methods
            elif '/api/config' in rule and '<' not in rule:
                print(f"   Config endpoint methods: {methods}")
                assert 'GET' in methods
                assert 'PUT' in methods
            elif '/api/trace/<query_id>' in rule:
                print(f"   Trace endpoint methods: {methods}")
                assert 'GET' in methods
            elif '/api/traces' in rule and '<' not in rule:
                print(f"   Traces query endpoint methods: {methods}")
                assert 'GET' in methods
        
        print("\n✅ HTTP methods tests passed!")

if __name__ == '__main__':
    test_api_structure()
    test_route_registration()
    test_http_methods()
    print("\n🎉 All API tests completed successfully!")