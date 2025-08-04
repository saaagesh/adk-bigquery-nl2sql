"""
Unit tests for QueryExecutionAgent
"""
import pytest
import asyncio
import hashlib
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock, AsyncMock
from google.cloud import bigquery
from google.cloud.exceptions import BadRequest, Forbidden, NotFound
from google.auth.exceptions import DefaultCredentialsError

from agents.query_execution_agent import QueryExecutionAgent, QueryExecutionMetrics, CachedQueryResult
from models.query_models import SQLQuery, QueryResult, QueryExecutionStatus, QueryIntentType
from models.config_models import BigQueryConfig, DatasetConfig, TableConfig


class TestQueryExecutionAgent:
    """Test cases for QueryExecutionAgent"""
    
    @pytest.fixture
    def mock_bigquery_config(self):
        """Mock BigQuery configuration"""
        return BigQueryConfig(
            project_id="test-project",
            location="US",
            datasets=[
                DatasetConfig(
                    dataset_id="test_dataset",
                    description="Test dataset",
                    tables=[
                        TableConfig(
                            table_id="test_table",
                            description="Test table",
                            columns=[],
                            sample_queries=[]
                        )
                    ]
                )
            ],
            credentials_path="/path/to/credentials.json"
        )
    
    @pytest.fixture
    def sample_sql_query(self):
        """Sample SQL query for testing"""
        return SQLQuery(
            sql="SELECT * FROM test_table LIMIT 10",
            explanation="Simple test query",
            confidence=0.9,
            tables_used=["test_table"],
            columns_used=["*"],
            query_type=QueryIntentType.FILTER
        )
    
    @pytest.fixture
    def mock_query_job(self):
        """Mock BigQuery query job"""
        job = Mock(spec=bigquery.QueryJob)
        job.job_id = "test-job-123"
        job._properties = {
            'statistics': {
                'query': {
                    'totalBytesProcessed': '1024',
                    'totalBytesBilled': '1024',
                    'totalSlotMs': '500'
                }
            }
        }
        
        # Mock result
        result = Mock()
        result.total_rows = 2
        
        # Create proper mock schema fields
        id_field = Mock()
        id_field.name = 'id'
        id_field.field_type = 'INTEGER'
        
        name_field = Mock()
        name_field.name = 'name'
        name_field.field_type = 'STRING'
        
        result.schema = [id_field, name_field]
        
        # Mock row data
        mock_rows = [
            [1, 'Alice'],
            [2, 'Bob']
        ]
        result.__iter__ = Mock(return_value=iter(mock_rows))
        
        job.result = Mock(return_value=result)
        return job
    
    @patch('agents.query_execution_agent.bigquery.Client')
    def test_init_with_config(self, mock_client_class, mock_bigquery_config):
        """Test agent initialization with BigQuery config"""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        agent = QueryExecutionAgent(
            bigquery_config=mock_bigquery_config,
            cache_ttl_minutes=30,
            query_timeout_seconds=120,
            skip_connection_test=True
        )
        
        assert agent.bigquery_config == mock_bigquery_config
        assert agent.cache_ttl_minutes == 30
        assert agent.query_timeout_seconds == 120
        assert agent.bigquery_client == mock_client
        
        # Verify client was initialized with correct parameters
        mock_client_class.assert_called_once_with(
            project="test-project",
            location="US"
        )
    
    @patch('agents.query_execution_agent.Config')
    @patch('agents.query_execution_agent.bigquery.Client')
    def test_init_with_env_config(self, mock_client_class, mock_config):
        """Test agent initialization with environment config"""
        mock_config.BIGQUERY_PROJECT_ID = "env-project"
        mock_config.BIGQUERY_LOCATION = "EU"
        
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        agent = QueryExecutionAgent(skip_connection_test=True)
        
        assert agent.bigquery_client == mock_client
        mock_client_class.assert_called_once_with(
            project="env-project",
            location="EU"
        )
    
    @patch('agents.query_execution_agent.Config')
    @patch('agents.query_execution_agent.bigquery.Client')
    def test_init_authentication_failure(self, mock_client_class, mock_config):
        """Test agent initialization with authentication failure"""
        mock_config.BIGQUERY_PROJECT_ID = "test-project"
        mock_config.BIGQUERY_LOCATION = "US"
        mock_client_class.side_effect = DefaultCredentialsError("No credentials found")
        
        with pytest.raises(ValueError, match="BigQuery authentication failed"):
            QueryExecutionAgent(skip_connection_test=True)
    
    @patch('agents.query_execution_agent.Config')
    @patch('agents.query_execution_agent.bigquery.Client')
    def test_init_missing_project_id(self, mock_client_class, mock_config):
        """Test agent initialization with missing project ID"""
        mock_config.BIGQUERY_PROJECT_ID = None
        mock_config.BIGQUERY_LOCATION = "US"
        
        with pytest.raises(ValueError, match="BigQuery project ID not configured"):
            QueryExecutionAgent(skip_connection_test=True)
    
    @pytest.mark.asyncio
    @patch('agents.query_execution_agent.Config')
    @patch('agents.query_execution_agent.bigquery.Client')
    async def test_execute_query_success(self, mock_client_class, mock_config, sample_sql_query, mock_query_job):
        """Test successful query execution"""
        mock_config.BIGQUERY_PROJECT_ID = "test-project"
        mock_config.BIGQUERY_LOCATION = "US"
        
        mock_client = Mock()
        mock_client.query.return_value = mock_query_job
        mock_client_class.return_value = mock_client
        
        agent = QueryExecutionAgent(skip_connection_test=True)
        context = Mock()
        
        result = await agent.execute_query(sample_sql_query, context)
        
        assert isinstance(result, QueryResult)
        assert result.status == QueryExecutionStatus.COMPLETED
        assert result.row_count == 2
        assert result.columns == ['id', 'name']
        assert result.column_types == {'id': 'INTEGER', 'name': 'STRING'}
        assert result.data == [
            {'id': 1, 'name': 'Alice'},
            {'id': 2, 'name': 'Bob'}
        ]
        assert result.sql_query == sample_sql_query.sql
        assert result.job_id == "test-job-123"
        assert result.bytes_processed == 1024
        assert result.bytes_billed == 1024
        assert not result.cache_hit
    
    @pytest.mark.asyncio
    @patch('agents.query_execution_agent.Config')
    @patch('agents.query_execution_agent.bigquery.Client')
    async def test_execute_query_with_cache_hit(self, mock_client_class, mock_config, sample_sql_query):
        """Test query execution with cache hit"""
        mock_config.BIGQUERY_PROJECT_ID = "test-project"
        mock_config.BIGQUERY_LOCATION = "US"
        
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        agent = QueryExecutionAgent(cache_ttl_minutes=60, skip_connection_test=True)
        context = Mock()
        
        # Create a cached result
        cached_result = QueryResult(
            data=[{'id': 1, 'name': 'Cached'}],
            columns=['id', 'name'],
            column_types={'id': 'INTEGER', 'name': 'STRING'},
            row_count=1,
            execution_time=0.1,
            sql_query=sample_sql_query.sql,
            status=QueryExecutionStatus.COMPLETED,
            cache_hit=False
        )
        
        # Manually add to cache
        agent._cache_result(sample_sql_query.sql, cached_result)
        
        result = await agent.execute_query(sample_sql_query, context)
        
        assert result.cache_hit
        assert result.data == [{'id': 1, 'name': 'Cached'}]
        assert result.row_count == 1
    
    @pytest.mark.asyncio
    @patch('agents.query_execution_agent.Config')
    @patch('agents.query_execution_agent.bigquery.Client')
    async def test_execute_query_bad_request(self, mock_client_class, mock_config, sample_sql_query):
        """Test query execution with bad request error"""
        mock_config.BIGQUERY_PROJECT_ID = "test-project"
        mock_config.BIGQUERY_LOCATION = "US"
        
        mock_client = Mock()
        mock_client.query.side_effect = BadRequest("Invalid SQL syntax")
        mock_client_class.return_value = mock_client
        
        agent = QueryExecutionAgent(skip_connection_test=True)
        context = Mock()
        
        result = await agent.execute_query(sample_sql_query, context)
        
        assert result.status == QueryExecutionStatus.FAILED
        assert "Invalid SQL query" in result.error_message
        assert result.row_count == 0
        assert result.data == []
    
    @pytest.mark.asyncio
    @patch('agents.query_execution_agent.Config')
    @patch('agents.query_execution_agent.bigquery.Client')
    async def test_execute_query_forbidden(self, mock_client_class, mock_config, sample_sql_query):
        """Test query execution with forbidden error"""
        mock_config.BIGQUERY_PROJECT_ID = "test-project"
        mock_config.BIGQUERY_LOCATION = "US"
        
        mock_client = Mock()
        mock_client.query.side_effect = Forbidden("Access denied")
        mock_client_class.return_value = mock_client
        
        agent = QueryExecutionAgent(skip_connection_test=True)
        context = Mock()
        
        result = await agent.execute_query(sample_sql_query, context)
        
        assert result.status == QueryExecutionStatus.FAILED
        assert "Access denied" in result.error_message
    
    @pytest.mark.asyncio
    @patch('agents.query_execution_agent.Config')
    @patch('agents.query_execution_agent.bigquery.Client')
    async def test_execute_query_not_found(self, mock_client_class, mock_config, sample_sql_query):
        """Test query execution with not found error"""
        mock_config.BIGQUERY_PROJECT_ID = "test-project"
        mock_config.BIGQUERY_LOCATION = "US"
        
        mock_client = Mock()
        mock_client.query.side_effect = NotFound("Table not found")
        mock_client_class.return_value = mock_client
        
        agent = QueryExecutionAgent(skip_connection_test=True)
        context = Mock()
        
        result = await agent.execute_query(sample_sql_query, context)
        
        assert result.status == QueryExecutionStatus.FAILED
        assert "Resource not found" in result.error_message
    
    @pytest.mark.asyncio
    @patch('agents.query_execution_agent.Config')
    @patch('agents.query_execution_agent.bigquery.Client')
    async def test_execute_query_timeout(self, mock_client_class, mock_config, sample_sql_query):
        """Test query execution with timeout"""
        mock_config.BIGQUERY_PROJECT_ID = "test-project"
        mock_config.BIGQUERY_LOCATION = "US"
        
        mock_client = Mock()
        mock_job = Mock()
        mock_job.job_id = "timeout-job"
        mock_job.result.side_effect = TimeoutError("Query timed out")
        mock_job.cancel = Mock()
        mock_client.query.return_value = mock_job
        mock_client_class.return_value = mock_client
        
        agent = QueryExecutionAgent(query_timeout_seconds=1, skip_connection_test=True)
        context = Mock()
        
        result = await agent.execute_query(sample_sql_query, context)
        
        assert result.status == QueryExecutionStatus.FAILED
        assert "timed out" in result.error_message.lower()
        mock_job.cancel.assert_called_once()
    
    @patch('agents.query_execution_agent.Config')
    @patch('agents.query_execution_agent.bigquery.Client')
    def test_validate_connection_success(self, mock_client_class, mock_config):
        """Test successful connection validation"""
        mock_config.BIGQUERY_PROJECT_ID = "test-project"
        mock_config.BIGQUERY_LOCATION = "US"
        
        mock_client = Mock()
        mock_client.project = "test-project"
        mock_client.location = "US"
        
        mock_result = Mock()
        mock_result.total_rows = 1
        mock_client.query.return_value.result.return_value = mock_result
        mock_client_class.return_value = mock_client
        
        agent = QueryExecutionAgent(skip_connection_test=True)
        result = agent.validate_connection()
        
        assert result["status"] == "success"
        assert result["connected"] is True
        assert result["project_id"] == "test-project"
        assert result["location"] == "US"
        assert result["test_query_rows"] == 1
    
    @patch('agents.query_execution_agent.Config')
    @patch('agents.query_execution_agent.bigquery.Client')
    def test_validate_connection_failure(self, mock_client_class, mock_config):
        """Test connection validation failure"""
        mock_config.BIGQUERY_PROJECT_ID = "test-project"
        mock_config.BIGQUERY_LOCATION = "US"
        
        mock_client = Mock()
        mock_client.query.side_effect = Exception("Connection failed")
        mock_client_class.return_value = mock_client
        
        agent = QueryExecutionAgent(skip_connection_test=True)
        result = agent.validate_connection()
        
        assert result["status"] == "error"
        assert result["connected"] is False
        assert "Connection failed" in result["message"]
    
    @patch('agents.query_execution_agent.Config')
    @patch('agents.query_execution_agent.bigquery.Client')
    def test_validate_connection_no_client(self, mock_client_class, mock_config):
        """Test connection validation with no client"""
        mock_config.BIGQUERY_PROJECT_ID = "test-project"
        mock_config.BIGQUERY_LOCATION = "US"
        
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        agent = QueryExecutionAgent(skip_connection_test=True)
        # Use object.__setattr__ to bypass Pydantic validation
        object.__setattr__(agent, 'bigquery_client', None)
        
        result = agent.validate_connection()
        
        assert result["status"] == "error"
        assert result["connected"] is False
        assert "not initialized" in result["message"]
    
    @patch('agents.query_execution_agent.Config')
    @patch('agents.query_execution_agent.bigquery.Client')
    def test_cache_functionality(self, mock_client_class, mock_config):
        """Test query result caching functionality"""
        mock_config.BIGQUERY_PROJECT_ID = "test-project"
        mock_config.BIGQUERY_LOCATION = "US"
        
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        agent = QueryExecutionAgent(cache_ttl_minutes=60, skip_connection_test=True)
        
        # Test caching a result
        sql = "SELECT * FROM test"
        result = QueryResult(
            data=[{'id': 1}],
            columns=['id'],
            column_types={'id': 'INTEGER'},
            row_count=1,
            execution_time=0.1,
            sql_query=sql,
            status=QueryExecutionStatus.COMPLETED
        )
        
        agent._cache_result(sql, result)
        
        # Test retrieving cached result
        cached = agent._get_cached_result(sql)
        assert cached is not None
        assert cached.result.data == [{'id': 1}]
        assert cached.access_count == 2  # 1 from caching + 1 from accessing
        
        # Test cache stats
        stats = agent.get_cache_stats()
        assert stats["total_cached_queries"] == 1
        assert stats["total_cache_hits"] == 1  # One hit from accessing
        
        # Test accessing cached result again
        cached = agent._get_cached_result(sql)
        assert cached.access_count == 3  # Now 3 total accesses
        
        # Test cache stats after another hit
        stats = agent.get_cache_stats()
        assert stats["total_cache_hits"] == 2  # Two hits now
    
    @patch('agents.query_execution_agent.Config')
    @patch('agents.query_execution_agent.bigquery.Client')
    def test_cache_expiration(self, mock_client_class, mock_config):
        """Test cache expiration functionality"""
        mock_config.BIGQUERY_PROJECT_ID = "test-project"
        mock_config.BIGQUERY_LOCATION = "US"
        
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        agent = QueryExecutionAgent(cache_ttl_minutes=0, skip_connection_test=True)  # Immediate expiration
        
        sql = "SELECT * FROM test"
        result = QueryResult(
            data=[{'id': 1}],
            columns=['id'],
            column_types={'id': 'INTEGER'},
            row_count=1,
            execution_time=0.1,
            sql_query=sql,
            status=QueryExecutionStatus.COMPLETED
        )
        
        agent._cache_result(sql, result)
        
        # Manually expire the cache entry
        query_hash = hashlib.md5(sql.encode()).hexdigest()
        if query_hash in agent.query_cache:
            agent.query_cache[query_hash].expires_at = datetime.utcnow() - timedelta(minutes=1)
        
        # Should return None for expired cache
        cached = agent._get_cached_result(sql)
        assert cached is None
    
    @patch('agents.query_execution_agent.Config')
    @patch('agents.query_execution_agent.bigquery.Client')
    def test_clear_cache(self, mock_client_class, mock_config):
        """Test cache clearing functionality"""
        mock_config.BIGQUERY_PROJECT_ID = "test-project"
        mock_config.BIGQUERY_LOCATION = "US"
        
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        agent = QueryExecutionAgent(skip_connection_test=True)
        
        # Add some cached results
        for i in range(3):
            sql = f"SELECT {i} FROM test"
            result = QueryResult(
                data=[{'id': i}],
                columns=['id'],
                column_types={'id': 'INTEGER'},
                row_count=1,
                execution_time=0.1,
                sql_query=sql,
                status=QueryExecutionStatus.COMPLETED
            )
            agent._cache_result(sql, result)
        
        assert len(agent.query_cache) == 3
        
        # Clear all cache
        result = agent.clear_cache(expired_only=False)
        assert result["status"] == "success"
        assert result["cleared_count"] == 3
        assert len(agent.query_cache) == 0
    
    @patch('agents.query_execution_agent.Config')
    @patch('agents.query_execution_agent.bigquery.Client')
    def test_clear_expired_cache_only(self, mock_client_class, mock_config):
        """Test clearing only expired cache entries"""
        mock_config.BIGQUERY_PROJECT_ID = "test-project"
        mock_config.BIGQUERY_LOCATION = "US"
        
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        agent = QueryExecutionAgent(skip_connection_test=True)
        
        # Add cached results with different expiration times
        for i in range(3):
            sql = f"SELECT {i} FROM test"
            result = QueryResult(
                data=[{'id': i}],
                columns=['id'],
                column_types={'id': 'INTEGER'},
                row_count=1,
                execution_time=0.1,
                sql_query=sql,
                status=QueryExecutionStatus.COMPLETED
            )
            agent._cache_result(sql, result)
        
        # Manually expire some entries
        cache_keys = list(agent.query_cache.keys())
        agent.query_cache[cache_keys[0]].expires_at = datetime.utcnow() - timedelta(minutes=1)
        agent.query_cache[cache_keys[1]].expires_at = datetime.utcnow() - timedelta(minutes=1)
        
        # Clear only expired
        result = agent.clear_cache(expired_only=True)
        assert result["status"] == "success"
        assert result["cleared_count"] == 2
        assert len(agent.query_cache) == 1
    
    @patch('agents.query_execution_agent.Config')
    @patch('agents.query_execution_agent.bigquery.Client')
    def test_query_metrics_collection(self, mock_client_class, mock_config):
        """Test query metrics collection"""
        mock_config.BIGQUERY_PROJECT_ID = "test-project"
        mock_config.BIGQUERY_LOCATION = "US"
        
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        agent = QueryExecutionAgent(skip_connection_test=True)
        
        # Create a metrics entry
        query_id = "test-query-123"
        metrics = QueryExecutionMetrics(
            query_id=query_id,
            execution_start_time=datetime.utcnow(),
            status=QueryExecutionStatus.COMPLETED,
            total_execution_time=1.5,
            bytes_processed=2048,
            bytes_billed=2048
        )
        
        agent.execution_metrics[query_id] = metrics
        
        # Test getting specific metrics
        result = agent.get_query_metrics(query_id)
        assert result["query_id"] == query_id
        assert result["status"] == QueryExecutionStatus.COMPLETED
        assert result["total_execution_time"] == 1.5
        assert result["bytes_processed"] == 2048
        
        # Test getting all metrics
        all_metrics = agent.get_query_metrics()
        assert query_id in all_metrics
        assert all_metrics[query_id]["query_id"] == query_id
        
        # Test getting non-existent metrics
        result = agent.get_query_metrics("non-existent")
        assert "error" in result
        assert "No metrics found" in result["error"]
    
    @patch('agents.query_execution_agent.Config')
    @patch('agents.query_execution_agent.bigquery.Client')
    def test_generate_query_id(self, mock_client_class, mock_config):
        """Test query ID generation"""
        mock_config.BIGQUERY_PROJECT_ID = "test-project"
        mock_config.BIGQUERY_LOCATION = "US"
        
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        
        agent = QueryExecutionAgent(skip_connection_test=True)
        
        sql1 = "SELECT * FROM table1"
        sql2 = "SELECT * FROM table2"
        sql3 = "SELECT * FROM table1"  # Same as sql1
        
        id1 = agent._generate_query_id(sql1)
        id2 = agent._generate_query_id(sql2)
        id3 = agent._generate_query_id(sql3)
        
        # IDs should be consistent for same SQL
        assert id1 == id3
        # IDs should be different for different SQL
        assert id1 != id2
        # IDs should be 12 characters long
        assert len(id1) == 12
        assert len(id2) == 12


