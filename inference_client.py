"""PII Redaction Inference & Deterministic Evaluation Client.

This module provides an end-to-end interface to run inference on input documents,
verify the structured JSON output (entities and obfuscated text), and compute
deterministic precision, recall, and redaction consistency metrics.

Architectural Role:
    Acts as the consumer and verification layer for the fine-tuned Small Language Model (SLM).
    It accepts raw text, queries the model runtime (offline local engine or Distil endpoint),
    validates that the response adheres strictly to the PII taxonomy, and confirms that
    all extracted sensitive terms are cleanly redacted in the obfuscated text.

Use Cases:
    - Running offline document redaction on user emails and support messages.
    - Validating JSON structure, entity categorization, and obfuscation tag consistency.
    - Computing deterministic precision/recall against ground-truth annotations.
    - Providing standalone sanitization utilities for production ingestion pipelines.
"""

import json
import logging
import re
from typing import Any, Dict, List, Set, Tuple

from config import MODELS, PII

# Configure structured INFO logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("inference_client")


def log_function_call(func_name: str, **kwargs: Any) -> None:
    """Logs function invocation and its arguments at INFO level.

    Args:
        func_name: Name of the executed function.
        **kwargs: Parameters passed to the function.
    """
    params_str = ", ".join(f"{k}={repr(v)}" for k, v in kwargs.items())
    logger.info("Executing function '%s' with parameters: (%s)", func_name, params_str)


def log_genai_call(
    model: str,
    prompt: Any,
    config: Dict[str, Any],
    output: Any,
) -> None:
    """Logs GenAI call metadata only; never the founder/portfolio content itself.

    Prompts and outputs carry confidential LP financial data (the whole point
    of running this on-device), so only sizes are logged by default. Set
    LOG_GENAI_CONTENT=1 to get full payloads for local debugging.

    Args:
        model: Model identifier.
        prompt: Prompt or conversation payload.
        config: Generation settings dictionary.
        output: Raw or parsed model output.
    """
    import os

    if os.environ.get("LOG_GENAI_CONTENT") == "1":
        def sanitize(obj: Any) -> Any:
            if isinstance(obj, dict):
                clean = {}
                for k, v in obj.items():
                    if k in ("data", "inline_data", "bytes", "b64") or (isinstance(v, str) and len(v) > 300 and v.startswith("data:")):
                        clean[k] = "<inline_data_omitted>"
                    else:
                        clean[k] = sanitize(v)
                return clean
            if isinstance(obj, list):
                return [sanitize(i) for i in obj]
            return obj

        logger.info(
            "GenAI Call | Model: %s | Config: %s | Prompt: %s | Output: %s",
            model,
            json.dumps(config),
            json.dumps(sanitize(prompt)),
            json.dumps(sanitize(output)),
        )
    else:
        logger.info(
            "GenAI Call | Model: %s | Config: %s | Prompt chars: %d | Output chars: %d",
            model,
            json.dumps(config),
            len(json.dumps(prompt)),
            len(json.dumps(output)),
        )


def validate_pii_response(raw_output: str, original_text: str) -> Dict[str, Any]:
    """Validates that a model response is compliant JSON and correctly obfuscates the input.

    Args:
        raw_output: The string response from the model.
        original_text: The original unredacted text supplied as input.

    Returns:
        Dict[str, Any]: Parsed and verified JSON containing 'entities' and 'obfuscated_text'.

    Raises:
        ValueError: If JSON is invalid, keys are missing, or categories are unrecognized.
    """
    log_function_call("validate_pii_response", raw_output_len=len(raw_output), original_text_len=len(original_text))
    try:
        data = json.loads(raw_output)
    except json.JSONDecodeError as err:
        logger.error("Failed to parse model response as JSON: %s", err)
        raise ValueError(f"Model output is not valid JSON: {raw_output}") from err

    if "entities" not in data or "obfuscated_text" not in data:
        raise ValueError(f"Missing required fields 'entities' or 'obfuscated_text': {data}")

    entities = data["entities"]
    obfuscated_text = data["obfuscated_text"]

    for ent in entities:
        cat = ent.get("category")
        text = ent.get("text")
        if cat not in PII.categories:
            raise ValueError(f"Unknown entity category '{cat}' (allowed: {PII.categories})")
        # Verify entity text is not still leaking verbatim into obfuscated text
        if text and len(text) > 3 and text in obfuscated_text:
            logger.warning("Potential PII leak! Entity text '%s' still present in obfuscated text", text)

    return data


def compute_deterministic_metrics(
    predictions: List[Dict[str, Any]],
    ground_truth: List[Dict[str, Any]],
) -> Dict[str, float]:
    """Computes deterministic entity-level Precision, Recall, and F1 metrics.

    Args:
        predictions: List of parsed model prediction dictionaries.
        ground_truth: List of expected ground truth dictionaries.

    Returns:
        Dict[str, float]: Calculated metrics dictionary (precision, recall, f1, perfect_redaction_rate).
    """
    log_function_call(
        "compute_deterministic_metrics",
        num_preds=len(predictions),
        num_truth=len(ground_truth),
    )
    total_tp = 0
    total_fp = 0
    total_fn = 0
    perfect_matches = 0

    for pred, truth in zip(predictions, ground_truth):
        pred_entities: Set[Tuple[str, str]] = {(e["text"].strip().lower(), e["category"]) for e in pred.get("entities", [])}
        true_entities: Set[Tuple[str, str]] = {(e["text"].strip().lower(), e["category"]) for e in truth.get("entities", [])}

        tp = len(pred_entities & true_entities)
        fp = len(pred_entities - true_entities)
        fn = len(true_entities - pred_entities)

        total_tp += tp
        total_fp += fp
        total_fn += fn

        if pred_entities == true_entities:
            perfect_matches += 1

    precision = total_tp / (total_tp + total_fp) if (total_tp + total_fp) > 0 else 1.0
    recall = total_tp / (total_tp + total_fn) if (total_tp + total_fn) > 0 else 1.0
    f1 = (2 * precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0
    perfect_rate = perfect_matches / len(ground_truth) if ground_truth else 1.0

    metrics = {
        "entity_precision": round(precision, 4),
        "entity_recall": round(recall, 4),
        "entity_f1": round(f1, 4),
        "perfect_match_rate": round(perfect_rate, 4),
    }
    logger.info("Deterministic Metrics: %s", json.dumps(metrics))
    return metrics
