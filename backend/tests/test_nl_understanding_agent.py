"""
Unit tests for the NL Understanding Agent
"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock
from datetime import datetime

from agents.nl_understanding_agent import (
    NLUnderstandingAgent, EntityExtractionResult, IntentClassificationResult,
    AmbiguityDetectionResult
)
from models.query_models import (
    NLQuery, QueryIntent, QueryIntentType, QueryFilter, QueryAggregation,
    FilterOperator
)
from models.config_models import (
    BigQueryConfig, DatasetConfig, TableConfig, ColumnInfo
)


class TestNLUnderstandingAgent:
    """Test cases for the NL Understanding Agent"""
    
    @pytest.fixture
    def sample_bigquery_config(self):
        """Create a sample BigQuery configuration for testing"""
        return BigQueryConfig(
            project_id="test-project",
            datasets=[
                DatasetConfig(
                    dataset_id="sales_data",
                    description="Sales transaction data",
                    tables=[
                        TableConfig(
                            table_id="transactions",
                            description="Customer transaction records",
                            columns=[
                                ColumnInfo(name="customer_id", type="STRING", description="Customer identifier"),
                                ColumnInfo(name="transaction_date", type="DATE", description="Transaction date"),
                                ColumnInfo(name="amount", type="FLOAT", description="Transaction amount"),
                                ColumnInfo(name="product_name", type="STRING", description="Product name"),
                                ColumnInfo(name="category", type="STRING", description="Product category")
                            ],
                            sample_queries=["SELECT * FROM transactions WHERE amount > 100"]
                        ),
                        TableConfig(
                            table_id="customers",
                            description="Customer information",
                            columns=[
                                ColumnInfo(name="customer_id", type="STRING", description="Customer identifier"),
                                ColumnInfo(name="name", type="STRING", description="Customer name"),
                                ColumnInfo(name="email", type="STRING", description="Customer email"),
                                ColumnInfo(name="registration_date", type="DATE", description="Registration date")
                            ],
                            sample_queries=["SELECT * FROM customers"]
                        )
                    ]
                )
            ],
            credentials_path="/path/to/credentials.json",
            location="US"
        )
    
    @pytest.fixture
    def nl_agent(self, sample_bigquery_config):
        """Create an NL Understanding Agent instance for testing"""
        return NLUnderstandingAgent(
            name="TestNLAgent",
            description="Test NL Understanding Agent",
            bigquery_config=sample_bigquery_config
        )
    
    @pytest.fixture
    def sample_nl_query(self):
        """Create a sample natural language query"""
        return NLQuery(
            text="Show me the total sales amount for each customer",
            user_id="test_user",
            timestamp=datetime.utcnow(),
            context={"session_id": "test_session"}
        )
    
    @pytest.mark.asyncio
    async def test_agent_initialization(self, sample_bigquery_config):
        """Test that the agent initializes correctly"""
        agent = NLUnderstandingAgent(
            name="TestAgent",
            description="Test Description",
            bigquery_config=sample_bigquery_config
        )
        
        assert agent.name == "TestAgent"
        assert agent.description == "Test Description"
        assert agent.bigquery_config == sample_bigquery_config
        assert len(agent.tools) == 3  # extract_entities, classify_intent, detect_ambiguity
        
        # Check that tools are properly named
        tool_names = [tool.name for tool in agent.tools]
        assert "_extract_entities_tool" in tool_names
        assert "_classify_intent_tool" in tool_names
        assert "_detect_ambiguity_tool" in tool_names
    
    @pytest.mark.asyncio
    async def test_extract_entities_basic(self, nl_agent):
        """Test basic entity extraction functionality"""
        text = "Show me transactions from customers table where amount is greater than 100"
        
        result = await nl_agent._extract_entities(text, None)
        
        assert isinstance(result, EntityExtractionResult)
        assert "transactions" in result.table_references
        assert "customers" in result.table_references
        assert "amount" in result.column_references
        assert 100.0 in result.numeric_values
    
    @pytest.mark.asyncio
    async def test_extract_entities_with_dates(self, nl_agent):
        """Test entity extraction with date references"""
        text = "Show sales from 2023-01-01 to 2023-12-31 and last month"
        
        result = await nl_agent._extract_entities(text, None)
        
        assert "2023-01-01" in result.date_references
        assert "2023-12-31" in result.date_references
        assert "last month" in result.date_references
    
    @pytest.mark.asyncio
    async def test_classify_intent_aggregation(self, nl_agent):
        """Test intent classification for aggregation queries"""
        text = "What is the total amount of sales?"
        entities = EntityExtractionResult(
            entities=["sales"],
            table_references=["transactions"],
            column_references=["amount"],
            numeric_values=[]
        )
        
        result = await nl_agent._classify_intent(text, entities, None)
        
        assert isinstance(result, IntentClassificationResult)
        assert result.primary_intent == QueryIntentType.SUM
        assert result.confidence > 0.5
        assert "sum" in result.reasoning.lower()
    
    @pytest.mark.asyncio
    async def test_classify_intent_count(self, nl_agent):
        """Test intent classification for count queries"""
        text = "How many customers do we have?"
        entities = EntityExtractionResult(
            entities=["customers"],
            table_references=["customers"],
            column_references=[],
            numeric_values=[]
        )
        
        result = await nl_agent._classify_intent(text, entities, None)
        
        assert result.primary_intent == QueryIntentType.COUNT
        assert result.confidence > 0.5
    
    @pytest.mark.asyncio
    async def test_classify_intent_filter(self, nl_agent):
        """Test intent classification for filter queries"""
        text = "Show customers where registration_date is greater than 2023-01-01"
        entities = EntityExtractionResult(
            entities=["customers"],
            table_references=["customers"],
            column_references=["registration_date"],
            date_references=["2023-01-01"]
        )
        
        result = await nl_agent._classify_intent(text, entities, None)
        
        assert result.primary_intent == QueryIntentType.FILTER
        assert result.confidence > 0.5
    
    @pytest.mark.asyncio
    async def test_classify_intent_group_by(self, nl_agent):
        """Test intent classification for group by queries"""
        text = "Show total sales amount grouped by category"
        entities = EntityExtractionResult(
            entities=["sales"],
            table_references=["transactions"],
            column_references=["amount", "category"],
            numeric_values=[]
        )
        
        result = await nl_agent._classify_intent(text, entities, None)
        
        assert result.primary_intent == QueryIntentType.GROUP_BY
        assert result.confidence > 0.5
    
    @pytest.mark.asyncio
    async def test_classify_intent_time_series(self, nl_agent):
        """Test intent classification for time series queries"""
        text = "Show sales trend over time by month"
        entities = EntityExtractionResult(
            entities=["sales"],
            table_references=["transactions"],
            column_references=["amount"],
            numeric_values=[]
        )
        
        result = await nl_agent._classify_intent(text, entities, None)
        
        assert result.primary_intent == QueryIntentType.TIME_SERIES
        assert result.confidence > 0.5
    
    @pytest.mark.asyncio
    async def test_detect_ambiguity_no_table(self, nl_agent):
        """Test ambiguity detection when no table is specified"""
        text = "Show me all the data"
        entities = EntityExtractionResult(
            entities=["data"],
            table_references=[],
            column_references=[],
            numeric_values=[]
        )
        
        result = await nl_agent._detect_ambiguity(text, entities, None)
        
        assert isinstance(result, AmbiguityDetectionResult)
        assert result.has_ambiguity is True
        assert "No specific table mentioned" in result.ambiguities
        assert len(result.clarification_questions) > 0
    
    @pytest.mark.asyncio
    async def test_detect_ambiguity_multiple_tables(self, nl_agent):
        """Test ambiguity detection with multiple tables"""
        text = "Show data from transactions and customers"
        entities = EntityExtractionResult(
            entities=["data"],
            table_references=["transactions", "customers"],
            column_references=[],
            numeric_values=[]
        )
        
        result = await nl_agent._detect_ambiguity(text, entities, None)
        
        assert result.has_ambiguity is True
        assert "Multiple tables referenced" in result.ambiguities[0]
        assert any("join" in q.lower() for q in result.clarification_questions)
    
    @pytest.mark.asyncio
    async def test_detect_ambiguity_vague_quantifiers(self, nl_agent):
        """Test ambiguity detection with vague quantifiers"""
        text = "Show me some customers with many transactions"
        entities = EntityExtractionResult(
            entities=["customers", "transactions"],
            table_references=["customers", "transactions"],
            column_references=[],
            numeric_values=[]
        )
        
        result = await nl_agent._detect_ambiguity(text, entities, None)
        
        assert result.has_ambiguity is True
        assert "Vague quantifiers used" in result.ambiguities
    
    @pytest.mark.asyncio
    async def test_extract_filters_equality(self, nl_agent):
        """Test filter extraction for equality conditions"""
        text = "Show customers where name equals John"
        entities = EntityExtractionResult(
            entities=["customers", "John"],
            table_references=["customers"],
            column_references=["name"],
            numeric_values=[]
        )
        
        filters = nl_agent._extract_filters(text, entities)
        
        assert len(filters) > 0
        filter_obj = filters[0]
        assert filter_obj.column == "name"
        assert filter_obj.operator == FilterOperator.EQUALS
        assert filter_obj.value == "john"  # Should be lowercase from processing
    
    @pytest.mark.asyncio
    async def test_extract_filters_range(self, nl_agent):
        """Test filter extraction for range conditions"""
        text = "Show transactions where amount is greater than 100"
        entities = EntityExtractionResult(
            entities=["transactions"],
            table_references=["transactions"],
            column_references=["amount"],
            numeric_values=[100.0]
        )
        
        filters = nl_agent._extract_filters(text, entities)
        
        assert len(filters) > 0
        filter_obj = filters[0]
        assert filter_obj.column == "amount"
        assert filter_obj.operator == FilterOperator.GREATER_THAN
        assert filter_obj.value == 100.0
    
    @pytest.mark.asyncio
    async def test_extract_filters_between(self, nl_agent):
        """Test filter extraction for between conditions"""
        text = "Show transactions where amount between 100 and 500"
        entities = EntityExtractionResult(
            entities=["transactions"],
            table_references=["transactions"],
            column_references=["amount"],
            numeric_values=[100.0, 500.0]
        )
        
        filters = nl_agent._extract_filters(text, entities)
        
        assert len(filters) > 0
        filter_obj = filters[0]
        assert filter_obj.column == "amount"
        assert filter_obj.operator == FilterOperator.BETWEEN
        assert filter_obj.value == [100.0, 500.0]
    
    @pytest.mark.asyncio
    async def test_extract_aggregations_count(self, nl_agent):
        """Test aggregation extraction for count functions"""
        text = "Count the number of customers"
        entities = EntityExtractionResult(
            entities=["customers"],
            table_references=["customers"],
            column_references=["customer_id"],
            numeric_values=[]
        )
        
        aggregations = nl_agent._extract_aggregations(text, entities)
        
        assert len(aggregations) > 0
        agg = aggregations[0]
        assert agg.function == "COUNT"
        assert agg.column is None  # COUNT(*) case
    
    @pytest.mark.asyncio
    async def test_extract_aggregations_sum(self, nl_agent):
        """Test aggregation extraction for sum functions"""
        text = "What is the sum of amount in transactions?"
        entities = EntityExtractionResult(
            entities=["transactions"],
            table_references=["transactions"],
            column_references=["amount"],
            numeric_values=[]
        )
        
        aggregations = nl_agent._extract_aggregations(text, entities)
        
        assert len(aggregations) > 0
        agg = aggregations[0]
        assert agg.function == "SUM"
        assert agg.column == "amount"
    
    @pytest.mark.asyncio
    async def test_extract_aggregations_average(self, nl_agent):
        """Test aggregation extraction for average functions"""
        text = "Calculate the average amount per transaction"
        entities = EntityExtractionResult(
            entities=["transaction"],
            table_references=["transactions"],
            column_references=["amount"],
            numeric_values=[]
        )
        
        aggregations = nl_agent._extract_aggregations(text, entities)
        
        assert len(aggregations) > 0
        agg = aggregations[0]
        assert agg.function == "AVG"
        assert agg.column == "amount"
    
    @pytest.mark.asyncio
    async def test_process_query_complete_workflow(self, nl_agent, sample_nl_query):
        """Test the complete query processing workflow"""
        mock_context = Mock()
        
        result = await nl_agent.process_query(sample_nl_query, mock_context)
        
        assert isinstance(result, QueryIntent)
        assert result.intent_type in [QueryIntentType.SUM, QueryIntentType.AGGREGATION, QueryIntentType.GROUP_BY]
        assert result.confidence > 0.0
        assert len(result.tables) > 0 or len(result.columns) > 0  # Should extract some entities
    
    @pytest.mark.asyncio
    async def test_process_query_error_handling(self, sample_bigquery_config):
        """Test error handling in query processing"""
        # Create agent with invalid config to trigger errors
        agent = NLUnderstandingAgent(bigquery_config=None)
        
        # Create a mock that will raise an exception
        agent._extract_entities = AsyncMock(side_effect=Exception("Test error"))
        
        nl_query = NLQuery(
            text="Show me some data",
            user_id="test_user"
        )
        
        mock_context = Mock()
        result = await agent.process_query(nl_query, mock_context)
        
        # Should return unknown intent with low confidence on errors
        assert result.intent_type == QueryIntentType.UNKNOWN
        assert result.confidence == 0.0
        assert len(result.ambiguities) > 0
    
    @pytest.mark.asyncio
    async def test_tool_wrappers(self, nl_agent):
        """Test that tool wrapper methods work correctly"""
        text = "Show me transactions where amount > 100"
        
        # Test extract_entities_tool
        entities_result = await nl_agent._extract_entities_tool(text)
        assert isinstance(entities_result, dict)
        assert "table_references" in entities_result
        assert "column_references" in entities_result
        
        # Test classify_intent_tool
        intent_result = await nl_agent._classify_intent_tool(text)
        assert isinstance(intent_result, dict)
        assert "primary_intent" in intent_result
        assert "confidence" in intent_result
        
        # Test detect_ambiguity_tool
        ambiguity_result = await nl_agent._detect_ambiguity_tool(text)
        assert isinstance(ambiguity_result, dict)
        assert "has_ambiguity" in ambiguity_result
        assert "ambiguities" in ambiguity_result
    
    def test_regex_patterns_compilation(self, nl_agent):
        """Test that regex patterns are compiled correctly"""
        # Test date patterns
        assert len(nl_agent.date_patterns) > 0
        
        # Test numeric patterns
        assert len(nl_agent.numeric_patterns) > 0
        
        # Test aggregation patterns
        assert "count" in nl_agent.aggregation_patterns
        assert "sum" in nl_agent.aggregation_patterns
        assert "average" in nl_agent.aggregation_patterns
        
        # Test filter patterns
        assert "equals" in nl_agent.filter_patterns
        assert "greater_than" in nl_agent.filter_patterns
        assert "less_than" in nl_agent.filter_patterns
    
    @pytest.mark.asyncio
    async def test_complex_query_processing(self, nl_agent):
        """Test processing of complex queries with multiple intents"""
        complex_query = NLQuery(
            text="Show me the average transaction amount by category for customers registered after 2023-01-01, ordered by amount descending",
            user_id="test_user"
        )
        
        mock_context = Mock()
        result = await nl_agent.process_query(complex_query, mock_context)
        
        assert isinstance(result, QueryIntent)
        # Should detect multiple intent types
        assert result.intent_type in [QueryIntentType.AVERAGE, QueryIntentType.GROUP_BY, QueryIntentType.FILTER]
        assert len(result.tables) > 0
        assert len(result.columns) > 0
        assert result.confidence > 0.0
    
    @pytest.mark.asyncio
    async def test_entity_extraction_edge_cases(self, nl_agent):
        """Test entity extraction with edge cases"""
        # Empty text
        result = await nl_agent._extract_entities("", None)
        assert len(result.entities) == 0
        assert len(result.table_references) == 0
        
        # Text with no recognizable entities
        result = await nl_agent._extract_entities("hello world", None)
        assert len(result.table_references) == 0
        
        # Text with numbers in different formats
        result = await nl_agent._extract_entities("Show 1,000 items and 3.14 percent", None)
        assert 1000.0 in result.numeric_values
        assert 3.14 in result.numeric_values
    
    @pytest.mark.asyncio
    async def test_intent_classification_edge_cases(self, nl_agent):
        """Test intent classification with edge cases"""
        # Empty entities
        empty_entities = EntityExtractionResult()
        
        result = await nl_agent._classify_intent("show data", empty_entities, None)
        assert result.primary_intent == QueryIntentType.AGGREGATION  # Default fallback
        assert result.confidence == 0.3  # Low confidence for fallback
        
        # Multiple strong intent signals
        result = await nl_agent._classify_intent(
            "count the sum of average amounts grouped by category", 
            empty_entities, 
            None
        )
        assert result.confidence > 0.5
        assert len(result.secondary_intents) > 0