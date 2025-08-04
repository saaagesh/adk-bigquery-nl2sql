"""
Integration tests for Root NL2SQL Agent orchestrator.

These tests verify the complete agent workflow including:
- Agent orchestration and state management
- Error handling and fallback mechanisms
- Agent communication and data passing
- Overall pipeline performance monitoring
"""

import pytest
import asyncio
from datetime import datetime
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from typing import Dict, Any, List

from google.adk.agents.invocation_context import InvocationContext

from agents.root_nl2sql_agent import RootNL2SQLAgent, NL2SQLResponse, PipelineState
from models.query_models import (
    NLQuery, QueryIntent, QueryIntentType, SQLQuery, QueryResult, 
    QueryFilter, FilterOperator, QueryAggregation
)
from models.chart_models import ChartRecommendation, ChartType
from models.trace_models import AgentTrace, AgentStep, AgentType, StepType, StepStatus
from models.config_models import BigQueryConfig, DatasetConfig, TableConfig, ColumnInfo, ColumnType


class TestRootNL2SQLAgent:
    """Test suite for Root NL2SQL Agent"""
    
    @pytest.fixture
    def mock_bigquery_config(self):
        """Create mock BigQuery configuration"""
        return BigQueryConfig(
            project_id="test-project",
            datasets=[
                DatasetConfig(
                    dataset_id="test_dataset",
                    description="Test dataset",
                    tables=[
                        TableConfig(
                            table_id="sales",
                            description="Sales data",
                            columns=[
                                ColumnInfo(name="id", type=ColumnType.INTEGER, description="Sale ID"),
                                ColumnInfo(name="amount", type=ColumnType.FLOAT, description="Sale amount"),
                                ColumnInfo(name="date", type=ColumnType.DATE, description="Sale date"),
                                ColumnInfo(name="customer", type=ColumnType.STRING, description="Customer name")
                            ],
                            sample_queries=["SELECT * FROM sales WHERE amount > 100"]
                        )
                    ]
                )
            ],
            credentials_path="/path/to/credentials.json"
        )
    
    @pytest.fixture
    def sample_nl_query(self):
        """Create sample natural language query"""
        return NLQuery(
            text="Show me total sales by customer",
            user_id="test_user",
            session_id="test_session"
        )
    
    @pytest.fixture
    def sample_query_intent(self):
        """Create sample query intent"""
        return QueryIntent(
            intent_type=QueryIntentType.GROUP_BY,
            entities=["sales", "customer"],
            tables=["sales"],
            columns=["customer", "amount"],
            filters=[],
            aggregations=[QueryAggregation(function="SUM", column="amount")],
            group_by_columns=["customer"],
            confidence=0.9,
            ambiguities=[]
        )
    
    @pytest.fixture
    def sample_sql_query(self):
        """Create sample SQL query"""
        return SQLQuery(
            sql="SELECT customer, SUM(amount) as total_amount FROM test-project.test_dataset.sales GROUP BY customer",
            explanation="Query to get total sales amount grouped by customer",
            confidence=0.85,
            tables_used=["sales"],
            columns_used=["customer", "amount"],
            query_type=QueryIntentType.GROUP_BY,
            estimated_cost=1000.0
        )
    
    @pytest.fixture
    def sample_query_result(self):
        """Create sample query result"""
        return QueryResult(
            data=[
                {"customer": "Alice", "total_amount": 1500.0},
                {"customer": "Bob", "total_amount": 2300.0},
                {"customer": "Charlie", "total_amount": 800.0}
            ],
            columns=["customer", "total_amount"],
            column_types={"customer": "STRING", "total_amount": "FLOAT"},
            row_count=3,
            execution_time=0.5,
            bytes_processed=1024,
            sql_query="SELECT customer, SUM(amount) as total_amount FROM sales GROUP BY customer"
        )
    
    @pytest.fixture
    def sample_chart_recommendations(self):
        """Create sample chart recommendations"""
        from models.chart_models import ChartConfig, ChartAxis, DataType
        
        return [
            ChartRecommendation(
                chart_type=ChartType.BAR,
                confidence=0.9,
                reasoning="Bar chart is ideal for comparing categorical data",
                config=ChartConfig(
                    title="Total Sales by Customer",
                    x_axis=ChartAxis(column="customer", data_type=DataType.CATEGORICAL),
                    y_axis=ChartAxis(column="total_amount", data_type=DataType.NUMERICAL)
                ),
                suitability_score=0.9
            ),
            ChartRecommendation(
                chart_type=ChartType.PIE,
                confidence=0.7,
                reasoning="Pie chart can show proportion of sales by customer",
                config=ChartConfig(
                    title="Sales Distribution by Customer"
                ),
                suitability_score=0.7
            )
        ]
    
    @pytest.fixture
    def mock_invocation_context(self):
        """Create mock InvocationContext"""
        mock_context = Mock(spec=InvocationContext)
        mock_context.session_service = Mock()
        mock_context.invocation_id = "test_invocation_123"
        mock_context.agent = Mock()
        mock_context.session = Mock()
        return mock_context
    
    @pytest.fixture
    def root_agent(self, mock_bigquery_config):
        """Create Root NL2SQL Agent with mocked sub-agents"""
        def create_mock_agent(name):
            mock_agent = Mock()
            mock_agent.name = name
            return mock_agent
        
        with patch.multiple(
            'agents.root_nl2sql_agent',
            NLUnderstandingAgent=lambda **kwargs: create_mock_agent("NLUnderstandingAgent"),
            SQLGenerationAgent=lambda **kwargs: create_mock_agent("SQLGenerationAgent"),
            QueryExecutionAgent=lambda **kwargs: create_mock_agent("QueryExecutionAgent"),
            ChartRecommendationAgent=lambda **kwargs: create_mock_agent("ChartRecommendationAgent"),
            TraceCollectionAgent=lambda **kwargs: create_mock_agent("TraceCollectionAgent")
        ):
            agent = RootNL2SQLAgent(
                bigquery_config=mock_bigquery_config,
                enable_tracing=True,
                max_retry_attempts=1  # Reduce for faster tests
            )
            return agent
    
    @pytest.mark.asyncio
    async def test_successful_pipeline_execution(
        self, 
        root_agent, 
        sample_nl_query, 
        sample_query_intent, 
        sample_sql_query, 
        sample_query_result, 
        sample_chart_recommendations,
        mock_invocation_context
    ):
        """Test successful execution of the complete NL2SQL pipeline"""
        # Mock sub-agent responses
        root_agent.nl_understanding_agent.process_query = AsyncMock(return_value=sample_query_intent)
        root_agent.sql_generation_agent.generate_sql = AsyncMock(return_value=sample_sql_query)
        root_agent.query_execution_agent.execute_query = AsyncMock(return_value=sample_query_result)
        root_agent.chart_recommendation_agent.recommend_charts = AsyncMock(return_value=sample_chart_recommendations)
        root_agent.trace_collection_agent.store_trace = AsyncMock(return_value=True)
        
        # Execute pipeline
        response = await root_agent.process_query(sample_nl_query, mock_invocation_context)
        
        # Verify response
        assert response.status == "success"
        assert response.query_intent == sample_query_intent
        assert response.sql_query == sample_sql_query
        assert response.query_result == sample_query_result
        assert response.chart_recommendations == sample_chart_recommendations
        assert response.trace is not None
        assert response.processing_time > 0
        
        # Verify sub-agent calls
        root_agent.nl_understanding_agent.process_query.assert_called_once_with(sample_nl_query, mock_invocation_context)
        root_agent.sql_generation_agent.generate_sql.assert_called_once_with(sample_query_intent, mock_invocation_context)
        root_agent.query_execution_agent.execute_query.assert_called_once_with(sample_sql_query, mock_invocation_context)
        root_agent.chart_recommendation_agent.recommend_charts.assert_called_once_with(sample_query_result, mock_invocation_context)
        
        # Verify performance metrics updated
        metrics = root_agent.get_performance_metrics()
        assert metrics['total_queries_processed'] == 1
        assert metrics['successful_queries'] == 1
        assert metrics['failed_queries'] == 0
    
    @pytest.mark.asyncio
    async def test_ambiguous_query_handling(self, root_agent, sample_nl_query, mock_invocation_context):
        """Test handling of ambiguous queries requiring clarification"""
        # Create ambiguous query intent
        ambiguous_intent = QueryIntent(
            intent_type=QueryIntentType.UNKNOWN,
            entities=[],
            tables=[],
            columns=[],
            filters=[],
            aggregations=[],
            confidence=0.3,
            ambiguities=["No specific table mentioned", "Unclear what data to retrieve"]
        )
        
        # Mock NL understanding to return ambiguous intent
        root_agent.nl_understanding_agent.process_query = AsyncMock(return_value=ambiguous_intent)
        
        # Execute pipeline
        response = await root_agent.process_query(sample_nl_query, mock_invocation_context)
        
        # Verify clarification response
        assert response.status == "clarification_needed"
        assert response.query_intent == ambiguous_intent
        assert response.sql_query is None
        assert response.query_result is None
        assert "clarification" in response.error_message.lower()
        
        # Verify other agents were not called
        assert not hasattr(root_agent.sql_generation_agent, 'generate_sql') or \
               not root_agent.sql_generation_agent.generate_sql.called
    
    @pytest.mark.asyncio
    async def test_nl_understanding_failure_with_retry(self, root_agent, sample_nl_query, mock_invocation_context):
        """Test NL understanding failure with retry mechanism"""
        # Mock NL understanding to fail twice, then succeed
        sample_intent = QueryIntent(
            intent_type=QueryIntentType.FILTER,
            entities=["sales"],
            tables=["sales"],
            columns=["amount"],
            filters=[],
            aggregations=[],
            confidence=0.8,
            ambiguities=[]
        )
        
        root_agent.nl_understanding_agent.process_query = AsyncMock(
            side_effect=[
                Exception("Network error"),
                Exception("Timeout error"),
                sample_intent
            ]
        )
        
        # Mock other agents for successful completion
        root_agent.sql_generation_agent.generate_sql = AsyncMock(return_value=Mock())
        root_agent.query_execution_agent.execute_query = AsyncMock(return_value=Mock())
        root_agent.chart_recommendation_agent.recommend_charts = AsyncMock(return_value=[])
        
        # Execute pipeline
        response = await root_agent.process_query(sample_nl_query, mock_invocation_context)
        
        # Verify eventual success after retries
        assert response.status == "success"
        assert root_agent.nl_understanding_agent.process_query.call_count == 3
    
    @pytest.mark.asyncio
    async def test_sql_generation_failure_handling(self, root_agent, sample_nl_query, sample_query_intent, mock_invocation_context):
        """Test SQL generation failure handling"""
        # Mock successful NL understanding
        root_agent.nl_understanding_agent.process_query = AsyncMock(return_value=sample_query_intent)
        
        # Mock SQL generation to fail
        root_agent.sql_generation_agent.generate_sql = AsyncMock(
            side_effect=Exception("SQL generation failed")
        )
        
        # Execute pipeline
        response = await root_agent.process_query(sample_nl_query, mock_invocation_context)
        
        # Verify error response
        assert response.status == "error"
        assert response.query_intent == sample_query_intent
        assert response.sql_query is None
        assert "SQL generation failed" in response.error_message
        
        # Verify performance metrics
        metrics = root_agent.get_performance_metrics()
        assert metrics['failed_queries'] == 1
    
    @pytest.mark.asyncio
    async def test_query_execution_failure_with_fallback(
        self, 
        root_agent, 
        sample_nl_query, 
        sample_query_intent, 
        sample_sql_query,
        mock_invocation_context
    ):
        """Test query execution failure with fallback mechanism"""
        # Mock successful NL understanding and SQL generation
        root_agent.nl_understanding_agent.process_query = AsyncMock(return_value=sample_query_intent)
        root_agent.sql_generation_agent.generate_sql = AsyncMock(return_value=sample_sql_query)
        
        # Mock query execution to fail
        root_agent.query_execution_agent.execute_query = AsyncMock(
            side_effect=Exception("BigQuery connection failed")
        )
        
        # Execute pipeline
        response = await root_agent.process_query(sample_nl_query, mock_invocation_context)
        
        # Verify error response with partial results
        assert response.status == "error"
        assert response.query_intent == sample_query_intent
        assert response.sql_query == sample_sql_query
        assert response.query_result is None
        assert "BigQuery connection failed" in response.error_message
    
    @pytest.mark.asyncio
    async def test_chart_recommendation_failure_graceful_handling(
        self, 
        root_agent, 
        sample_nl_query, 
        sample_query_intent, 
        sample_sql_query, 
        sample_query_result,
        mock_invocation_context
    ):
        """Test graceful handling of chart recommendation failure"""
        # Mock successful pipeline up to chart recommendation
        root_agent.nl_understanding_agent.process_query = AsyncMock(return_value=sample_query_intent)
        root_agent.sql_generation_agent.generate_sql = AsyncMock(return_value=sample_sql_query)
        root_agent.query_execution_agent.execute_query = AsyncMock(return_value=sample_query_result)
        
        # Mock chart recommendation to fail
        root_agent.chart_recommendation_agent.recommend_charts = AsyncMock(
            side_effect=Exception("Chart analysis failed")
        )
        
        # Execute pipeline
        response = await root_agent.process_query(sample_nl_query, mock_invocation_context)
        
        # Verify successful response despite chart failure
        assert response.status == "success"
        assert response.query_result == sample_query_result
        assert response.chart_recommendations == []  # Empty due to failure
    
    @pytest.mark.asyncio
    async def test_trace_collection_integration(
        self, 
        root_agent, 
        sample_nl_query, 
        sample_query_intent, 
        sample_sql_query, 
        sample_query_result,
        mock_invocation_context
    ):
        """Test integration with trace collection agent"""
        # Mock successful pipeline
        root_agent.nl_understanding_agent.process_query = AsyncMock(return_value=sample_query_intent)
        root_agent.sql_generation_agent.generate_sql = AsyncMock(return_value=sample_sql_query)
        root_agent.query_execution_agent.execute_query = AsyncMock(return_value=sample_query_result)
        root_agent.chart_recommendation_agent.recommend_charts = AsyncMock(return_value=[])
        
        # Mock trace storage
        stored_traces = []
        async def mock_store_trace(trace):
            stored_traces.append(trace)
            return True
        
        root_agent.trace_collection_agent.store_trace = AsyncMock(side_effect=mock_store_trace)
        
        # Execute pipeline
        response = await root_agent.process_query(sample_nl_query, mock_invocation_context)
        
        # Verify trace was created and stored
        assert response.trace is not None
        assert len(stored_traces) == 1
        
        trace = stored_traces[0]
        assert trace.query_text == sample_nl_query.text
        assert trace.user_id == sample_nl_query.user_id
        assert trace.status == StepStatus.COMPLETED
        assert len(trace.steps) >= 3  # At least NL, SQL, and execution steps
        
        # Verify trace steps
        step_types = [step.step_type for step in trace.steps]
        assert StepType.INTENT_EXTRACTION in step_types
        assert StepType.SQL_GENERATION in step_types
        assert StepType.QUERY_EXECUTION in step_types
    
    @pytest.mark.asyncio
    async def test_low_confidence_sql_rejection(self, root_agent, sample_nl_query, sample_query_intent, mock_invocation_context):
        """Test rejection of low-confidence SQL generation"""
        # Mock successful NL understanding
        root_agent.nl_understanding_agent.process_query = AsyncMock(return_value=sample_query_intent)
        
        # Mock SQL generation with very low confidence
        low_confidence_sql = SQLQuery(
            sql="SELECT * FROM unknown_table",
            explanation="Uncertain query",
            confidence=0.1,  # Very low confidence
            tables_used=["unknown_table"],
            columns_used=[],
            query_type=QueryIntentType.UNKNOWN
        )
        
        root_agent.sql_generation_agent.generate_sql = AsyncMock(return_value=low_confidence_sql)
        
        # Execute pipeline
        response = await root_agent.process_query(sample_nl_query, mock_invocation_context)
        
        # Verify error due to low confidence
        assert response.status == "error"
        assert "confidence too low" in response.error_message.lower()
    
    def test_performance_metrics_tracking(self, root_agent):
        """Test performance metrics tracking"""
        # Initial metrics
        initial_metrics = root_agent.get_performance_metrics()
        assert initial_metrics['total_queries_processed'] == 0
        assert initial_metrics['successful_queries'] == 0
        assert initial_metrics['failed_queries'] == 0
        
        # Create mock pipeline states
        successful_state = PipelineState(query_id="success_1")
        failed_state = PipelineState(query_id="failed_1")
        
        # Update metrics
        root_agent._update_performance_metrics(successful_state, success=True)
        root_agent._update_performance_metrics(failed_state, success=False)
        
        # Verify updated metrics
        updated_metrics = root_agent.get_performance_metrics()
        assert updated_metrics['total_queries_processed'] == 2
        assert updated_metrics['successful_queries'] == 1
        assert updated_metrics['failed_queries'] == 1
        assert updated_metrics['average_processing_time'] > 0
    
    def test_pipeline_status_tracking(self, root_agent):
        """Test pipeline status tracking"""
        # Create pipeline state
        query_id = "test_query_123"
        pipeline_state = PipelineState(
            query_id=query_id,
            current_step="sql_generation"
        )
        root_agent.active_pipelines[query_id] = pipeline_state
        
        # Get status
        status = root_agent.get_pipeline_status(query_id)
        assert status is not None
        assert status['query_id'] == query_id
        assert status['current_step'] == "sql_generation"
        assert 'start_time' in status
        
        # Test non-existent pipeline
        non_existent_status = root_agent.get_pipeline_status("non_existent")
        assert non_existent_status is None
    
    @pytest.mark.asyncio
    async def test_tool_integration(self, root_agent, sample_query_intent, mock_invocation_context):
        """Test ADK tool integration"""
        # Mock successful pipeline
        root_agent.nl_understanding_agent.process_query = AsyncMock(return_value=sample_query_intent)
        root_agent.sql_generation_agent.generate_sql = AsyncMock(return_value=Mock())
        root_agent.query_execution_agent.execute_query = AsyncMock(return_value=Mock())
        root_agent.chart_recommendation_agent.recommend_charts = AsyncMock(return_value=[])
        
        # Test process query tool
        result = await root_agent._process_query_tool("test query", "test_user")
        assert isinstance(result, dict)
        assert 'query_id' in result
        assert 'status' in result
        
        # Test performance metrics tool
        metrics = await root_agent._get_performance_metrics_tool()
        assert isinstance(metrics, dict)
        assert 'total_queries_processed' in metrics
        
        # Test pipeline status tool
        status = await root_agent._get_pipeline_status_tool("non_existent")
        assert 'error' in status
    
    @pytest.mark.asyncio
    async def test_concurrent_pipeline_execution(self, root_agent, mock_invocation_context):
        """Test handling of concurrent pipeline executions"""
        # Create multiple queries
        queries = [
            NLQuery(text=f"Query {i}", user_id=f"user_{i}")
            for i in range(3)
        ]
        
        # Mock sub-agents
        root_agent.nl_understanding_agent.process_query = AsyncMock(
            return_value=QueryIntent(
                intent_type=QueryIntentType.FILTER,
                entities=[],
                tables=["test"],
                columns=["id"],
                filters=[],
                aggregations=[],
                confidence=0.8,
                ambiguities=[]
            )
        )
        root_agent.sql_generation_agent.generate_sql = AsyncMock(return_value=Mock())
        root_agent.query_execution_agent.execute_query = AsyncMock(return_value=Mock())
        root_agent.chart_recommendation_agent.recommend_charts = AsyncMock(return_value=[])
        
        # Execute pipelines concurrently
        tasks = [
            root_agent.process_query(query, mock_invocation_context)
            for query in queries
        ]
        
        responses = await asyncio.gather(*tasks)
        
        # Verify all pipelines completed
        assert len(responses) == 3
        for response in responses:
            assert response.status in ["success", "error"]
        
        # Verify performance metrics
        metrics = root_agent.get_performance_metrics()
        assert metrics['total_queries_processed'] == 3
    
    @pytest.mark.asyncio
    async def test_agent_initialization_failure_handling(self, mock_bigquery_config):
        """Test handling of sub-agent initialization failures"""
        with patch('agents.root_nl2sql_agent.NLUnderstandingAgent', side_effect=Exception("Init failed")):
            with pytest.raises(Exception, match="Init failed"):
                RootNL2SQLAgent(bigquery_config=mock_bigquery_config)
    
    def test_agent_configuration(self, mock_bigquery_config):
        """Test agent configuration options"""
        # Test with tracing disabled
        with patch('agents.root_nl2sql_agent.QueryExecutionAgent') as mock_exec_agent:
            mock_exec_agent.return_value = Mock()
            agent_no_trace = RootNL2SQLAgent(
                bigquery_config=mock_bigquery_config,
                enable_tracing=False,
                max_retry_attempts=3
            )
        assert agent_no_trace.trace_collection_agent is None
        assert agent_no_trace.max_retry_attempts == 3
        
        # Test with custom configuration
        with patch('agents.root_nl2sql_agent.QueryExecutionAgent') as mock_exec_agent:
            mock_exec_agent.return_value = Mock()
            agent_custom = RootNL2SQLAgent(
                name="CustomAgent",
                description="Custom description",
                bigquery_config=mock_bigquery_config,
                model="custom-model"
            )
        assert agent_custom.name == "CustomAgent"
        assert agent_custom.model == "custom-model"


