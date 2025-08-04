"""
Unit tests for trace data models
"""
import pytest
from datetime import datetime, timedelta
from pydantic import ValidationError

from models.trace_models import (
    AgentType, StepType, StepStatus, AgentStep, AgentTrace,
    TraceQuery, TraceStatistics, TraceExportOptions
)


class TestAgentStep:
    """Test AgentStep model"""
    
    def test_valid_step_creation(self):
        """Test creating valid agent step"""
        step = AgentStep(
            agent_name="NL Understanding Agent",
            agent_type=AgentType.NL_UNDERSTANDING,
            step_type=StepType.INTENT_EXTRACTION,
            input_data={"query": "Show me sales by region"},
            reasoning="Extracting intent from natural language query"
        )
        assert step.agent_name == "NL Understanding Agent"
        assert step.agent_type == AgentType.NL_UNDERSTANDING
        assert step.step_type == StepType.INTENT_EXTRACTION
        assert step.status == StepStatus.PENDING
        assert isinstance(step.start_time, datetime)
        assert step.step_id is not None
    
    def test_empty_agent_name_validation(self):
        """Test that empty agent name is rejected"""
        with pytest.raises(ValidationError, match="Agent name cannot be empty"):
            AgentStep(
                agent_name="",
                agent_type=AgentType.SQL_GENERATION,
                step_type=StepType.SQL_GENERATION
            )
        
        with pytest.raises(ValidationError, match="Agent name cannot be empty"):
            AgentStep(
                agent_name="   ",
                agent_type=AgentType.SQL_GENERATION,
                step_type=StepType.SQL_GENERATION
            )
    
    def test_agent_name_trimming(self):
        """Test that agent name is trimmed"""
        step = AgentStep(
            agent_name="  Test Agent  ",
            agent_type=AgentType.ROOT_NL2SQL,
            step_type=StepType.ORCHESTRATION
        )
        assert step.agent_name == "Test Agent"
    
    def test_execution_time_validation(self):
        """Test execution time validation"""
        # Valid execution time
        step = AgentStep(
            agent_name="Test Agent",
            agent_type=AgentType.QUERY_EXECUTION,
            step_type=StepType.QUERY_EXECUTION,
            execution_time=1.5
        )
        assert step.execution_time == 1.5
        
        # Negative execution time should fail
        with pytest.raises(ValidationError, match="Execution time cannot be negative"):
            AgentStep(
                agent_name="Test Agent",
                agent_type=AgentType.QUERY_EXECUTION,
                step_type=StepType.QUERY_EXECUTION,
                execution_time=-0.1
            )
    
    def test_execution_time_calculation(self):
        """Test automatic execution time calculation"""
        start_time = datetime.utcnow()
        end_time = start_time + timedelta(seconds=2.5)
        
        step = AgentStep(
            agent_name="Test Agent",
            agent_type=AgentType.SQL_GENERATION,
            step_type=StepType.SQL_GENERATION,
            start_time=start_time,
            end_time=end_time
        )
        
        # Should calculate execution time automatically
        assert abs(step.execution_time - 2.5) < 0.1
    
    def test_mark_completed_method(self):
        """Test mark_completed method"""
        step = AgentStep(
            agent_name="Test Agent",
            agent_type=AgentType.NL_UNDERSTANDING,
            step_type=StepType.INTENT_EXTRACTION
        )
        
        output_data = {"intent": "aggregation", "confidence": 0.9}
        reasoning = "Successfully extracted intent"
        
        step.mark_completed(output_data, reasoning)
        
        assert step.status == StepStatus.COMPLETED
        assert step.end_time is not None
        assert step.execution_time is not None
        assert step.output_data == output_data
        assert step.reasoning == reasoning
    
    def test_mark_failed_method(self):
        """Test mark_failed method"""
        step = AgentStep(
            agent_name="Test Agent",
            agent_type=AgentType.SQL_GENERATION,
            step_type=StepType.SQL_GENERATION
        )
        
        error_message = "Failed to generate SQL"
        reasoning = "Invalid table reference"
        
        step.mark_failed(error_message, reasoning)
        
        assert step.status == StepStatus.FAILED
        assert step.end_time is not None
        assert step.execution_time is not None
        assert step.error_message == error_message
        assert step.reasoning == reasoning


