"""UMAI Agent Engine: safe, provider-agnostic multi-agent orchestration.

This module is deliberately dependency-free. Connect an existing LLM provider by
passing an async/sync callable to AgentEngine. External side effects are never
executed unless the caller supplies an approval callback that returns True.
"""
from __future__ import annotations

import asyncio
import inspect
import json
import time
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional


@dataclass
class AgentStep:
    role: str
    instruction: str
    status: str = "pending"
    output: str = ""
    error: str = ""
    attempts: int = 0


@dataclass
class AgentTask:
    task_id: str
    goal: str
    status: str = "created"
    steps: List[AgentStep] = field(default_factory=list)
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    result: str = ""
    requires_approval: bool = False
    approval_reason: str = ""


class AgentEngine:
    """Runs Planner -> Researcher -> Executor -> Reviewer with checkpoints.

    provider(prompt, role=...) may be sync or async and must return text.
    executor(action, payload) is optional and is only called after approval.
    """

    def __init__(
        self,
        provider: Callable[..., Any],
        *,
        checkpoint_dir: str = ".umai/tasks",
        approval: Optional[Callable[[str, Dict[str, Any]], Any]] = None,
        executor: Optional[Callable[[str, Dict[str, Any]], Any]] = None,
        max_retries: int = 2,
    ) -> None:
        self.provider = provider
        self.checkpoint_dir = Path(checkpoint_dir)
        self.approval = approval
        self.executor = executor
        self.max_retries = max(0, int(max_retries))
        self.checkpoint_dir.mkdir(parents=True, exist_ok=True)

    async def _call(self, prompt: str, role: str) -> str:
        try:
            value = self.provider(prompt, role=role)
        except TypeError:
            value = self.provider(prompt)
        if inspect.isawaitable(value):
            value = await value
        return str(value)

    def _save(self, task: AgentTask) -> None:
        task.updated_at = time.time()
        path = self.checkpoint_dir / f"{task.task_id}.json"
        path.write_text(json.dumps(asdict(task), ensure_ascii=False, indent=2), encoding="utf-8")

    def load(self, task_id: str) -> AgentTask:
        data = json.loads((self.checkpoint_dir / f"{task_id}.json").read_text(encoding="utf-8"))
        data["steps"] = [AgentStep(**step) for step in data.get("steps", [])]
        return AgentTask(**data)

    async def _run_step(self, task: AgentTask, step: AgentStep, context: str) -> str:
        step.status = "running"
        self._save(task)
        for attempt in range(self.max_retries + 1):
            step.attempts = attempt + 1
            try:
                step.output = await self._call(
                    f"Goal: {task.goal}\nContext:\n{context}\nYour assignment: {step.instruction}\n"
                    "Be factual. State uncertainty and do not claim tools were used unless they were.",
                    step.role,
                )
                step.status = "completed"
                step.error = ""
                self._save(task)
                return step.output
            except Exception as exc:  # persist failure so a task can be resumed
                step.error = f"{type(exc).__name__}: {exc}"
                step.status = "retrying" if attempt < self.max_retries else "failed"
                self._save(task)
                if attempt == self.max_retries:
                    raise
                await asyncio.sleep(min(2 ** attempt, 4))
        raise RuntimeError("unreachable")

    async def run(self, goal: str, *, task_id: Optional[str] = None) -> AgentTask:
        task = AgentTask(task_id=task_id or uuid.uuid4().hex, goal=goal)
        task.status = "running"
        task.steps = [
            AgentStep("planner", "Break the goal into safe, ordered steps and identify any actions needing user approval."),
            AgentStep("researcher", "Gather relevant facts from the supplied context; list unknowns and avoid fabricated sources."),
            AgentStep("executor", "Produce the requested work or implementation plan. Do not perform external side effects."),
            AgentStep("reviewer", "Check correctness, safety, completeness, and clearly list limitations."),
        ]
        self._save(task)
        context = ""
        try:
            for step in task.steps:
                context = await self._run_step(task, step, context)
            task.result = task.steps[-1].output
            task.status = "completed"
        except Exception as exc:
            task.status = "failed"
            task.result = f"Task paused after an error: {type(exc).__name__}: {exc}"
        self._save(task)
        return task

    async def perform_action(self, action: str, payload: Dict[str, Any]) -> Any:
        """Run a computer/browser action only after explicit approval."""
        if self.executor is None:
            raise RuntimeError("No action executor is configured.")
        if self.approval is None:
            raise PermissionError("No approval handler configured; action blocked.")
        decision = self.approval(action, payload)
        if inspect.isawaitable(decision):
            decision = await decision
        if decision is not True:
            raise PermissionError(f"User approval not granted for: {action}")
        result = self.executor(action, payload)
        return await result if inspect.isawaitable(result) else result

    async def resume(self, task_id: str) -> AgentTask:
        """Resume a checkpointed task, rerunning only incomplete steps."""
        task = self.load(task_id)
        task.status = "running"
        self._save(task)
        context = "\n".join(s.output for s in task.steps if s.status == "completed")
        try:
            for step in task.steps:
                if step.status == "completed":
                    continue
                context = await self._run_step(task, step, context)
            task.result = task.steps[-1].output if task.steps else ""
            task.status = "completed"
        except Exception as exc:
            task.status = "failed"
            task.result = f"Task paused after an error: {type(exc).__name__}: {exc}"
        self._save(task)
        return task
