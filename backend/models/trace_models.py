"""
Data models for agent tracing and execution tracking
"""
from datetime import datetime
from typing import List, Optional, Dict, Any, Union
from pydantic import BaseModel, Field, field_validator, model_validator
from enum import Enum
import uuid


class AgentType(str, Enum):
    """Types of agents in the system"""
    ROOT_NL2SQL = "root_nl2sql"
    NL_UNDERSTANDING = "nl_understanding"
    SQL_GENERATION = "sql_generation"
    QUERY_EXECUTION = "query_execution"
    CHART_RECOMMENDATION = "chart_recommendation"
    TRACE_COLLECTION = "trace_collection"


class StepType(str, Enum):
    """Types of agent steps"""
    INPUT_PROCESSING = "input_processing"
    INTENT_EXTRACTION = "intent_extraction"
    SQL_GENERATION = "sql_generation"
    SQL_VALIDATION = "sql_validation"
    QUERY_EXECUTION = "query_execution"
    RESULT_PROCESSING = "result_processing"
    CHART_ANALYSIS = "chart_analysis"
    CHART_RECOMMENDATION = "chart_recommendation"
    ERROR_HANDLING = "error_handling"
    ORCHESTRATION = "orchestration"


class StepStatus(str, Enum):
    """Status of agent step execution"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"
    CANCELLED = "cancelled"


class AgentStep(BaseModel):
    """Individual step in agent execution"""
    step_id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="Unique step identifier")
    agent_name: str = Field(..., description="Name of the agent executing this step")
    agent_type: AgentType = Field(..., description="Type of agent")
    step_type: StepType = Field(..., description="Type of step being executed")
    status: StepStatus = Field(default=StepStatus.PENDING, description="Current status of the step")
    start_time: datetime = Field(default_factory=datetime.utcnow, description="Step start time")
    end_time: Optional[datetime] = Field(None, description="Step completion time")
    execution_time: Optional[float] = Field(None, description="Execution time in seconds")
    input_data: Dict[str, Any] = Field(default_factory=dict, description="Input data for this step")
    output_data: Dict[str, Any] = Field(default_factory=dict, description="Output data from this step")
    reasoning: str = Field(default="", description="Explanation of the step's logic and decisions")
    confidence: Optional[float] = Field(None, description="Confidence score for this step", ge=0.0, le=1.0)
    error_message: Optional[str] = Field(None, description="Error message if step failed")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")
    parent_step_id: Optional[str] = Field(None, description="ID of parent step if this is a sub-step")
    
    @field_validator('agent_name')
    @classmethod
    def validate_agent_name(cls, v):
        if not v or not v.strip():
            raise ValueError("Agent name cannot be empty")
        return v.strip()
    
    @field_validator('execution_time')
    @classmethod
    def validate_execution_time(cls, v):
        if v is not None and v < 0:
            raise ValueError("Execution time cannot be negative")
        return v
    
    @model_validator(mode='after')
    def calculate_execution_time(self):
        # Calculate execution time if end_time is set and execution_time is None
        if self.start_time and self.end_time and self.execution_time is None:
            self.execution_time = (self.end_time - self.start_time).total_seconds()
        return self
    
    def mark_completed(self, output_data: Dict[str, Any] = None, reasoning: str = ""):
        """Mark step as completed with optional output data"""
        self.status = StepStatus.COMPLETED
        self.end_time = datetime.utcnow()
        self.execution_time = (self.end_time - self.start_time).total_seconds()
        if output_data:
            self.output_data.update(output_data)
        if reasoning:
            self.reasoning = reasoning
    
    def mark_failed(self, error_message: str, reasoning: str = ""):
        """Mark step as failed with error message"""
        self.status = StepStatus.FAILED
        self.end_time = datetime.utcnow()
        self.execution_time = (self.end_time - self.start_time).total_seconds()
        self.error_message = error_message
        if reasoning:
            self.reasoning = reasoning


class AgentTrace(BaseModel):
    """Complete trace of agent execution for a query"""
    trace_id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="Unique trace identifier")
    query_id: str = Field(..., description="Associated query identifier")
    user_id: str = Field(..., description="User who initiated the query")
    session_id: Optional[str] = Field(None, description="Session identifier")
    start_time: datetime = Field(default_factory=datetime.utcnow, description="Trace start time")
    end_time: Optional[datetime] = Field(None, description="Trace completion time")
    total_execution_time: Optional[float] = Field(None, description="Total execution time in seconds")
    status: StepStatus = Field(default=StepStatus.PENDING, description="Overall trace status")
    steps: List[AgentStep] = Field(default_factory=list, description="List of agent steps")
    root_agent: str = Field(default="root_nl2sql", description="Name of the root orchestrating agent")
    query_text: str = Field(..., description="Original natural language query")
    final_result: Optional[Dict[str, Any]] = Field(None, description="Final query result")
    error_summary: Optional[str] = Field(None, description="Summary of any errors encountered")
    performance_metrics: Dict[str, Any] = Field(default_factory=dict, description="Performance metrics")
    
    @field_validator('query_text')
    @classmethod
    def validate_query_text(cls, v):
        if not v or not v.strip():
            raise ValueError("Query text cannot be empty")
        return v.strip()
    
    def add_step(self, step: AgentStep) -> None:
        """Add a step to the trace"""
        self.steps.append(step)
    
    def get_steps_by_agent(self, agent_type: AgentType) -> List[AgentStep]:
        """Get all steps for a specific agent type"""
        return [step for step in self.steps if step.agent_type == agent_type]
    
    def get_failed_steps(self) -> List[AgentStep]:
        """Get all failed steps"""
        return [step for step in self.steps if step.status == StepStatus.FAILED]
    
    def mark_completed(self, final_result: Dict[str, Any] = None):
        """Mark trace as completed"""
        self.status = StepStatus.COMPLETED
        self.end_time = datetime.utcnow()
        self.total_execution_time = (self.end_time - self.start_time).total_seconds()
        if final_result:
            self.final_result = final_result
        
        # Calculate performance metrics
        self.performance_metrics = self._calculate_performance_metrics()
    
    def mark_failed(self, error_summary: str):
        """Mark trace as failed"""
        self.status = StepStatus.FAILED
        self.end_time = datetime.utcnow()
        self.total_execution_time = (self.end_time - self.start_time).total_seconds()
        self.error_summary = error_summary
        self.performance_metrics = self._calculate_performance_metrics()
    
    def _calculate_performance_metrics(self) -> Dict[str, Any]:
        """Calculate performance metrics for the trace"""
        metrics = {
            "total_steps": len(self.steps),
            "successful_steps": len([s for s in self.steps if s.status == StepStatus.COMPLETED]),
            "failed_steps": len([s for s in self.steps if s.status == StepStatus.FAILED]),
            "average_step_time": 0.0,
            "slowest_step": None,
            "agent_breakdown": {}
        }
        
        if self.steps:
            # Calculate average step time
            completed_steps = [s for s in self.steps if s.execution_time is not None]
            if completed_steps:
                metrics["average_step_time"] = sum(s.execution_time for s in completed_steps) / len(completed_steps)
                
                # Find slowest step
                slowest = max(completed_steps, key=lambda s: s.execution_time)
                metrics["slowest_step"] = {
                    "step_id": slowest.step_id,
                    "agent_type": slowest.agent_type,
                    "step_type": slowest.step_type,
                    "execution_time": slowest.execution_time
                }
            
            # Agent breakdown
            for step in self.steps:
                agent_type = step.agent_type
                if agent_type not in metrics["agent_breakdown"]:
                    metrics["agent_breakdown"][agent_type] = {
                        "step_count": 0,
                        "total_time": 0.0,
                        "success_rate": 0.0
                    }
                
                metrics["agent_breakdown"][agent_type]["step_count"] += 1
                if step.execution_time:
                    metrics["agent_breakdown"][agent_type]["total_time"] += step.execution_time
            
            # Calculate success rates
            for agent_type, breakdown in metrics["agent_breakdown"].items():
                agent_steps = [s for s in self.steps if s.agent_type == agent_type]
                successful = len([s for s in agent_steps if s.status == StepStatus.COMPLETED])
                breakdown["success_rate"] = successful / len(agent_steps) if agent_steps else 0.0
        
        return metrics


class TraceQuery(BaseModel):
    """Query parameters for retrieving traces"""
    user_id: Optional[str] = Field(None, description="Filter by user ID")
    session_id: Optional[str] = Field(None, description="Filter by session ID")
    agent_type: Optional[AgentType] = Field(None, description="Filter by agent type")
    status: Optional[StepStatus] = Field(None, description="Filter by status")
    start_date: Optional[datetime] = Field(None, description="Filter traces after this date")
    end_date: Optional[datetime] = Field(None, description="Filter traces before this date")
    limit: int = Field(default=100, description="Maximum number of traces to return", ge=1, le=1000)
    offset: int = Field(default=0, description="Number of traces to skip", ge=0)
    include_steps: bool = Field(default=True, description="Whether to include step details")
    
    @model_validator(mode='after')
    def validate_date_range(self):
        if self.start_date and self.end_date and self.end_date <= self.start_date:
            raise ValueError("End date must be after start date")
        return self


class TraceStatistics(BaseModel):
    """Statistics about trace execution"""
    total_traces: int = Field(..., description="Total number of traces", ge=0)
    successful_traces: int = Field(..., description="Number of successful traces", ge=0)
    failed_traces: int = Field(..., description="Number of failed traces", ge=0)
    average_execution_time: float = Field(..., description="Average execution time in seconds", ge=0.0)
    success_rate: float = Field(..., description="Success rate as percentage", ge=0.0, le=100.0)
    most_common_errors: List[Dict[str, Any]] = Field(default_factory=list, description="Most common error types")
    agent_performance: Dict[str, Dict[str, Any]] = Field(default_factory=dict, description="Performance by agent type")
    time_period: Dict[str, datetime] = Field(..., description="Time period for these statistics")
    
    @model_validator(mode='after')
    def validate_trace_counts(self):
        if self.successful_traces > self.total_traces:
            raise ValueError("Individual trace counts cannot exceed total")
        if self.failed_traces > self.total_traces:
            raise ValueError("Individual trace counts cannot exceed total")
        return self


class TraceExportOptions(BaseModel):
    """Options for exporting trace data"""
    format: str = Field(..., description="Export format (json, csv, xlsx)")
    include_steps: bool = Field(default=True, description="Whether to include step details")
    include_performance_metrics: bool = Field(default=True, description="Whether to include performance metrics")
    date_format: str = Field(default="%Y-%m-%d %H:%M:%S", description="Date format for export")
    flatten_json: bool = Field(default=False, description="Whether to flatten nested JSON structures")
    
    @field_validator('format')
    @classmethod
    def validate_format(cls, v):
        valid_formats = ["json", "csv", "xlsx"]
        if v.lower() not in valid_formats:
            raise ValueError(f"Format must be one of {valid_formats}")
        return v.lower()