class TestAgentTrace:
    """Test AgentTrace model"""
    
    def test_valid_trace_creation(self):
        """Test creating valid agent trace"""
        trace = AgentTrace(
            query_id="query_123",
            user_id="user_456",
            query_text="Show me sales by region"
        )
        assert trace.query_id == "query_123"
        assert trace.user_id == "user_456"
        assert trace.query_text == "Show me sales by region"
        assert trace.status == StepStatus.PENDING
        assert trace.steps == []
        assert isinstance(trace.start_time, datetime)
        assert trace.trace_id is not None
    
    def test_empty_query_text_validation(self):
        """Test that empty query text is rejected"""
        with pytest.raises(ValidationError, match="Query text cannot be empty"):
            AgentTrace(
                query_id="query_123",
                user_id="user_456",
                query_text=""
            )
        
        with pytest.raises(ValidationError, match="Query text cannot be empty"):
            AgentTrace(
                query_id="query_123",
                user_id="user_456",
                query_text="   "
            )
    
    def test_query_text_trimming(self):
        """Test that query text is trimmed"""
        trace = AgentTrace(
            query_id="query_123",
            user_id="user_456",
            query_text="  Show me sales  "
        )
        assert trace.query_text == "Show me sales"
    
    def test_add_step_method(self):
        """Test add_step method"""
        trace = AgentTrace(
            query_id="query_123",
            user_id="user_456",
            query_text="Test query"
        )
        
        step = AgentStep(
            agent_name="Test Agent",
            agent_type=AgentType.NL_UNDERSTANDING,
            step_type=StepType.INTENT_EXTRACTION
        )
        
        trace.add_step(step)
        
        assert len(trace.steps) == 1
        assert trace.steps[0] == step
    
    def test_get_steps_by_agent_method(self):
        """Test get_steps_by_agent method"""
        trace = AgentTrace(
            query_id="query_123",
            user_id="user_456",
            query_text="Test query"
        )
        
        # Add steps from different agents
        nl_step = AgentStep(
            agent_name="NL Agent",
            agent_type=AgentType.NL_UNDERSTANDING,
            step_type=StepType.INTENT_EXTRACTION
        )
        sql_step = AgentStep(
            agent_name="SQL Agent",
            agent_type=AgentType.SQL_GENERATION,
            step_type=StepType.SQL_GENERATION
        )
        
        trace.add_step(nl_step)
        trace.add_step(sql_step)
        
        nl_steps = trace.get_steps_by_agent(AgentType.NL_UNDERSTANDING)
        sql_steps = trace.get_steps_by_agent(AgentType.SQL_GENERATION)
        
        assert len(nl_steps) == 1
        assert len(sql_steps) == 1
        assert nl_steps[0] == nl_step
        assert sql_steps[0] == sql_step
    
    def test_get_failed_steps_method(self):
        """Test get_failed_steps method"""
        trace = AgentTrace(
            query_id="query_123",
            user_id="user_456",
            query_text="Test query"
        )
        
        # Add successful and failed steps
        success_step = AgentStep(
            agent_name="Success Agent",
            agent_type=AgentType.NL_UNDERSTANDING,
            step_type=StepType.INTENT_EXTRACTION,
            status=StepStatus.COMPLETED
        )
        failed_step = AgentStep(
            agent_name="Failed Agent",
            agent_type=AgentType.SQL_GENERATION,
            step_type=StepType.SQL_GENERATION,
            status=StepStatus.FAILED
        )
        
        trace.add_step(success_step)
        trace.add_step(failed_step)
        
        failed_steps = trace.get_failed_steps()
        
        assert len(failed_steps) == 1
        assert failed_steps[0] == failed_step
    
    def test_mark_completed_method(self):
        """Test mark_completed method"""
        trace = AgentTrace(
            query_id="query_123",
            user_id="user_456",
            query_text="Test query"
        )
        
        # Add some steps
        step = AgentStep(
            agent_name="Test Agent",
            agent_type=AgentType.NL_UNDERSTANDING,
            step_type=StepType.INTENT_EXTRACTION,
            execution_time=1.0
        )
        trace.add_step(step)
        
        final_result = {"data": [{"id": 1}], "row_count": 1}
        trace.mark_completed(final_result)
        
        assert trace.status == StepStatus.COMPLETED
        assert trace.end_time is not None
        assert trace.total_execution_time is not None
        assert trace.final_result == final_result
        assert trace.performance_metrics is not None
    
    def test_mark_failed_method(self):
        """Test mark_failed method"""
        trace = AgentTrace(
            query_id="query_123",
            user_id="user_456",
            query_text="Test query"
        )
        
        error_summary = "SQL generation failed"
        trace.mark_failed(error_summary)
        
        assert trace.status == StepStatus.FAILED
        assert trace.end_time is not None
        assert trace.total_execution_time is not None
        assert trace.error_summary == error_summary
    
    def test_performance_metrics_calculation(self):
        """Test performance metrics calculation"""
        trace = AgentTrace(
            query_id="query_123",
            user_id="user_456",
            query_text="Test query"
        )
        
        # Add steps with different execution times
        fast_step = AgentStep(
            agent_name="Fast Agent",
            agent_type=AgentType.NL_UNDERSTANDING,
            step_type=StepType.INTENT_EXTRACTION,
            status=StepStatus.COMPLETED,
            execution_time=0.5
        )
        slow_step = AgentStep(
            agent_name="Slow Agent",
            agent_type=AgentType.SQL_GENERATION,
            step_type=StepType.SQL_GENERATION,
            status=StepStatus.COMPLETED,
            execution_time=2.0
        )
        failed_step = AgentStep(
            agent_name="Failed Agent",
            agent_type=AgentType.QUERY_EXECUTION,
            step_type=StepType.QUERY_EXECUTION,
            status=StepStatus.FAILED,
            execution_time=0.1
        )
        
        trace.add_step(fast_step)
        trace.add_step(slow_step)
        trace.add_step(failed_step)
        
        trace.mark_completed()
        
        metrics = trace.performance_metrics
        assert metrics["total_steps"] == 3
        assert metrics["successful_steps"] == 2
        assert metrics["failed_steps"] == 1
        assert abs(metrics["average_step_time"] - (0.5 + 2.0 + 0.1) / 3) < 0.01
        assert metrics["slowest_step"]["execution_time"] == 2.0
        assert AgentType.NL_UNDERSTANDING in metrics["agent_breakdown"]
        assert AgentType.SQL_GENERATION in metrics["agent_breakdown"]


