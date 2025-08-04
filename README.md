# BigQuery NL2SQL Agent

A comprehensive Natural Language to SQL conversion system for BigQuery with intelligent chart visualizations.

## Project Structure

```
adk-bigquery-nl2sql/
├── backend/                 # Flask API server
│   ├── agents/             # Agent implementations
│   ├── config/             # Configuration management
│   ├── models/             # Data models
│   ├── utils/              # Utility functions
│   ├── tests/              # Backend tests
│   ├── app.py              # Main Flask application
│   ├── requirements.txt    # Python dependencies
│   ├── .env                # Environment variables
│   └── .env.example        # Environment template
└── frontend/               # React TypeScript application
    ├── src/                # Source code
    ├── public/             # Static assets
    ├── package.json        # Node.js dependencies
    ├── .env                # Environment variables
    └── .env.example        # Environment template
```

## Setup Instructions

### Backend Setup

1. Navigate to the backend directory:
   ```bash
   cd adk-bigquery-nl2sql/backend
   ```

2. Create and activate a Python virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Copy and configure environment variables:
   ```bash
   cp .env.example .env
   # Edit .env with your BigQuery credentials and configuration
   ```

5. Run the Flask development server:
   ```bash
   python app.py
   ```

### Frontend Setup

1. Navigate to the frontend directory:
   ```bash
   cd adk-bigquery-nl2sql/frontend
   ```

2. Install dependencies:
   ```bash
   npm install
   ```

3. Copy and configure environment variables:
   ```bash
   cp .env.example .env
   # Edit .env if needed (defaults should work for development)
   ```

4. Start the React development server:
   ```bash
   npm start
   ```

## Development

- Backend API runs on: http://localhost:5000
- Frontend application runs on: http://localhost:3000
- API endpoints are available at: http://localhost:5000/api/

## Dependencies

### Backend
- Flask: Web framework
- Flask-CORS: Cross-origin resource sharing
- google-cloud-bigquery: BigQuery client library
- pydantic: Data validation
- python-dotenv: Environment variable management

### Frontend
- React: UI framework
- TypeScript: Type safety
- Axios: HTTP client
- Chart.js: Data visualization
- react-chartjs-2: React wrapper for Chart.js

## Environment Variables

### Backend (.env)
- `FLASK_DEBUG`: Enable debug mode
- `SECRET_KEY`: Flask secret key
- `GOOGLE_APPLICATION_CREDENTIALS`: Path to BigQuery service account key
- `BIGQUERY_PROJECT_ID`: Your BigQuery project ID
- `BIGQUERY_LOCATION`: BigQuery location (default: US)

### Frontend (.env)
- `REACT_APP_API_BASE_URL`: Backend API base URL
- `REACT_APP_NAME`: Application name
- `REACT_APP_DEBUG`: Enable debug mode