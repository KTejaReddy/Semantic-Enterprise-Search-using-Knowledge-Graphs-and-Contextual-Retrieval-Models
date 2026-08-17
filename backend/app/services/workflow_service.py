"""Workflow engine + rule engine.

Defines a small rule DSL evaluated against event payloads, and pipeline
definitions that chain service steps. Used by the Trainer Mode and
Knowledge Graph Lab to auto-process documents, auto-extract, and apply
approval rules (e.g. "documents larger than X need approval").
"""

import json
import logging
import re
from typing import Any, Callable, Dict, List, Optional

from app.core.events import DomainEvent, event_bus

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Rule engine
# ---------------------------------------------------------------------------
class Rule:
    """A rule: condition expression + action + name."""

    def __init__(self, name: str, condition: str, action: str, params: Dict[str, Any] | None = None):
        self.name = name
        self.condition = condition
        self.action = action
        self.params = params or {}

    def matches(self, ctx: Dict[str, Any]) -> bool:
        try:
            cond = self.condition
            for key, value in ctx.items():
                if isinstance(value, (int, float)):
                    cond = cond.replace(f"{{{key}}}", str(value))
                else:
                    cond = cond.replace(f"{{{key}}}", f"'{json.dumps(value)}'")
            return bool(eval(cond, {"__builtins__": {}}, {"ctx": ctx}))  # noqa: S307
        except Exception:
            return False

    def to_dict(self) -> dict:
        return {"name": self.name, "condition": self.condition, "action": self.action, "params": self.params}


class RuleEngine:
    def __init__(self) -> None:
        self.rules: List[Rule] = []

    def add_rule(self, rule: Rule) -> None:
        self.rules.append(rule)

    def evaluate(self, ctx: Dict[str, Any]) -> List[Rule]:
        return [r for r in self.rules if r.matches(ctx)]

    def to_dict(self) -> list:
        return [r.to_dict() for r in self.rules]


rule_engine = RuleEngine()


# ---------------------------------------------------------------------------
# Workflow engine
# ---------------------------------------------------------------------------
class WorkflowStep:
    def __init__(self, name: str, fn: Callable, params: Dict[str, Any] | None = None):
        self.name = name
        self.fn = fn
        self.params = params or {}

    def run(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        return self.fn(ctx, self.params)


class Workflow:
    def __init__(self, name: str, description: str = "", steps: Optional[List[WorkflowStep]] = None):
        self.name = name
        self.description = description
        self.steps = steps or []

    def add_step(self, step: WorkflowStep) -> None:
        self.steps.append(step)

    def run(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        results = []
        for step in self.steps:
            try:
                ctx = {**ctx, **(step.run(ctx) or {})}
                results.append({"step": step.name, "status": "ok"})
            except Exception as exc:
                logger.exception("Workflow step %s failed", step.name)
                results.append({"step": step.name, "status": "error", "error": str(exc)})
                break
        return {"workflow": self.name, "steps": results, "final_ctx": ctx}


class WorkflowEngine:
    def __init__(self) -> None:
        self.workflows: Dict[str, Workflow] = {}

    def register(self, workflow: Workflow) -> None:
        self.workflows[workflow.name] = workflow

    def get(self, name: str) -> Optional[Workflow]:
        return self.workflows.get(name)

    def run(self, name: str, ctx: Dict[str, Any]) -> Dict[str, Any]:
        wf = self.workflows.get(name)
        if wf is None:
            return {"workflow": name, "steps": [], "error": f"Unknown workflow: {name}"}
        return wf.run(ctx)

    def list(self) -> list:
        return [
            {"name": w.name, "description": w.description, "steps": [s.name for s in w.steps]}
            for w in self.workflows.values()
        ]


workflow_engine = WorkflowEngine()


def register_default_workflows() -> None:
    """Built-in workflows used by Trainer Mode & Lab."""
    from app.services.document_service import document_service

    def _process_doc(ctx, params):
        doc_id = ctx.get("document_id")
        if not doc_id:
            raise ValueError("document_id required")
        document_service.process_document(doc_id, user_id=ctx.get("user_id"), method=params.get("method"))
        return {"processed": doc_id}

    ingest = Workflow("auto_ingest", "Extract, chunk, embed and graph a document")
    ingest.add_step(WorkflowStep("extract_text", lambda c, p: {"text": "ok"}, {"method": "rules"}))
    ingest.add_step(WorkflowStep("process", _process_doc, {"method": "rules"}))
    workflow_engine.register(ingest)

    llm_ingest = Workflow("llm_ingest", "Process a document using LLM extraction")
    llm_ingest.add_step(WorkflowStep("process", _process_doc, {"method": "llm"}))
    workflow_engine.register(llm_ingest)