class TestQueryExecutionMetrics:
    """Test cases for QueryExecutionMetrics model"""
    
    def test_metrics_creation(self):
        """Test creating metrics object"""
        metrics = QueryExecutionMetrics(
            query_id="test-123",
            execution_start_time=datetime.utcnow()
        )
        
        assert metrics.query_id == "test-123"
        assert metrics.status == QueryExecutionStatus.PENDING
        assert metrics.cache_hit is False
        assert metrics.execution_end_time is None
    
    def test_metrics_completion(self):
        """Test completing metrics"""
        start_time = datetime.utcnow()
        end_time = start_time + timedelta(seconds=2)
        
        metrics = QueryExecutionMetrics(
            query_id="test-123",
            execution_start_time=start_time,
            execution_end_time=end_time,
            total_execution_time=2.0,
            bytes_processed=1024,
            status=QueryExecutionStatus.COMPLETED
        )
        
        assert metrics.status == QueryExecutionStatus.COMPLETED
        assert metrics.total_execution_time == 2.0
        assert metrics.bytes_processed == 1024


class TestCachedQueryResult:
    """Test cases for CachedQueryResult model"""
    
    def test_cached_result_creation(self):
        """Test creating cached result"""
        result = QueryResult(
            data=[{'id': 1}],
            columns=['id'],
            column_types={'id': 'INTEGER'},
            row_count=1,
            execution_time=0.1,
            sql_query="SELECT * FROM test"
        )
        
        cached = CachedQueryResult(
            query_hash="abc123",
            result=result,
            cached_at=datetime.utcnow(),
            expires_at=datetime.utcnow() + timedelta(hours=1),
            last_accessed=datetime.utcnow()
        )
        
        assert cached.query_hash == "abc123"
        assert cached.result == result
        assert cached.access_count == 1
    
    def test_cached_result_expiration_check(self):
        """Test checking if cached result is expired"""
        result = QueryResult(
            data=[],
            columns=[],
            column_types={},
            row_count=0,
            execution_time=0.0,
            sql_query="SELECT 1"
        )
        
        # Create expired cache entry
        cached = CachedQueryResult(
            query_hash="expired",
            result=result,
            cached_at=datetime.utcnow() - timedelta(hours=2),
            expires_at=datetime.utcnow() - timedelta(hours=1),
            last_accessed=datetime.utcnow() - timedelta(hours=1)
        )
        
        assert datetime.utcnow() > cached.expires_at  # Should be expired


if __name__ == "__main__":
    pytest.main([__file__])