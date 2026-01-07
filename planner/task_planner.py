"""
任务规划器
负责任务分解、阶段管理、进度追踪
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import List, Dict, Any, Optional

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.logger import logger


class PhaseStatus(Enum):
    """阶段状态"""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    SKIPPED = "skipped"


@dataclass
class Phase:
    """任务阶段"""

    id: int
    title: str
    capabilities: List[str] = field(default_factory=list)
    status: PhaseStatus = PhaseStatus.PENDING
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


@dataclass
class TaskPlan:
    """任务计划"""

    goal: str
    phases: List[Phase] = field(default_factory=list)
    current_phase_id: int = 1
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    @property
    def current_phase(self) -> Optional[Phase]:
        """获取当前阶段"""
        for phase in self.phases:
            if phase.id == self.current_phase_id:
                return phase
        return None

    @property
    def progress(self) -> float:
        """计算进度百分比"""
        if not self.phases:
            return 0.0
        completed = sum(1 for p in self.phases if p.status == PhaseStatus.COMPLETED)
        return completed / len(self.phases)


class TaskPlanner:
    """任务规划器"""

    def __init__(self, context=None):
        self.context = context
        self.current_plan: Optional[TaskPlan] = None

    def create_plan(self, goal: str, phases: List[Dict[str, Any]]) -> str:
        """创建任务计划"""
        phase_objects = [
            Phase(
                id=i + 1,
                title=p.get("title", f"阶段 {i + 1}"),
                capabilities=p.get("capabilities", []),
            )
            for i, p in enumerate(phases)
        ]

        self.current_plan = TaskPlan(goal=goal, phases=phase_objects)

        # 开始第一阶段
        if self.current_plan.current_phase:
            self.current_plan.current_phase.status = PhaseStatus.IN_PROGRESS
            self.current_plan.current_phase.started_at = datetime.now()

        logger.info(f"Task plan created: {goal}")

        return self._format_plan_status()

    def advance_phase(self, current_phase_id: int, next_phase_id: int) -> str:
        """推进到下一阶段"""
        if not self.current_plan:
            return "错误: 没有活动的任务计划"

        # 完成当前阶段
        current = self.current_plan.current_phase
        if current:
            current.status = PhaseStatus.COMPLETED
            current.completed_at = datetime.now()

        # 开始下一阶段
        self.current_plan.current_phase_id = next_phase_id
        self.current_plan.updated_at = datetime.now()

        next_phase = self.current_plan.current_phase
        if next_phase:
            next_phase.status = PhaseStatus.IN_PROGRESS
            next_phase.started_at = datetime.now()

        logger.info(f"Advanced to phase {next_phase_id}")

        return self._format_plan_status()

    def complete_current_phase(self) -> str:
        """完成当前阶段"""
        if not self.current_plan:
            return "错误: 没有活动的任务计划"

        current = self.current_plan.current_phase
        if current:
            current.status = PhaseStatus.COMPLETED
            current.completed_at = datetime.now()

            # 自动推进到下一阶段
            next_id = current.id + 1
            for phase in self.current_plan.phases:
                if phase.id == next_id:
                    self.current_plan.current_phase_id = next_id
                    phase.status = PhaseStatus.IN_PROGRESS
                    phase.started_at = datetime.now()
                    break

        return self._format_plan_status()

    def _format_plan_status(self) -> str:
        """格式化计划状态"""
        if not self.current_plan:
            return "没有活动的任务计划"

        plan = self.current_plan
        lines = [
            f"任务计划已更新:",
            f"目标: {plan.goal}",
            f"进度: {plan.progress * 100:.0f}%",
            f"当前阶段: {plan.current_phase_id}/{len(plan.phases)}",
            "",
            "阶段列表:",
        ]

        for phase in plan.phases:
            status_icon = {
                PhaseStatus.PENDING: "○",
                PhaseStatus.IN_PROGRESS: "●",
                PhaseStatus.COMPLETED: "✓",
                PhaseStatus.SKIPPED: "⊘",
            }.get(phase.status, "?")

            lines.append(f"  {status_icon} {phase.id}. {phase.title}")

        return "\n".join(lines)

    def is_complete(self) -> bool:
        """检查任务是否完成"""
        if not self.current_plan:
            return False

        return all(p.status == PhaseStatus.COMPLETED for p in self.current_plan.phases)

    def get_current_context(self) -> Dict[str, Any]:
        """获取当前任务上下文"""
        if not self.current_plan:
            return {}

        return {
            "goal": self.current_plan.goal,
            "progress": self.current_plan.progress,
            "current_phase": (
                self.current_plan.current_phase.title
                if self.current_plan.current_phase
                else None
            ),
            "phases_completed": sum(
                1 for p in self.current_plan.phases if p.status == PhaseStatus.COMPLETED
            ),
            "total_phases": len(self.current_plan.phases),
        }
