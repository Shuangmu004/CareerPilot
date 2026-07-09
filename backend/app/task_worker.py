from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import os
import time
from typing import Optional

from .schemas import AiTask, AiTaskStatus, AiTaskType, InterviewPrepPackIn
from .services import CareerPilotService


RUNTIME_ENV_KEYS = (
    "AI_WORKER_CONCURRENCY",
    "AI_PROVIDER_CONCURRENCY",
    "AI_USER_CONCURRENCY",
    "AI_QUEUE_MAX_PENDING",
    "AI_TASK_TIMEOUT_SECONDS",
    "AI_TASK_RETRY_COUNT",
    "AI_TASK_EVENT_TTL_SECONDS",
)


class AiTaskWorker:
    def __init__(self, service: CareerPilotService, worker_id: Optional[str] = None, concurrency: Optional[int] = None):
        self.service = service
        self.worker_id = worker_id or f"worker-{os.getpid()}"
        self.concurrency = concurrency or int(os.getenv("AI_WORKER_CONCURRENCY") or "2")
        self.timeout_seconds = float(os.getenv("AI_TASK_TIMEOUT_SECONDS") or "120")
        self.retry_count = int(os.getenv("AI_TASK_RETRY_COUNT") or "0")
        self.heartbeat_at: Optional[datetime] = None

    def _record_worker_heartbeat(self) -> None:
        try:
            self.service.task_runtime.record_worker_heartbeat(self.worker_id)
        except Exception as exc:
            self.service.task_runtime.last_error = str(exc)

    def _queue_depth(self) -> Optional[int]:
        try:
            return self.service.task_runtime.queue_depth()
        except Exception as exc:
            self.service.task_runtime.last_error = str(exc)
            return None

    def _claim_task(self) -> Optional[str]:
        try:
            return self.service.task_runtime.claim_task(self.worker_id)
        except Exception as exc:
            self.service.task_runtime.last_error = str(exc)
            return None

    def _ack_task(self, task_id: str) -> None:
        try:
            self.service.task_runtime.ack_task(task_id)
        except Exception as exc:
            self.service.task_runtime.last_error = str(exc)

    def _requeue_task(self, task_id: str) -> None:
        try:
            self.service.task_runtime.requeue_task(task_id)
        except Exception as exc:
            self.service.task_runtime.last_error = str(exc)

    def _release_concurrency_slot(self, slot_name: str) -> None:
        try:
            self.service.task_runtime.release_concurrency_slot(slot_name)
        except Exception as exc:
            self.service.task_runtime.last_error = str(exc)

    def run_once(self) -> int:
        self._record_worker_heartbeat()
        processed = 0
        queue_depth = self._queue_depth()
        if queue_depth is None:
            return 0
        depth = max(queue_depth, 1)
        with ThreadPoolExecutor(max_workers=self.concurrency) as executor:
            futures = []
            for _ in range(depth):
                task_id = self._claim_task()
                if not task_id:
                    break
                futures.append(executor.submit(self._run_task_id, task_id))
            for future in futures:
                try:
                    future.result()
                    processed += 1
                except Exception as exc:
                    self.service.task_runtime.last_error = str(exc)
        return processed

    def run_forever(self, poll_seconds: float = 1.0) -> None:
        while True:
            self._record_worker_heartbeat()
            try:
                processed = self.run_once()
            except Exception as exc:
                self.service.task_runtime.last_error = str(exc)
                processed = 0
            if not processed:
                time.sleep(poll_seconds)

    def _run_task_id(self, task_id: str) -> None:
        task = self.service.get_ai_task(task_id)
        if not task:
            self._ack_task(task_id)
            return
        if task.status == AiTaskStatus.cancelled:
            self._ack_task(task_id)
            self.service._append_task_event(task.id, "task", AiTaskStatus.cancelled, "任务已取消。", stage="cancelled", progress=100)
            return

        slot_name = f"{task.provider}:{task.model or 'default'}"
        try:
            acquired_slot = self.service.task_runtime.acquire_concurrency_slot(slot_name, limit=self.concurrency, ttl_seconds=120)
        except Exception as exc:
            self.service.task_runtime.last_error = str(exc)
            self._requeue_task(task.id)
            return
        if not acquired_slot:
            self._requeue_task(task.id)
            return

        try:
            self._mark_running(task)
            self._execute_with_timeout(task)
        except Exception as exc:
            self._mark_failed(task.id, str(exc))
        finally:
            self._release_concurrency_slot(slot_name)
            current = self.service.get_ai_task(task.id)
            if current and current.status == AiTaskStatus.queued:
                return
            self._ack_task(task.id)

    def _execute_with_timeout(self, task: AiTask) -> None:
        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(self._execute_task, task)
            future.result(timeout=self.timeout_seconds)

    def _execute_task(self, task: AiTask) -> None:
        current = self.service.get_ai_task(task.id)
        if current and current.status == AiTaskStatus.cancelled:
            raise RuntimeError("任务已取消")
        if task.task_type == AiTaskType.job_analysis:
            self._run_job_analysis(task)
        elif task.task_type == AiTaskType.match_report:
            self._run_match_report(task)
        elif task.task_type == AiTaskType.resume_suggestions:
            self._run_resume_suggestions(task)
        elif task.task_type == AiTaskType.career_strategy:
            self._run_career_strategy(task)
        elif task.task_type == AiTaskType.job_priority:
            self._run_job_priority(task)
        elif task.task_type == AiTaskType.interview_prep:
            self._run_interview_prep(task)
        elif task.task_type == AiTaskType.evidence_extraction:
            self._run_evidence_extraction(task)
        else:
            raise RuntimeError(f"未知 AI 任务类型：{task.task_type.value}")

    def _mark_running(self, task: AiTask) -> None:
        now = datetime.utcnow()
        self.service.update_ai_task(
            task.id,
            status=AiTaskStatus.running,
            started_at=task.started_at or now,
            heartbeat_at=now,
        )
        self.heartbeat_at = now
        self.service._append_task_event(
            task.id,
            "task",
            AiTaskStatus.running,
            "任务已被 worker 接收，正在准备上下文。",
            stage="preparing_context",
            progress=12,
        )
        self.service._append_task_event(
            task.id,
            "token",
            AiTaskStatus.running,
            "开始生成。",
            stage="streaming",
            delta="正在分析输入上下文...",
            progress=26,
        )

    def _run_job_analysis(self, task: AiTask) -> None:
        job_id = str(task.input_context.get("job_id") or "")
        analysis = self.service.analyze_job(job_id)
        if not analysis:
            raise RuntimeError("岗位不存在，无法执行 JD 分析。")
        result = {"job_id": job_id, "analysis_id": analysis.id, "keywords": analysis.keywords}
        self.service.update_ai_task(
            task.id,
            status=AiTaskStatus.succeeded,
            result_ref=analysis.id,
            result=result,
            finished_at=datetime.utcnow(),
            heartbeat_at=datetime.utcnow(),
            error_message=None,
        )
        self.service._append_task_event(
            task.id,
            "token",
            AiTaskStatus.running,
            "正在保存分析结果。",
            stage="saving_result",
            delta="关键词、技能和职责已提取，正在写入数据库。",
            progress=88,
        )
        self.service._append_task_event(
            task.id,
            "task",
            AiTaskStatus.succeeded,
            "JD 分析任务已完成。",
            stage="succeeded",
            progress=100,
        )

    def _mark_succeeded(self, task: AiTask, result_ref: str, result: dict, message: str) -> None:
        self.service.update_ai_task(
            task.id,
            status=AiTaskStatus.succeeded,
            result_ref=result_ref,
            result=result,
            finished_at=datetime.utcnow(),
            heartbeat_at=datetime.utcnow(),
            error_message=None,
        )
        self.service._append_task_event(
            task.id,
            "token",
            AiTaskStatus.running,
            "正在保存生成结果。",
            stage="saving_result",
            delta="结构化结果已通过校验，正在写入数据库。",
            progress=88,
        )
        self.service._append_task_event(
            task.id,
            "task",
            AiTaskStatus.succeeded,
            message,
            stage="succeeded",
            progress=100,
        )

    def _run_match_report(self, task: AiTask) -> None:
        report = self.service.create_match_report(
            str(task.input_context.get("job_id") or ""),
            str(task.input_context.get("resume_id") or ""),
        )
        if not report:
            raise RuntimeError("岗位或简历不存在，无法生成匹配报告。")
        self._mark_succeeded(task, report.id, {"report_id": report.id, "score": report.score}, "匹配报告任务已完成。")

    def _run_resume_suggestions(self, task: AiTask) -> None:
        suggestions = self.service.generate_suggestions(
            str(task.input_context.get("resume_version_id") or ""),
            task.input_context.get("target_job_id"),
            str(task.input_context.get("prompt_intent") or "job-tailoring"),
        )
        if not suggestions:
            raise RuntimeError("简历版本不存在，无法生成建议。")
        self._mark_succeeded(
            task,
            suggestions[0].id,
            {"suggestion_ids": [item.id for item in suggestions], "count": len(suggestions)},
            "简历建议任务已完成。",
        )

    def _run_career_strategy(self, task: AiTask) -> None:
        report = self.service.generate_career_strategy_report()
        self._mark_succeeded(task, report.id, {"report_id": report.id}, "策略报告任务已完成。")

    def _run_job_priority(self, task: AiTask) -> None:
        scores = self.service.generate_job_priority_scores(bool(task.input_context.get("include_archived", False)))
        self._mark_succeeded(
            task,
            scores[0].id,
            {"score_ids": [item.id for item in scores], "count": len(scores)},
            "岗位优先级任务已完成。",
        )

    def _run_interview_prep(self, task: AiTask) -> None:
        pack = self.service.generate_interview_prep_pack(
            InterviewPrepPackIn(
                job_id=str(task.input_context.get("job_id") or ""),
                resume_version_id=str(task.input_context.get("resume_version_id") or ""),
            )
        )
        self._mark_succeeded(task, pack.id, {"pack_id": pack.id}, "面试准备任务已完成。")

    def _run_evidence_extraction(self, task: AiTask) -> None:
        candidates = self.service.extract_evidence_candidates()
        self._mark_succeeded(
            task,
            candidates[0].id,
            {"candidate_ids": [item.id for item in candidates], "count": len(candidates)},
            "素材抽取任务已完成。",
        )

    def _mark_failed(self, task_id: str, error_message: str) -> None:
        task = self.service.get_ai_task(task_id)
        if task and task.retry_count < self.retry_count and task.status != AiTaskStatus.cancelled:
            self.service.update_ai_task(
                task_id,
                status=AiTaskStatus.queued,
                retry_count=task.retry_count + 1,
                error_message=error_message,
                heartbeat_at=datetime.utcnow(),
            )
            self.service._append_task_event(
                task_id,
                "retry",
                AiTaskStatus.queued,
                f"任务失败，已重新入队重试：{error_message}",
                stage="queued",
                progress=0,
            )
            self._requeue_task(task_id)
            return
        self.service.update_ai_task(
            task_id,
            status=AiTaskStatus.failed,
            error_message=error_message,
            finished_at=datetime.utcnow(),
            heartbeat_at=datetime.utcnow(),
        )
        self.service._append_task_event(
            task_id,
            "task",
            AiTaskStatus.failed,
            error_message,
            stage="failed",
            progress=100,
        )


def main() -> None:
    from .main import service

    worker = AiTaskWorker(service)
    worker.run_forever()


if __name__ == "__main__":
    main()
