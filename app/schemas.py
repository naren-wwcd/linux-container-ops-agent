from typing import Literal
from pydantic import Field, BaseModel


class DiagnoseRequest(BaseModel):
    query: str = Field(
        ...,
        min_length=3,
        description="The user's symptom or operational issue to diagnose",
    )
    environment: str = Field(
        default="production",
        description="Target environment name such as production or staging",
    )


class ToolExecutionTrace(BaseModel):
    step: int = Field(..., description="1-based step number in the agent loop")
    tool_name: str = Field(..., description="Name of the diagnostic tool executed")
    arguments: dict = Field(
        default_factory=dict, description="Arguments passed to the tool"
    )
    output_preview: str = Field(..., description="Truncated preview of the tool output")


class DiagnoseResponse(BaseModel):
    status: Literal["resolved", "inconclusive", "error"] = Field(..., description="Diagnosis outcome: 'resolved' when the root cause is confirmed, 'inconclusive' if evidence is insufficient, or 'error' if a runtime or tool failure occurred.")
    severity: Literal["low", "medium", "high", "critical"] = Field(..., description="Operational severity level of the incident ('low', 'medium', 'high', or 'critical') based on service impact.")
    root_cause: str = Field(..., description="Concise, evidence-backed explanation of the underlying cause of the issue.")
    evidence: list[str] = Field(..., description="List of concrete facts, log lines, exit codes, or resource metrics observed from the diagnostic tools.")
    recommended_actions: list[str] = Field(..., description="List of actionable remediation steps or commands for an SRE to resolve or mitigate the issue.")
    trace: list[ToolExecutionTrace] = Field(default_factory=list, description="Ordered execution history of diagnostic tools called during the investigation.")

class LLMDiagnosisOutput(BaseModel):
    status: Literal["resolved", "inconclusive", "error"] = Field(
        ...,
        description="Diagnosis outcome: 'resolved' when the root cause is confirmed, 'inconclusive' if evidence is insufficient, or 'error' if a runtime or tool failure occurred.",
    )
    severity: Literal["low", "medium", "high", "critical"] = Field(
        ...,
        description="Operational severity level of the incident ('low', 'medium', 'high', or 'critical') based on service impact.",
    )
    root_cause: str = Field(
        ...,
        description="Concise, evidence-backed explanation of the underlying cause of the issue.",
    )
    evidence: list[str] = Field(
        ...,
        description="List of concrete facts, log lines, exit codes, or resource metrics observed from the diagnostic tools.",
    )
    recommended_actions: list[str] = Field(
        ...,
        description="List of actionable remediation steps or commands for an SRE to resolve or mitigate the issue.",
    )