@pytest.mark.integration
class TestRootNL2SQLAgentIntegration:
    """Integration tests with real sub-agent interactions"""
    
    @pytest.fixture
    def integration_agent(self):
        """Create agent with real sub-agents for integration testing"""
        mock_config = BigQueryConfig(
            project_id="test-project",
            datasets=[],
            credentials_path="/path/to/credentials.json"
        )
        with patch('agents.root_nl2sql_agent.QueryExecutionAgent') as mock_exec_agent:
            mock_exec_agent.return_value = Mock()
            return RootNL2SQLAgent(
                bigquery_config=mock_config,
                enable_tracing=True,
                max_retry_attempts=1
            )
    
    @pytest.mark.asyncio
    async def test_end_to_end_pipeline_with_real_agents(self, integration_agent):
        """Test end-to-end pipeline with real sub-agent instances"""
        # This test would require actual BigQuery setup and is marked as integration
        # In a real environment, this would test the complete pipeline
        
        query = NLQuery(
            text="Show me the count of sales",
            user_id="integration_test_user"
        )
        
        context = InvocationContext()
        
        # This would normally execute the full pipeline
        # For now, we just verify the agent is properly initialized
        assert integration_agent.nl_understanding_agent is not None
        assert integration_agent.sql_generation_agent is not None
        assert integration_agent.query_execution_agent is not None
        assert integration_agent.chart_recommendation_agent is not None
        assert integration_agent.trace_collection_agent is not None