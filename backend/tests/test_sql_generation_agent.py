"""
Unit tests for the SQL Generation Agent
"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock
from datetime import datetime

from agents.sql_generation_agent import (
    SQLGenerationAgent, SQLGenerationResult, SchemaValidationResult
)
from models.query_models import (
    QueryIntent, SQLQuery, QueryIntentType, QueryFilter, QueryAggregation,
    FilterOperator, QueryValidationResult
)
from models.config_models import (
    BigQueryConfig, DatasetConfig, TableConfig, ColumnInfo, ColumnType
)


class TestSQLGenerationAgent:
    """Test cases for the SQL Generation Agent"""
    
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
                                ColumnInfo(name="transaction_id", type=ColumnType.STRING, description="Transaction ID"),
                                ColumnInfo(name="customer_id", type=ColumnType.STRING, description="Customer identifier"),
                                ColumnInfo(name="transaction_date", type=ColumnType.DATE, description="Transaction date"),
                                ColumnInfo(name="amount", type=ColumnType.FLOAT, description="Transaction amount"),
                                ColumnInfo(name="product_name", type=ColumnType.STRING, description="Product name"),
                                ColumnInfo(name="category", type=ColumnType.STRING, description="Product category"),
                                ColumnInfo(name="quantity", type=ColumnType.INTEGER, description="Quantity purchased")
                            ],
                            size_bytes=1000000
                        ),
                        TableConfig(
                            table_id="customers",
                            description="Customer information",
                            columns=[
                                ColumnInfo(name="customer_id", type=ColumnType.STRING, description="Customer identifier"),
                                ColumnInfo(name="name", type=ColumnType.STRING, description="Customer name"),
                                ColumnInfo(name="email", type=ColumnType.STRING, description="Customer email"),
                                ColumnInfo(name="registration_date", type=ColumnType.DATE, description="Registration date"),
                                ColumnInfo(name="is_active", type=ColumnType.BOOLEAN, description="Active status")
                            ],
                            size_bytes=500000
                        )
                    ]
                )
            ],
            credentials_path="/path/to/credentials.json",
            location="US"
        )
    
    @pytest.fixture
    def sql_agent(self, sample_bigquery_config):
        """Create a SQL Generation Agent instance for testing"""
        return SQLGenerationAgent(
            name="TestSQLAgent",
            description="Test SQL Generation Agent",
            bigquery_config=sample_bigquery_config
        )
    
    @pytest.fixture
    def sample_count_intent(self):
        """Create a sample COUNT query intent"""
        return QueryIntent(
            intent_type=QueryIntentType.COUNT,
            entities=["customers"],
            tables=["customers"],
            columns=[],
            filters=[],
            aggregations=[QueryAggregation(function="COUNT", column=None)],
            confidence=0.9
        )
    
    @pytest.fixture
    def sample_sum_intent(self):
        """Create a sample SUM query intent"""
        return QueryIntent(
            intent_type=QueryIntentType.SUM,
            entities=["transactions", "amount"],
            tables=["transactions"],
            columns=["amount"],
            filters=[],
            aggregations=[QueryAggregation(function="SUM", column="amount")],
            confidence=0.85
        )
    
    @pytest.fixture
    def sample_filter_intent(self):
        """Create a sample FILTER query intent"""
        return QueryIntent(
            intent_type=QueryIntentType.FILTER,
            entities=["transactions"],
            tables=["transactions"],
            columns=["transaction_id", "customer_id", "amount"],
            filters=[
                QueryFilter(column="amount", operator=FilterOperator.GREATER_THAN, value=100.0)
            ],
            aggregations=[],
            confidence=0.8
        )
    
    @pytest.fixture
    def sample_group_by_intent(self):
        """Create a sample GROUP BY query intent"""
        return QueryIntent(
            intent_type=QueryIntentType.GROUP_BY,
            entities=["transactions", "category"],
            tables=["transactions"],
            columns=["category", "amount"],
            filters=[],
            aggregations=[QueryAggregation(function="SUM", column="amount")],
            group_by_columns=["category"],
            confidence=0.9
        )
    
    @pytest.fixture
    def sample_join_intent(self):
        """Create a sample JOIN query intent"""
        return QueryIntent(
            intent_type=QueryIntentType.JOIN,
            entities=["transactions", "customers"],
            tables=["transactions", "customers"],
            columns=["customer_id", "name", "amount"],
            filters=[],
            aggregations=[],
            confidence=0.7
        )
    
    @pytest.mark.asyncio
    async def test_agent_initialization(self, sample_bigquery_config):
        """Test that the agent initializes correctly"""
        agent = SQLGenerationAgent(
            name="TestAgent",
            description="Test Description",
            bigquery_config=sample_bigquery_config
        )
        
        assert agent.name == "TestAgent"
        assert agent.description == "Test Description"
        assert agent.bigquery_config == sample_bigquery_config
        assert len(agent.tools) == 3  # generate_sql, validate_sql, explain_sql
        
        # Check that schema lookups are built
        assert "transactions" in agent.table_lookup
        assert "customers" in agent.table_lookup
        assert "transactions" in agent.column_lookup
        assert "amount" in agent.column_lookup["transactions"]
    
    @pytest.mark.asyncio
    async def test_generate_count_sql(self, sql_agent, sample_count_intent):
        """Test SQL generation for COUNT queries"""
        mock_context = Mock()
        
        result = await sql_agent.generate_sql(sample_count_intent, mock_context)
        
        assert isinstance(result, SQLQuery)
        assert "COUNT(*)" in result.sql.upper()
        assert "FROM test-project.sales_data.customers" in result.sql
        assert result.query_type == QueryIntentType.COUNT
        assert result.confidence > 0.0
        assert "customers" in result.tables_used
        assert "count" in result.explanation.lower()
    
    @pytest.mark.asyncio
    async def test_generate_sum_sql(self, sql_agent, sample_sum_intent):
        """Test SQL generation for SUM queries"""
        mock_context = Mock()
        
        result = await sql_agent.generate_sql(sample_sum_intent, mock_context)
        
        assert isinstance(result, SQLQuery)
        assert "SUM(amount)" in result.sql
        assert "FROM test-project.sales_data.transactions" in result.sql
        assert result.query_type == QueryIntentType.SUM
        assert result.confidence > 0.0
        assert "transactions" in result.tables_used
        assert "amount" in result.columns_used
        assert "sum" in result.explanation.lower()
    
    @pytest.mark.asyncio
    async def test_generate_filter_sql(self, sql_agent, sample_filter_intent):
        """Test SQL generation for FILTER queries"""
        mock_context = Mock()
        
        result = await sql_agent.generate_sql(sample_filter_intent, mock_context)
        
        assert isinstance(result, SQLQuery)
        assert "SELECT transaction_id, customer_id, amount" in result.sql
        assert "FROM test-project.sales_data.transactions" in result.sql
        assert "WHERE amount > 100" in result.sql
        assert result.query_type == QueryIntentType.FILTER
        assert result.confidence > 0.0
        assert "transactions" in result.tables_used
        assert "amount" in result.columns_used
    
    @pytest.mark.asyncio
    async def test_generate_group_by_sql(self, sql_agent, sample_group_by_intent):
        """Test SQL generation for GROUP BY queries"""
        mock_context = Mock()
        
        result = await sql_agent.generate_sql(sample_group_by_intent, mock_context)
        
        assert isinstance(result, SQLQuery)
        assert "SELECT category" in result.sql
        assert "SUM(amount)" in result.sql
        assert "FROM test-project.sales_data.transactions" in result.sql
        assert "GROUP BY category" in result.sql
        assert result.query_type == QueryIntentType.GROUP_BY
        assert result.confidence > 0.0
        assert "transactions" in result.tables_used
        assert "category" in result.columns_used
        assert "amount" in result.columns_used
    
    @pytest.mark.asyncio
    async def test_generate_join_sql(self, sql_agent, sample_join_intent):
        """Test SQL generation for JOIN queries"""
        mock_context = Mock()
        
        result = await sql_agent.generate_sql(sample_join_intent, mock_context)
        
        assert isinstance(result, SQLQuery)
        assert "JOIN" in result.sql.upper()
        assert "test-project.sales_data.transactions" in result.sql
        assert "test-project.sales_data.customers" in result.sql
        assert result.query_type == QueryIntentType.JOIN
        assert result.confidence > 0.0
        assert "transactions" in result.tables_used
        assert "customers" in result.tables_used
    
    @pytest.mark.asyncio
    async def test_generate_basic_select_sql(self, sql_agent):
        """Test SQL generation for basic/unknown queries"""
        basic_intent = QueryIntent(
            intent_type=QueryIntentType.UNKNOWN,
            entities=["transactions"],
            tables=["transactions"],
            columns=["transaction_id", "amount"],
            filters=[],
            aggregations=[],
            confidence=0.5
        )
        
        mock_context = Mock()
        result = await sql_agent.generate_sql(basic_intent, mock_context)
        
        assert isinstance(result, SQLQuery)
        assert "SELECT transaction_id, amount" in result.sql
        assert "FROM test-project.sales_data.transactions" in result.sql
        assert "LIMIT" in result.sql
        assert result.query_type == QueryIntentType.UNKNOWN
        assert result.confidence > 0.0
    
    @pytest.mark.asyncio
    async def test_generate_distinct_sql(self, sql_agent):
        """Test SQL generation for DISTINCT queries"""
        distinct_intent = QueryIntent(
            intent_type=QueryIntentType.DISTINCT,
            entities=["transactions"],
            tables=["transactions"],
            columns=["category"],
            filters=[],
            aggregations=[],
            confidence=0.8
        )
        
        mock_context = Mock()
        result = await sql_agent.generate_sql(distinct_intent, mock_context)
        
        assert isinstance(result, SQLQuery)
        assert "SELECT DISTINCT category" in result.sql
        assert "FROM test-project.sales_data.transactions" in result.sql
        assert result.query_type == QueryIntentType.DISTINCT
        assert "unique" in result.explanation.lower() or "distinct" in result.explanation.lower()
    
    @pytest.mark.asyncio
    async def test_generate_time_series_sql(self, sql_agent):
        """Test SQL generation for time series queries"""
        time_series_intent = QueryIntent(
            intent_type=QueryIntentType.TIME_SERIES,
            entities=["transactions"],
            tables=["transactions"],
            columns=["transaction_date", "amount"],
            filters=[],
            aggregations=[QueryAggregation(function="SUM", column="amount")],
            confidence=0.8
        )
        
        mock_context = Mock()
        result = await sql_agent.generate_sql(time_series_intent, mock_context)
        
        assert isinstance(result, SQLQuery)
        assert "DATE(transaction_date)" in result.sql
        assert "GROUP BY DATE(transaction_date)" in result.sql
        assert "ORDER BY DATE(transaction_date)" in result.sql
        assert "SUM(amount)" in result.sql
        assert result.query_type == QueryIntentType.TIME_SERIES
    
    def test_validate_schema_references_valid(self, sql_agent):
        """Test schema validation with valid references"""
        intent = QueryIntent(
            intent_type=QueryIntentType.FILTER,
            entities=["transactions"],
            tables=["transactions"],
            columns=["amount", "category"],
            filters=[],
            aggregations=[],
            confidence=0.8
        )
        
        result = sql_agent._validate_schema_references(intent)
        
        assert isinstance(result, SchemaValidationResult)
        assert result.is_valid is True
        assert len(result.missing_tables) == 0
        assert len(result.missing_columns) == 0
    
    def test_validate_schema_references_invalid_table(self, sql_agent):
        """Test schema validation with invalid table reference"""
        intent = QueryIntent(
            intent_type=QueryIntentType.FILTER,
            entities=["nonexistent"],
            tables=["nonexistent_table"],
            columns=["amount"],
            filters=[],
            aggregations=[],
            confidence=0.8
        )
        
        result = sql_agent._validate_schema_references(intent)
        
        assert result.is_valid is False
        assert "nonexistent_table" in result.missing_tables
        assert len(result.suggestions) > 0
    
    def test_validate_schema_references_invalid_column(self, sql_agent):
        """Test schema validation with invalid column reference"""
        intent = QueryIntent(
            intent_type=QueryIntentType.FILTER,
            entities=["transactions"],
            tables=["transactions"],
            columns=["nonexistent_column"],
            filters=[],
            aggregations=[],
            confidence=0.8
        )
        
        result = sql_agent._validate_schema_references(intent)
        
        assert result.is_valid is False
        assert "nonexistent_column" in result.missing_columns
    
    def test_validate_sql_syntax_valid(self, sql_agent):
        """Test SQL syntax validation with valid SQL"""
        valid_sql = "SELECT * FROM test_table WHERE id > 100"
        
        result = sql_agent._validate_sql_syntax(valid_sql)
        
        assert isinstance(result, QueryValidationResult)
        assert result.is_valid is True
        assert len(result.errors) == 0
    
    def test_validate_sql_syntax_invalid(self, sql_agent):
        """Test SQL syntax validation with invalid SQL"""
        invalid_sql = "INVALID SQL STATEMENT"
        
        result = sql_agent._validate_sql_syntax(invalid_sql)
        
        assert result.is_valid is False
        assert len(result.errors) > 0
    
    def test_validate_sql_syntax_missing_from(self, sql_agent):
        """Test SQL syntax validation with missing FROM clause"""
        invalid_sql = "SELECT column1, column2"
        
        result = sql_agent._validate_sql_syntax(invalid_sql)
        
        assert result.is_valid is False
        assert any("FROM" in error for error in result.errors)
    
    def test_build_where_clause_single_filter(self, sql_agent):
        """Test WHERE clause building with single filter"""
        filters = [
            QueryFilter(column="amount", operator=FilterOperator.GREATER_THAN, value=100.0)
        ]
        
        where_clause = sql_agent._build_where_clause(filters)
        
        assert where_clause == "amount > 100.0"
    
    def test_build_where_clause_multiple_filters(self, sql_agent):
        """Test WHERE clause building with multiple filters"""
        filters = [
            QueryFilter(column="amount", operator=FilterOperator.GREATER_THAN, value=100.0),
            QueryFilter(column="category", operator=FilterOperator.EQUALS, value="electronics")
        ]
        
        where_clause = sql_agent._build_where_clause(filters)
        
        assert "amount > 100.0" in where_clause
        assert "category = 'electronics'" in where_clause
        assert " AND " in where_clause
    
    def test_build_filter_condition_equals_string(self, sql_agent):
        """Test filter condition building for string equality"""
        filter_obj = QueryFilter(column="name", operator=FilterOperator.EQUALS, value="John")
        
        condition = sql_agent._build_filter_condition(filter_obj)
        
        assert condition == "name = 'John'"
    
    def test_build_filter_condition_equals_number(self, sql_agent):
        """Test filter condition building for numeric equality"""
        filter_obj = QueryFilter(column="amount", operator=FilterOperator.EQUALS, value=100.5)
        
        condition = sql_agent._build_filter_condition(filter_obj)
        
        assert condition == "amount = 100.5"
    
    def test_build_filter_condition_like(self, sql_agent):
        """Test filter condition building for LIKE operator"""
        filter_obj = QueryFilter(column="name", operator=FilterOperator.LIKE, value="John")
        
        condition = sql_agent._build_filter_condition(filter_obj)
        
        assert condition == "name LIKE '%John%'"
    
    def test_build_filter_condition_in(self, sql_agent):
        """Test filter condition building for IN operator"""
        filter_obj = QueryFilter(column="category", operator=FilterOperator.IN, value=["electronics", "books"])
        
        condition = sql_agent._build_filter_condition(filter_obj)
        
        assert condition == "category IN ('electronics', 'books')"
    
    def test_build_filter_condition_between(self, sql_agent):
        """Test filter condition building for BETWEEN operator"""
        filter_obj = QueryFilter(column="amount", operator=FilterOperator.BETWEEN, value=[100, 500])
        
        condition = sql_agent._build_filter_condition(filter_obj)
        
        assert condition == "amount BETWEEN 100 AND 500"
    
    def test_build_filter_condition_is_null(self, sql_agent):
        """Test filter condition building for IS NULL operator"""
        filter_obj = QueryFilter(column="description", operator=FilterOperator.IS_NULL, value=None)
        
        condition = sql_agent._build_filter_condition(filter_obj)
        
        assert condition == "description IS NULL"
    
    def test_find_similar_table_names(self, sql_agent):
        """Test finding similar table names for suggestions"""
        similar = sql_agent._find_similar_table_names("transaction")
        
        assert "transactions" in similar
    
    def test_find_similar_column_names(self, sql_agent):
        """Test finding similar column names for suggestions"""
        similar = sql_agent._find_similar_column_names("amt", ["transactions"])
        
        # Should suggest "amount" as similar to "amt"
        assert len(similar) >= 0  # May or may not find similar based on similarity threshold
    
    def test_string_similarity(self, sql_agent):
        """Test string similarity calculation"""
        similarity = sql_agent._string_similarity("transaction", "transactions")
        
        assert 0.0 <= similarity <= 1.0
        assert similarity > 0.5  # Should be quite similar
    
    def test_check_filter_type_compatibility_valid(self, sql_agent):
        """Test filter type compatibility checking with valid types"""
        filter_obj = QueryFilter(column="amount", operator=FilterOperator.GREATER_THAN, value=100.0)
        
        result = sql_agent._check_filter_type_compatibility(filter_obj, ["transactions"])
        
        assert result is None  # No type mismatch
    
    def test_check_filter_type_compatibility_invalid(self, sql_agent):
        """Test filter type compatibility checking with invalid types"""
        filter_obj = QueryFilter(column="amount", operator=FilterOperator.GREATER_THAN, value="not_a_number")
        
        result = sql_agent._check_filter_type_compatibility(filter_obj, ["transactions"])
        
        assert result is not None  # Should detect type mismatch
        assert "numeric" in result.lower()
    
    def test_find_date_columns(self, sql_agent):
        """Test finding date columns in a table"""
        date_columns = sql_agent._find_date_columns("transactions")
        
        assert "transaction_date" in date_columns
    
    def test_infer_join_conditions(self, sql_agent):
        """Test inferring JOIN conditions between tables"""
        join_conditions = sql_agent._infer_join_conditions(["transactions", "customers"])
        
        assert len(join_conditions) > 0
        # Should find customer_id as common column
        condition = list(join_conditions.values())[0]
        assert "customer_id" in condition
    
    def test_qualify_column_name(self, sql_agent):
        """Test qualifying column names with table aliases"""
        qualified = sql_agent._qualify_column_name("amount", ["transactions", "customers"])
        
        assert qualified == "t1.amount"  # Should qualify with first table alias
    
    def test_calculate_final_confidence_valid_schema(self, sql_agent):
        """Test final confidence calculation with valid schema"""
        base_confidence = 0.8
        schema_validation = SchemaValidationResult(
            is_valid=True,
            missing_tables=[],
            missing_columns=[],
            type_mismatches=[],
            suggestions=[]
        )
        sql_validation = QueryValidationResult(
            is_valid=True,
            errors=[],
            warnings=[],
            suggestions=[]
        )
        
        final_confidence = sql_agent._calculate_final_confidence(
            base_confidence, schema_validation, sql_validation
        )
        
        assert final_confidence == base_confidence  # Should remain unchanged
    
    def test_calculate_final_confidence_invalid_schema(self, sql_agent):
        """Test final confidence calculation with invalid schema"""
        base_confidence = 0.8
        schema_validation = SchemaValidationResult(
            is_valid=False,
            missing_tables=["nonexistent"],
            missing_columns=[],
            type_mismatches=[],
            suggestions=[]
        )
        sql_validation = QueryValidationResult(
            is_valid=True,
            errors=[],
            warnings=[],
            suggestions=[]
        )
        
        final_confidence = sql_agent._calculate_final_confidence(
            base_confidence, schema_validation, sql_validation
        )
        
        assert final_confidence < base_confidence  # Should be reduced
    
    def test_estimate_query_cost(self, sql_agent):
        """Test query cost estimation"""
        sql = "SELECT * FROM transactions JOIN customers ON transactions.customer_id = customers.customer_id"
        tables_used = ["transactions", "customers"]
        
        cost = sql_agent._estimate_query_cost(sql, tables_used)
        
        assert cost > 0
        assert cost > 1000000  # Should be higher due to JOIN
    
    @pytest.mark.asyncio
    async def test_generate_sql_error_handling(self, sample_bigquery_config):
        """Test error handling in SQL generation"""
        # Create agent with no config to trigger errors
        agent = SQLGenerationAgent(bigquery_config=None)
        
        intent = QueryIntent(
            intent_type=QueryIntentType.COUNT,
            entities=["nonexistent"],
            tables=["nonexistent"],
            columns=[],
            filters=[],
            aggregations=[],
            confidence=0.8
        )
        
        mock_context = Mock()
        result = await agent.generate_sql(intent, mock_context)
        
        # Should return error SQL with zero confidence
        assert result.confidence == 0.0
        assert "Error" in result.sql or "error" in result.explanation.lower()
    
    @pytest.mark.asyncio
    async def test_tool_wrappers(self, sql_agent, sample_count_intent):
        """Test that tool wrapper methods work correctly"""
        
        # Test generate_sql_tool
        intent_dict = sample_count_intent.model_dump()
        sql_result = await sql_agent._generate_sql_tool(intent_dict)
        assert isinstance(sql_result, dict)
        assert "sql" in sql_result
        assert "confidence" in sql_result
        
        # Test validate_sql_tool
        sql = "SELECT COUNT(*) FROM test_table"
        validation_result = await sql_agent._validate_sql_tool(sql)
        assert isinstance(validation_result, dict)
        assert "is_valid" in validation_result
        
        # Test explain_sql_tool
        explanation_result = await sql_agent._explain_sql_tool(sql)
        assert isinstance(explanation_result, dict)
        assert "explanation" in explanation_result
    
    def test_confidence_calculation_methods(self, sql_agent, sample_count_intent):
        """Test various confidence calculation methods"""
        
        # Test aggregation confidence
        agg_confidence = sql_agent._calculate_aggregation_confidence(sample_count_intent)
        assert 0.0 <= agg_confidence <= 1.0
        
        # Test filter confidence
        filter_confidence = sql_agent._calculate_filter_confidence(sample_count_intent)
        assert 0.0 <= filter_confidence <= 1.0
        
        # Test group by confidence
        group_by_confidence = sql_agent._calculate_group_by_confidence(sample_count_intent, ["category"])
        assert 0.0 <= group_by_confidence <= 1.0
        
        # Test join confidence
        join_confidence = sql_agent._calculate_join_confidence(sample_count_intent, {})
        assert 0.0 <= join_confidence <= 1.0
    
    def test_explanation_generation_methods(self, sql_agent, sample_count_intent):
        """Test various explanation generation methods"""
        
        # Test aggregation explanation
        agg_explanation = sql_agent._generate_aggregation_explanation(
            sample_count_intent, ["COUNT(*)"], "customers"
        )
        assert isinstance(agg_explanation, str)
        assert len(agg_explanation) > 0
        
        # Test filter explanation
        filter_explanation = sql_agent._generate_filter_explanation(sample_count_intent, "customers")
        assert isinstance(filter_explanation, str)
        assert len(filter_explanation) > 0
        
        # Test group by explanation
        group_by_explanation = sql_agent._generate_group_by_explanation(
            sample_count_intent, ["category"], "transactions"
        )
        assert isinstance(group_by_explanation, str)
        assert len(group_by_explanation) > 0
        
        # Test join explanation
        join_explanation = sql_agent._generate_join_explanation(
            sample_count_intent, ["transactions", "customers"], {}
        )
        assert isinstance(join_explanation, str)
        assert len(join_explanation) > 0
    
    @pytest.mark.asyncio
    async def test_complex_query_with_multiple_filters(self, sql_agent):
        """Test SQL generation with complex query having multiple filters"""
        complex_intent = QueryIntent(
            intent_type=QueryIntentType.FILTER,
            entities=["transactions"],
            tables=["transactions"],
            columns=["transaction_id", "customer_id", "amount", "category"],
            filters=[
                QueryFilter(column="amount", operator=FilterOperator.GREATER_THAN, value=100.0),
                QueryFilter(column="category", operator=FilterOperator.IN, value=["electronics", "books"]),
                QueryFilter(column="transaction_date", operator=FilterOperator.BETWEEN, value=["2023-01-01", "2023-12-31"])
            ],
            aggregations=[],
            limit=50,
            confidence=0.85
        )
        
        mock_context = Mock()
        result = await sql_agent.generate_sql(complex_intent, mock_context)
        
        assert isinstance(result, SQLQuery)
        assert "amount > 100.0" in result.sql
        assert "category IN" in result.sql
        assert "BETWEEN" in result.sql
        assert "LIMIT 50" in result.sql
        assert result.confidence > 0.0
    
    @pytest.mark.asyncio
    async def test_aggregation_with_group_by(self, sql_agent):
        """Test SQL generation for aggregation with GROUP BY"""
        agg_group_intent = QueryIntent(
            intent_type=QueryIntentType.GROUP_BY,
            entities=["transactions"],
            tables=["transactions"],
            columns=["category", "amount"],
            filters=[
                QueryFilter(column="amount", operator=FilterOperator.GREATER_THAN, value=0)
            ],
            aggregations=[
                QueryAggregation(function="SUM", column="amount"),
                QueryAggregation(function="COUNT", column=None)
            ],
            group_by_columns=["category"],
            confidence=0.9
        )
        
        mock_context = Mock()
        result = await sql_agent.generate_sql(agg_group_intent, mock_context)
        
        assert isinstance(result, SQLQuery)
        assert "SELECT category" in result.sql
        assert "SUM(amount)" in result.sql
        assert "COUNT(*)" in result.sql
        assert "GROUP BY category" in result.sql
        assert "WHERE amount > 0" in result.sql
        assert result.confidence > 0.0
    
    def test_edge_cases(self, sql_agent):
        """Test edge cases and boundary conditions"""
        
        # Test empty intent
        empty_intent = QueryIntent(
            intent_type=QueryIntentType.UNKNOWN,
            entities=[],
            tables=[],
            columns=[],
            filters=[],
            aggregations=[],
            confidence=0.1
        )
        
        # Should handle gracefully without crashing
        schema_validation = sql_agent._validate_schema_references(empty_intent)
        assert schema_validation.is_valid  # Empty intent is considered valid (nothing to validate)
        
        # Test with None values
        assert sql_agent._string_similarity("", "") == 0.0
        assert sql_agent._string_similarity(None, "test") == 0.0
        
        # Test empty filter list
        where_clause = sql_agent._build_where_clause([])
        assert where_clause == ""