class TestTraceQuery:
    """Test TraceQuery model"""
    
    def test_valid_query_creation(self):
        """Test creating valid trace query"""
        query = TraceQuery(
            user_id="user_123",
            agent_type=AgentType.SQL_GENERATION,
            status=StepStatus.COMPLETED,
            limit=50
        )
        assert query.user_id == "user_123"
        assert query.agent_type == AgentType.SQL_GENERATION
        assert query.status == StepStatus.COMPLETED
        assert query.limit == 50
        assert query.offset == 0
        assert query.include_steps is True
    
    def test_date_range_validation(self):
        """Test date range validation"""
        start_date = datetime.utcnow()
        end_date = start_date + timedelta(days=1)
        
        # Valid date range
        query = TraceQuery(
            start_date=start_date,
            end_date=end_date
        )
        assert query.start_date == start_date
        assert query.end_date == end_date
        
        # Invalid date range (end before start)
        with pytest.raises(ValidationError, match="End date must be after start date"):
            TraceQuery(
                start_date=end_date,
                end_date=start_date
            )
    
    def test_limit_validation(self):
        """Test limit validation"""
        # Valid limit
        query = TraceQuery(limit=500)
        assert query.limit == 500
        
        # Too low
        with pytest.raises(ValidationError):
            TraceQuery(limit=0)
        
        # Too high
        with pytest.raises(ValidationError):
            TraceQuery(limit=1001)
    
    def test_offset_validation(self):
        """Test offset validation"""
        # Valid offset
        query = TraceQuery(offset=100)
        assert query.offset == 100
        
        # Negative offset
        with pytest.raises(ValidationError):
            TraceQuery(offset=-1)


