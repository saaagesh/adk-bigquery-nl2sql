#!/usr/bin/env python3
"""
Manual Testing Script for BigQuery NL2SQL
Interactive testing of natural language queries
"""
import os
import sys
import json
import asyncio
from datetime import datetime
from google.cloud import bigquery

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def setup_bigquery_client():
    """Setup BigQuery client with your project"""
    try:
        from config.config_manager import ConfigManager
        config_manager = ConfigManager()
        config = config_manager.get_bigquery_config()
        client = bigquery.Client(project=config.project_id)
        print("✅ BigQuery client initialized")
        return client
    except Exception as e:
        print(f"❌ Failed to initialize BigQuery client: {e}")
        return None

def test_sample_queries(client):
    """Test predefined sample queries"""
    print("\n🧪 Testing Sample Queries...")
    
    sample_queries = [
        {
            "description": "Total number of orders",
            "sql": "SELECT COUNT(*) as total_orders FROM `bigquery-public-data.thelook_ecommerce.orders`"
        },
        {
            "description": "Total number of users",
            "sql": "SELECT COUNT(*) as total_users FROM `bigquery-public-data.thelook_ecommerce.users`"
        },
        {
            "description": "Average order value",
            "sql": """
                SELECT ROUND(AVG(sale_price), 2) as avg_order_value 
                FROM `bigquery-public-data.thelook_ecommerce.order_items`
            """
        },
        {
            "description": "Top 5 product categories by sales",
            "sql": """
                SELECT 
                    p.category,
                    COUNT(*) as order_count,
                    ROUND(SUM(oi.sale_price), 2) as total_sales
                FROM `bigquery-public-data.thelook_ecommerce.order_items` oi
                JOIN `bigquery-public-data.thelook_ecommerce.products` p ON oi.product_id = p.id
                GROUP BY p.category
                ORDER BY total_sales DESC
                LIMIT 5
            """
        },
        {
            "description": "User demographics by country (top 10)",
            "sql": """
                SELECT 
                    country,
                    COUNT(*) as user_count,
                    ROUND(AVG(age), 1) as avg_age
                FROM `bigquery-public-data.thelook_ecommerce.users`
                GROUP BY country
                ORDER BY user_count DESC
                LIMIT 10
            """
        }
    ]
    
    for i, query in enumerate(sample_queries, 1):
        print(f"\n{i}. {query['description']}")
        print("-" * 40)
        
        try:
            result = client.query(query['sql']).result()
            
            # Display results
            rows = list(result)
            if rows:
                # Print column headers
                if hasattr(result, 'schema'):
                    headers = [field.name for field in result.schema]
                    print(" | ".join(headers))
                    print("-" * (len(" | ".join(headers))))
                
                # Print rows
                for row in rows[:10]:  # Limit to first 10 rows
                    values = [str(value) for value in row.values()]
                    print(" | ".join(values))
                
                if len(rows) > 10:
                    print(f"... and {len(rows) - 10} more rows")
            else:
                print("No results returned")
                
        except Exception as e:
            print(f"❌ Query failed: {e}")

def interactive_query_test(client):
    """Interactive query testing"""
    print("\n🔍 Interactive Query Testing")
    print("Enter SQL queries to test against the thelook_ecommerce dataset")
    print("Type 'quit' to exit, 'help' for sample queries")
    print("-" * 50)
    
    while True:
        try:
            query = input("\nSQL> ").strip()
            
            if query.lower() == 'quit':
                break
            elif query.lower() == 'help':
                print_help_queries()
                continue
            elif not query:
                continue
            
            print(f"Executing: {query}")
            
            try:
                result = client.query(query).result()
                rows = list(result)
                
                if rows:
                    # Print results
                    for i, row in enumerate(rows[:20]):  # Limit to 20 rows
                        print(f"Row {i+1}: {dict(row)}")
                    
                    if len(rows) > 20:
                        print(f"... and {len(rows) - 20} more rows")
                    
                    print(f"\nTotal rows: {len(rows)}")
                else:
                    print("No results returned")
                    
            except Exception as e:
                print(f"❌ Query error: {e}")
                
        except KeyboardInterrupt:
            print("\n\nExiting...")
            break

def print_help_queries():
    """Print helpful sample queries"""
    help_queries = [
        "SELECT COUNT(*) FROM `bigquery-public-data.thelook_ecommerce.orders`",
        "SELECT * FROM `bigquery-public-data.thelook_ecommerce.products` LIMIT 5",
        "SELECT country, COUNT(*) as users FROM `bigquery-public-data.thelook_ecommerce.users` GROUP BY country ORDER BY users DESC LIMIT 10",
        "SELECT category, AVG(retail_price) as avg_price FROM `bigquery-public-data.thelook_ecommerce.products` GROUP BY category",
    ]
    
    print("\n📚 Sample Queries:")
    for i, query in enumerate(help_queries, 1):
        print(f"{i}. {query}")

def test_table_exploration(client):
    """Explore table structures"""
    print("\n📊 Table Structure Exploration")
    
    dataset_id = "bigquery-public-data.thelook_ecommerce"
    tables = ["orders", "products", "users", "order_items", "events", "inventory_items", "distribution_centers"]
    
    for table_name in tables:
        print(f"\n📋 Table: {table_name}")
        print("-" * 30)
        
        try:
            # Get table metadata
            table_ref = client.get_table(f"{dataset_id}.{table_name}")
            print(f"Rows: {table_ref.num_rows:,}")
            print(f"Size: {table_ref.num_bytes / (1024*1024):.2f} MB")
            
            # Show schema
            print("Columns:")
            for field in table_ref.schema:
                print(f"  - {field.name}: {field.field_type} {'(NULLABLE)' if field.mode == 'NULLABLE' else ''}")
            
            # Show sample data
            sample_query = f"SELECT * FROM `{dataset_id}.{table_name}` LIMIT 3"
            result = client.query(sample_query).result()
            
            print("\nSample data:")
            for i, row in enumerate(result, 1):
                print(f"  Row {i}: {dict(row)}")
                
        except Exception as e:
            print(f"❌ Error exploring {table_name}: {e}")

def main():
    """Main testing function"""
    from config.config_manager import ConfigManager
    config_manager = ConfigManager()
    config = config_manager.get_bigquery_config()

    print("🧪 BigQuery NL2SQL Manual Testing")
    print("=" * 40)
    print(f"Project: {config.project_id}")
    print(f"Dataset: {config.datasets[0].dataset_id if config.datasets else 'N/A'}")
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 40)
    
    # Setup BigQuery client
    client = setup_bigquery_client()
    if not client:
        print("Cannot proceed without BigQuery client")
        return
    
    while True:
        print("\n🎯 Choose a testing option:")
        print("1. Run sample queries")
        print("2. Explore table structures")
        print("3. Interactive query testing")
        print("4. Exit")
        
        try:
            choice = input("\nEnter your choice (1-4): ").strip()
            
            if choice == '1':
                test_sample_queries(client)
            elif choice == '2':
                test_table_exploration(client)
            elif choice == '3':
                interactive_query_test(client)
            elif choice == '4':
                print("👋 Goodbye!")
                break
            else:
                print("Invalid choice. Please enter 1-4.")
                
        except KeyboardInterrupt:
            print("\n\n👋 Goodbye!")
            break

if __name__ == '__main__':
    main()