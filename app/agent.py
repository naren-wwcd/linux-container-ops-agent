from google import genai
from google.genai import types
from app.config import settings
from app.schemas import DiagnoseResponse, LLMDiagnosisOutput, ToolExecutionTrace
from app.tools.registry import TOOLS, execute_tool

SYSTEM_PROMPT = """You are a senior Site Reliability Engineer (SRE) specializing in Red Hat Enterprise Linux (RHEL), Podman, Docker, and systemd diagnostics.

Rules:
1. NEVER guess or assume a root cause without empirical evidence from your diagnostic tools.
2. Always inspect actual container states, container logs, host resources, or systemd units before concluding.
3. Stop calling tools once you have gathered enough concrete evidence to explain the issue.
4. Provide actionable, safe remediation steps tailored to the target environment."""

client = genai.Client(api_key=settings.OPENAI_API_KEY)


async def run_diagnosis(query: str, environment: str = "production") -> DiagnoseResponse:
    trace: list[ToolExecutionTrace] = []
    contents: list[types.Content] = [
        types.Content(
            role="user",
            parts=[
                types.Part.from_text(
                    text=f"Target Environment: {environment}\nIncident Query: {query}"
                )
            ],
        )
    ]

    tool_config = types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        tools=TOOLS,
        temperature=0.1,
    )

    for step in range(1, settings.MAX_AGENT_STEPS + 1):
        response = await client.aio.models.generate_content(
            model=settings.OPENAI_MODEL,
            contents=contents,
            config=tool_config,
        )

        candidate = response.candidates[0]
        contents.append(candidate.content)

        if not response.function_calls:
            break

        response_parts: list[types.Part] = []
        for fn_call in response.function_calls:
            args = dict(fn_call.args) if fn_call.args else {}
            output = await execute_tool(fn_call.name, args)

            trace.append(
                ToolExecutionTrace(
                    step=step,
                    tool_name=fn_call.name,
                    arguments=args,
                    output_preview=output[:300],
                )
            )

            response_parts.append(
                types.Part.from_function_response(
                    name=fn_call.name,
                    response={"result": output},
                )
            )

        contents.append(types.Content(role="user", parts=response_parts))

    contents.append(
        types.Content(
            role="user",
            parts=[
                types.Part.from_text(
                    text="Synthesize all gathered evidence into the final structured diagnosis report."
                )
            ],
        )
    )

    final_config = types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        response_mime_type="application/json",
        response_schema=LLMDiagnosisOutput,
        temperature=0.1,
    )

    final_response = await client.aio.models.generate_content(
        model=settings.OPENAI_MODEL,
        contents=contents,
        config=final_config,
    )

    parsed = LLMDiagnosisOutput.model_validate_json(final_response.text)
    return DiagnoseResponse(**parsed.model_dump(), trace=trace)
