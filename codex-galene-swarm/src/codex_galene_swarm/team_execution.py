import hashlib
from typing import Any, Dict, List

from .models import TaskContract, ProviderResult
from .team_task import BoardTask
from .providers import normalize_candidate, _WHOLE_CODE_FENCE
from .jev import UngatedEvaluator


def _safe_error_type(exc: Exception) -> str:
    return type(exc).__name__


def _provider_metadata(provider_result: ProviderResult) -> Dict[str, Any]:
    data = provider_result.to_dict()
    if isinstance(data, dict):
        data.pop("content", None)
        data.pop("draft", None)
    else:
        data = {"raw": str(data)}
    return data


def _validate_content(content: Any) -> str:
    """
    Fail-closed guard: require content to be a nonblank str.
    Raises ValueError on missing attribute, None, non-str, empty, or whitespace-only value.
    No fallback to str(result).
    Additionally rejects whole code fences that contain only whitespace/empty code.
    """
    if not isinstance(content, str):
        raise ValueError("Provider result content must be a nonblank string")
    if not content.strip():
        raise ValueError("Provider result content must be a nonblank string")

    match = _WHOLE_CODE_FENCE.fullmatch(content.strip())
    if match is not None and match.group(1).strip() == "":
        raise ValueError("Whole code fence must contain non-empty code")

    return content


def run_agent_task(
    goal: str,
    agent: Any,
    task: BoardTask,
    history: List[Dict[str, Any]],
    handoffs: List[Dict[str, Any]],
    provider: Any,
    evaluator: Any,
    require_jev: bool,
    jev_reviews: int,
) -> Dict[str, Any]:
    if isinstance(jev_reviews, bool) or not isinstance(jev_reviews, int) or jev_reviews < 0 or jev_reviews > 3:
        raise ValueError("jev_reviews must be an integer between 0 and 3")
    if (require_jev or jev_reviews > 0) and evaluator is None:
        raise ValueError("evaluator is required when final gate or reviews are requested")

    diagnostics = 0 < len(task.acceptance_checks) <= 8
    contract = TaskContract(
        task_id=task.task_id,
        role=agent.title,
        objective=task.objective,
        allowed_files=task.allowed_files,
        acceptance_checks=task.acceptance_checks,
        context=task.context,
        output_kind=task.output_kind,
        max_tokens=task.max_tokens,
        jev_check_diagnostics=diagnostics,
        normalize_code_fences=(task.output_kind == "code"),
    )

    candidate: str | None = None
    sha256_hex: str | None = None
    provider_list: List[Dict[str, Any]] = []
    jev_reviews_log: List[Dict[str, Any]] = []
    jev_final: Dict[str, Any] | None = None
    status = "failed"
    error_message: str | None = None

    try:
        # Always generate initial candidate first
        result = provider.generate(
            agent=agent,
            task=contract,
            history=history,
            handoffs=handoffs,
            draft=None,
            jev_feedback=None,
        )
        raw_content = getattr(result, "content", None)
        validated_content = _validate_content(raw_content)
        normalized_candidate, marker = normalize_candidate(contract, validated_content)
        if not isinstance(normalized_candidate, str) or not normalized_candidate.strip():
            raise ValueError("Normalized candidate must be a nonblank string")
        candidate = normalized_candidate

        provider_meta = _provider_metadata(result)
        provider_meta["iteration"] = 0
        provider_meta["marker"] = marker
        provider_list.append(provider_meta)

        for i in range(jev_reviews):
            gate = evaluator.evaluate(contract, candidate)
            gate_dict = gate.to_dict()
            jev_reviews_log.append({"iteration": i + 1, "gate": gate_dict})

            revised_result = provider.generate(
                agent=agent,
                task=contract,
                history=history,
                handoffs=handoffs,
                draft=candidate,
                jev_feedback=gate_dict,
            )
            revised_raw_content = getattr(revised_result, "content", None)
            revised_validated_content = _validate_content(revised_raw_content)
            revised_candidate, revised_marker = normalize_candidate(contract, revised_validated_content)
            if not isinstance(revised_candidate, str) or not revised_candidate.strip():
                raise ValueError("Normalized candidate must be a nonblank string")
            candidate = revised_candidate

            revised_meta = _provider_metadata(revised_result)
            revised_meta["iteration"] = i + 1
            revised_meta["marker"] = revised_marker
            provider_list.append(revised_meta)

        if require_jev:
            final_gate = evaluator.evaluate(contract, candidate)
            jev_final = final_gate.to_dict()
            if final_gate.status == "passed":
                status = "passed"
            else:
                status = "rejected"
        else:
            ungated = UngatedEvaluator()
            final_gate = ungated.evaluate(contract, candidate)
            jev_final = final_gate.to_dict()
            status = "passed"

        candidate_bytes = candidate.encode("utf-8")
        sha256_hex = hashlib.sha256(candidate_bytes).hexdigest()

    except Exception as exc:
        error_message = _safe_error_type(exc)
        status = "failed"
        if candidate is not None:
            candidate_bytes = candidate.encode("utf-8")
            sha256_hex = hashlib.sha256(candidate_bytes).hexdigest()

    return {
        "status": status,
        "candidate": candidate,
        "sha256": sha256_hex,
        "provider": provider_list,
        "jev_reviews": jev_reviews_log,
        "jev_final": jev_final,
        "error": error_message,
    }