class TestTraceStatistics:
    """Test TraceStatistics model"""
    
    def test_valid_statistics_creation(self):
        """Test creating valid trace statistics"""
        time_period = {
            "start": datetime.utcnow() - timedelta(days=7),
            "end": datetime.utcnow()
        }
        
        stats = TraceStatistics(
            total_traces=100,
            successful_traces=85,
            failed_traces=15,
            average_execution_time=2.5,
            success_rate=85.0,
            time_period=time_period
        )
        assert stats.total_traces == 100
        assert stats.successful_traces == 85
        assert stats.failed_traces == 15
        assert stats.success_rate == 85.0
    
    def test_trace_count_validation(self):
        """Test trace count validation"""
        time_period = {"start": datetime.utcnow(), "end": datetime.utcnow()}
        
        # Valid counts
        stats = TraceStatistics(
            total_traces=100,
            successful_traces=80,
            failed_traces=20,
            average_execution_time=1.0,
            success_rate=80.0,
            time_period=time_period
        )
        assert stats.successful_traces == 80
        assert stats.failed_traces == 20
        
        # Invalid counts (exceed total)
        with pytest.raises(ValidationError, match="Individual trace counts cannot exceed total"):
            TraceStatistics(
                total_traces=100,
                successful_traces=150,  # Exceeds total
                failed_traces=20,
                average_execution_time=1.0,
                success_rate=80.0,
                time_period=time_period
            )
    
    def test_negative_values_validation(self):
        """Test that negative values are rejected"""
        time_period = {"start": datetime.utcnow(), "end": datetime.utcnow()}
        
        # Negative total traces
        with pytest.raises(ValidationError):
            TraceStatistics(
                total_traces=-1,
                successful_traces=0,
                failed_traces=0,
                average_execution_time=1.0,
                success_rate=0.0,
                time_period=time_period
            )
        
        # Negative execution time
        with pytest.raises(ValidationError):
            TraceStatistics(
                total_traces=100,
                successful_traces=80,
                failed_traces=20,
                average_execution_time=-1.0,
                success_rate=80.0,
                time_period=time_period
            )
    
    def test_success_rate_validation(self):
        """Test success rate validation"""
        time_period = {"start": datetime.utcnow(), "end": datetime.utcnow()}
        
        # Valid success rate
        stats = TraceStatistics(
            total_traces=100,
            successful_traces=75,
            failed_traces=25,
            average_execution_time=1.0,
            success_rate=75.0,
            time_period=time_period
        )
        assert stats.success_rate == 75.0
        
        # Invalid success rate (too high)
        with pytest.raises(ValidationError):
            TraceStatistics(
                total_traces=100,
                successful_traces=80,
                failed_traces=20,
                average_execution_time=1.0,
                success_rate=150.0,  # Over 100%
                time_period=time_period
            )


class TestTraceExportOptions:
    """Test TraceExportOptions model"""
    
    def test_valid_export_options_creation(self):
        """Test creating valid export options"""
        options = TraceExportOptions(
            format="json",
            include_steps=True,
            include_performance_metrics=True,
            date_format="%Y-%m-%d",
            flatten_json=False
        )
        assert options.format == "json"
        assert options.include_steps is True
        assert options.date_format == "%Y-%m-%d"
        assert options.flatten_json is False
    
    def test_format_validation(self):
        """Test format validation"""
        # Valid format
        options = TraceExportOptions(format="CSV")
        assert options.format == "csv"  # Should be lowercase
        
        # Invalid format
        with pytest.raises(ValidationError, match="Format must be one of"):
            TraceExportOptions(format="invalid")
    
    def test_default_values(self):
        """Test default values"""
        options = TraceExportOptions(format="xlsx")
        assert options.include_steps is True
        assert options.include_performance_metrics is True
        assert options.date_format == "%Y-%m-%d %H:%M:%S"
        assert options.flatten_json is False