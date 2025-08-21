# BigQuery NL2SQL Testing Guide

This guide provides comprehensive instructions for testing your BigQuery NL2SQL application with the `thelook_ecommerce` dataset.

## Dataset Information
- **Project ID**: (Get from bigquery_config.json)
- **Dataset**: `bigquery-public-data.thelook_ecommerce`
- **Tables**: orders, products, events, inventory_items, users, order_items, distribution_centers
- **Authentication**: Using gcloud (already configured)

## Quick Start Testing

### 1. Quick Functionality Check
```bash
python adk-bigquery-nl2sql/test_runner.py quick
```
This runs a fast check of basic functionality including Python environment, gcloud authentication, and basic imports.

### 2. Full Test Suite
```bash
python adk-bigquery-nl2sql/test_runner.py all
```
This runs all tests in sequence: environment, dependencies, BigQuery connection, and API structure.

## Individual Test Categories

### Environment Testing
```bash
python test_runner.py env
```
Tests:
- Python version and pip
- gcloud authentication status
- Project configuration

### Dependencies Testing
```bash
python test_runner.py deps
```
Tests:
- Installs Python requirements
- Verifies key imports (Flask, BigQuery, Google Auth, ADK)

### BigQuery Integration Testing
```bash
python test_runner.py bigquery
```
Tests:
- BigQuery connection with your project
- Access to all tables in thelook_ecommerce dataset
- Table schema discovery
- Sample query execution

### API Structure Testing
```bash
python test_runner.py api
```
Tests:
- API endpoint structure
- Authentication middleware
- Error handling
- Route registration

## Manual Testing Options

### 1. Interactive BigQuery Testing
```bash
cd adk-bigquery-nl2sql/backend
python manual_test.py
```

This provides an interactive menu with options to:
- Run predefined sample queries
- Explore table structures and schemas
- Execute custom SQL queries
- View sample data from each table

### 2. Direct BigQuery Integration Test
```bash
cd adk-bigquery-nl2sql/backend
python test_bigquery_integration.py
```

This runs comprehensive BigQuery tests including:
- Connection verification
- Table access validation
- Schema discovery
- Sample natural language query testing

### 3. API Endpoint Testing
```bash
cd adk-bigquery-nl2sql/backend
python test_api_simple.py      # Basic structure tests
python test_api_integration.py # Full integration tests
```

## Development Server Testing

### Start the Development Server
```bash
python test_runner.py server
```

This starts the Flask development server at `http://localhost:8000`

### Test Endpoints Manually

1. **Health Check**:
   ```bash
   curl http://localhost:8000/api/health
   ```

2. **Configuration** (requires authentication):
   ```bash
   curl http://localhost:8000/api/config
   ```

## Sample Queries for Testing

Here are some natural language queries you can test with the system:

### Basic Queries
- "How many total orders are there?"
- "How many users do we have?"
- "What's the average order value?"

### Analytical Queries
- "Show me the top 5 product categories by sales"
- "What are the user demographics by country?"
- "Which products have the highest profit margins?"

### Complex Queries
- "Compare sales performance across different regions"
- "Show monthly sales trends for the last year"
- "What's the customer lifetime value by segment?"

## Expected Results

### Table Row Counts (Approximate)
- **orders**: ~100,000 rows
- **products**: ~30,000 rows
- **users**: ~100,000 rows
- **order_items**: ~200,000 rows
- **events**: ~1,000,000+ rows
- **inventory_items**: ~200,000 rows
- **distribution_centers**: ~10 rows

### Sample Query Results
- Total orders: ~100,000
- Average order value: ~$60-80
- Top categories: Jeans, Sweaters, Pants, etc.
- Top countries: USA, China, Brazil, etc.

## Troubleshooting

### Common Issues

1. **Authentication Error**:
   ```bash
   gcloud auth login
   gcloud config set project <your-bigquery-project-id>
   ```

2. **Missing Dependencies**:
   ```bash
   cd adk-bigquery-nl2sql/backend
   pip install -r requirements.txt
   ```

3. **BigQuery Access Issues**:
   - Verify project ID is correct
   - Check that the public dataset is accessible
   - Ensure billing is enabled on the project

4. **API Authentication Issues**:
   - Check that the `.env` file is properly configured
   - Verify that authentication middleware is working

### Debug Mode

To run tests with more verbose output:
```bash
export LOG_LEVEL=DEBUG
python test_runner.py all
```

## Next Steps After Testing

1. **If all tests pass**:
   - Start the development server
   - Test the frontend integration
   - Begin implementing custom NL2SQL logic

2. **If tests fail**:
   - Check the troubleshooting section
   - Review error messages carefully
   - Ensure all prerequisites are met

## Frontend Testing

Once the backend is working:

1. **Start the frontend**:
   ```bash
   cd adk-bigquery-nl2sql/frontend
   npm install
   npm start
   ```

2. **Test the full pipeline**:
   - Enter natural language queries in the UI
   - Verify SQL generation
   - Check query execution and results

## Performance Testing

For production readiness:
- Test with larger datasets
- Measure query response times
- Test concurrent user scenarios
- Monitor BigQuery quota usage

---

**Note**: This testing setup uses the public `thelook_ecommerce` dataset, which is perfect for development and testing. For production, you'll want to configure access to your own datasets and implement proper authentication and authorization.