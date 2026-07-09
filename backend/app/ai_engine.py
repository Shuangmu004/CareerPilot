import json
import os
import time
from pathlib import Path
from typing import Any, Dict, Generator, List, Optional
from urllib import error, request

from pydantic import ValidationError

from .schemas import (
    AiEngineConfig,
    JobAnalysis,
    JobOpportunity,
    MatchEvidence,
    MatchReport,
    Resume,
    RewritePlanItem,
)


ALLOWED_TARGET_SECTIONS = {
    "summary",
    "skills",
    "project",
    "experience",
    "education",
}

TARGET_SECTION_ALIASES = {
    "projects.0.bullets.0": "project",
    "project.0.bullets.0": "project",
    "projects": "project",
    "experience.0.bullets.0": "experience",
    "experiences.0.bullets.0": "experience",
}


class AiEngineError(Exception):
    pass


class InvalidAiOutputError(ValueError):
    pass


def _load_dotenv(path: Path = Path(".env")) -> Dict[str, str]:
    candidates = [path] if path.is_absolute() else [Path.cwd() / path, *[parent / path for parent in Path.cwd().parents]]
    env_path = next((candidate for candidate in candidates if candidate.exists()), None)
    if not env_path:
        return {}
    values: Dict[str, str] = {}
    for line in env_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def _env(name: str, dotenv: Dict[str, str], default: Optional[str] = None) -> Optional[str]:
    return os.getenv(name) or dotenv.get(name) or default


def _env_bool(name: str, dotenv: Dict[str, str], default: bool) -> bool:
    value = _env(name, dotenv)
    if value is None:
        return default
    return value.lower() not in {"false", "0", "no", "off"}


def _ai_output_mode(dotenv: Dict[str, str]) -> str:
    explicit = _env("AI_OUTPUT_MODE", dotenv) or _env("CAREERPILOT_AI_OUTPUT_MODE", dotenv)
    if explicit:
        return explicit.lower()

    legacy_fallback = _env("AI_FALLBACK", dotenv) or _env("CAREERPILOT_AI_FALLBACK", dotenv)
    if legacy_fallback is not None:
        return "fallback" if legacy_fallback.lower() not in {"false", "0", "no", "off"} else "strict"

    app_env = (_env("APP_ENV", dotenv) or _env("ENV", dotenv) or "local").lower()
    return "strict" if app_env == "production" else "fallback"


def load_ai_config(overrides: Optional[Dict[str, object]] = None) -> AiEngineConfig:
    dotenv = _load_dotenv()
    app_env = (_env("APP_ENV", dotenv) or _env("ENV", dotenv) or "local").lower()
    provider = (
        _env("AI_PROVIDER", dotenv)
        or _env("CAREERPILOT_AI_PROVIDER", dotenv)
        or "openai"
    )
    model = (
        _env("DASHSCOPE_MODEL", dotenv)
        if provider == "dashscope"
        else None
    ) or _env("AI_MODEL", dotenv) or _env("CAREERPILOT_AI_MODEL", dotenv) or "gpt-4.1-mini"
    api_key = (
        _env("DASHSCOPE_API_KEY", dotenv)
        if provider == "dashscope"
        else None
    ) or _env("CAREERPILOT_AI_API_KEY", dotenv) or _env("OPENAI_API_KEY", dotenv)
    base_url = (
        _env("DASHSCOPE_BASE_URL", dotenv)
        if provider == "dashscope"
        else None
    ) or _env("CAREERPILOT_AI_BASE_URL", dotenv) or "https://api.openai.com/v1"
    output_mode = _ai_output_mode(dotenv)
    values: Dict[str, object] = {
        "app_env": app_env,
        "provider": provider,
        "model": model,
        "api_key": api_key,
        "base_url": base_url,
        "timeout_seconds": float(_env("AI_TIMEOUT", dotenv) or _env("CAREERPILOT_AI_TIMEOUT", dotenv) or "20"),
        "retry_count": int(_env("AI_RETRIES", dotenv) or _env("CAREERPILOT_AI_RETRIES", dotenv) or "1"),
        "output_mode": output_mode,
        "fallback_enabled": output_mode == "fallback",
        "enable_thinking": _env_bool("DASHSCOPE_ENABLE_THINKING", dotenv, False),
    }
    if overrides:
        values.update(overrides)
    if "output_mode" in values:
        values["fallback_enabled"] = str(values["output_mode"]).lower() == "fallback"
    return AiEngineConfig.model_validate(values)


def summarize_input(job: JobOpportunity, analysis: JobAnalysis, resume: Resume) -> str:
    return (
        f"job={job.company}/{job.role}; "
        f"requirements={len(analysis.requirements)}; "
        f"skills={len(resume.content.skills)}; "
        f"projects={len(resume.content.projects)}; "
        f"experience={len(resume.content.experience)}"
    )


def summarize_output(report: MatchReport) -> str:
    return (
        f"score={report.score}; "
        f"matched={len(report.matched_requirements)}; "
        f"missing={len(report.missing_requirements)}; "
        f"rewrite_plan={len(report.rewrite_plan)}"
    )


def build_match_prompt(job: JobOpportunity, analysis: JobAnalysis, resume: Resume) -> str:
    schema = {
        "score": "0-100 integer",
        "matched_requirements": ["requirement"],
        "missing_requirements": ["requirement"],
        "evidence": [{"job_requirement": "", "resume_section": "", "excerpt": ""}],
        "risks": ["risk"],
        "rewrite_plan": [
            {
                "target_section": "summary|skills|project|experience|education",
                "original": "",
                "proposed": "",
                "rationale": "",
                "job_requirement": "",
                "priority": "high|medium|low",
            }
        ],
    }
    content = resume.content
    payload = {
        "job": {
            "company": job.company,
            "role": job.role,
            "description": job.description,
            "analysis": analysis.model_dump(mode="json"),
        },
        "resume": content.model_dump(mode="json"),
        "output_schema": schema,
        "rules": [
            "只返回 JSON，不要 Markdown。",
            "不得编造简历中不存在的公司、项目、技能或量化结果。",
            "每条 evidence 必须来自简历字段。",
            "rewrite_plan.target_section 只能使用 schema 中列出的字段。",
        ],
    }
    return json.dumps(payload, ensure_ascii=False)


def parse_ai_match_output(raw: Any) -> MatchReport:
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise InvalidAiOutputError(f"AI 输出不是合法 JSON: {exc}") from exc
    if not isinstance(raw, dict):
        raise InvalidAiOutputError("AI 输出必须是 JSON object")
    try:
        rewrite_plan = [_normalize_rewrite_plan_item(item) for item in raw.get("rewrite_plan", [])]
        report = MatchReport(
            job_id="pending",
            resume_id="pending",
            score=raw["score"],
            matched_requirements=list(raw.get("matched_requirements", [])),
            missing_requirements=list(raw.get("missing_requirements", [])),
            evidence=[MatchEvidence.model_validate(item) for item in raw.get("evidence", [])],
            risks=list(raw.get("risks", [])),
            rewrite_plan=[RewritePlanItem.model_validate(item) for item in rewrite_plan],
        )
    except (KeyError, TypeError, ValidationError, ValueError) as exc:
        raise InvalidAiOutputError(f"AI 输出结构不合法: {exc}") from exc

    for item in report.rewrite_plan:
        if item.target_section not in ALLOWED_TARGET_SECTIONS:
            raise InvalidAiOutputError(f"target_section 不合法: {item.target_section}")
    return report


def _normalize_rewrite_plan_item(item: Any) -> Any:
    if not isinstance(item, dict):
        return item
    normalized = dict(item)
    if "target_section" in normalized:
        normalized["target_section"] = TARGET_SECTION_ALIASES.get(str(normalized["target_section"]), str(normalized["target_section"]))
    for key in ("original", "proposed", "rationale", "job_requirement"):
        if key in normalized:
            normalized[key] = _coerce_ai_text(normalized[key])
    return normalized


def _coerce_ai_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        return "；".join(_coerce_ai_text(item) for item in value if _coerce_ai_text(item))
    if isinstance(value, dict):
        return "；".join(f"{key}: {_coerce_ai_text(item)}" for key, item in value.items() if _coerce_ai_text(item))
    return str(value)


class AiProvider:
    provider_name = "base"

    def __init__(self, config: AiEngineConfig):
        self.config = config

    def generate_match_report(self, prompt: str) -> Any:
        raise NotImplementedError

    def generate_job_analysis(self, prompt: str) -> Any:
        raise NotImplementedError

    def generate_resume_suggestions(self, prompt: str) -> Any:
        raise NotImplementedError

    def generate_career_strategy(self, prompt: str) -> Any:
        raise NotImplementedError

    def stream_career_strategy(self, prompt: str) -> Generator[str, None, None]:
        yield from self._stream_from_value(self.generate_career_strategy(prompt))

    def generate_job_priority_scores(self, prompt: str) -> Any:
        raise NotImplementedError

    def generate_interview_prep_pack(self, prompt: str) -> Any:
        raise NotImplementedError

    def stream_interview_prep_pack(self, prompt: str) -> Generator[str, None, None]:
        yield from self._stream_from_value(self.generate_interview_prep_pack(prompt))

    def extract_evidence_candidates(self, prompt: str) -> Any:
        raise NotImplementedError

    def select_evidence_for_context(self, prompt: str) -> Any:
        raise NotImplementedError

    def _stream_from_value(self, value: Any) -> Generator[str, None, None]:
        text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
        chunk_size = max(len(text) // 3, 1)
        for index in range(0, len(text), chunk_size):
            yield text[index:index + chunk_size]


class MockProvider(AiProvider):
    provider_name = "mock"

    def generate_match_report(self, prompt: str) -> Dict[str, Any]:
        payload = json.loads(prompt)
        analysis = payload["job"]["analysis"]
        resume = payload["resume"]
        skills = {item.lower(): item for item in resume.get("skills", [])}
        requirements: List[str] = analysis.get("required_skills", []) + analysis.get("preferred_skills", [])
        if not requirements:
            requirements = analysis.get("keywords", [])[:5]
        matched = [item for item in requirements if item.lower() in skills or item.lower() in json.dumps(resume, ensure_ascii=False).lower()]
        missing = [item for item in requirements if item not in matched]
        score = int((len(matched) / max(len(requirements), 1)) * 100)
        requirement = "、".join(missing[:3] or matched[:3] or requirements[:3]) or "岗位核心要求"
        summary = resume.get("summary", "")
        rewrite_plan = [
            {
                "target_section": "summary",
                "original": summary,
                "proposed": f"{summary.rstrip('。')}。重点突出 {requirement} 相关能力。",
                "rationale": "摘要需要直接回应岗位要求，同时保持原始经历事实不变。",
                "job_requirement": requirement,
                "priority": "high" if missing else "medium",
            }
        ]
        if resume.get("projects"):
            bullet = (resume["projects"][0].get("bullets") or [resume["projects"][0].get("name", "")])[0]
            rewrite_plan.append(
                {
                    "target_section": "project",
                    "original": bullet,
                    "proposed": f"{bullet.rstrip('。')}，补充 {requirement} 的技术决策、交付结果和验证方式。",
                    "rationale": "项目经历需要提供岗位要求的可解释证据。",
                    "job_requirement": requirement,
                    "priority": "high",
                }
            )
        return {
            "score": score,
            "matched_requirements": matched,
            "missing_requirements": missing,
            "evidence": [
                {
                    "job_requirement": item,
                    "resume_section": "skills" if item.lower() in skills else "summary",
                    "excerpt": skills.get(item.lower(), summary),
                }
                for item in matched[:5]
            ] or [{"job_requirement": "项目经验", "resume_section": "projects.0", "excerpt": "已有项目经历可用于支撑岗位匹配。"}],
            "risks": [f"简历中缺少或弱化了岗位要求：{item}" for item in missing[:4]]
            or ["关键要求覆盖较好，建议继续补充量化结果。"],
            "rewrite_plan": rewrite_plan,
        }

    def generate_job_analysis(self, prompt: str) -> Dict[str, Any]:
        payload = json.loads(prompt)
        text = payload.get("description", "")
        keywords = [item for item in ["React", "Python", "FastAPI", "LLM", "PDF"] if item.lower() in text.lower()]
        return {
            "requirements": [text[:160] or "岗位要求"],
            "responsibilities": ["构建 AI Web 产品"],
            "required_skills": keywords[:3] or ["Python"],
            "preferred_skills": keywords[3:],
            "seniority_signals": ["具备相关项目经验"],
            "keywords": keywords or ["AI", "Web"],
        }

    def generate_resume_suggestions(self, prompt: str) -> List[Dict[str, Any]]:
        payload = json.loads(prompt)
        summary = payload.get("resume", {}).get("summary", "")
        return [
            {
                "source_section": "summary",
                "original": summary,
                "proposed": f"{summary.rstrip('。')}。突出真实 AI 项目经验与工程交付能力。",
                "rationale": "根据目标岗位强化摘要表达。",
            }
        ]

    def generate_career_strategy(self, prompt: str) -> Dict[str, Any]:
        payload = json.loads(prompt)
        jobs = payload.get("jobs", [])
        resumes = payload.get("resumes", [])
        job_count = len(jobs)
        skill_count = len(resumes[0].get("skills", [])) if resumes else 0
        return {
            "direction_analysis": f"当前更适合聚焦 AI 应用开发和全栈工程岗位，已有 {job_count} 个目标岗位和 {skill_count} 项核心技能可用于定位。",
            "resume_gaps": ["补充项目量化结果", "强化岗位关键词和业务影响"],
            "application_strategy": ["优先投递与现有 AI Web 项目高度相关的岗位", "为高优先级岗位生成定制版简历后再投递"],
            "risks": ["投递方向过宽会降低面试转化率"],
            "next_actions": ["刷新岗位优先级", "为首个目标岗位生成面试准备包"],
        }

    def generate_job_priority_scores(self, prompt: str) -> Dict[str, Any]:
        payload = json.loads(prompt)
        scores = []
        buckets = ["优先投递", "改简历后投递", "暂不建议投递"]
        for index, job in enumerate(payload.get("jobs", [])):
            bucket = buckets[min(index, len(buckets) - 1)]
            scores.append(
                {
                    "job_id": job["id"],
                    "priority_bucket": bucket,
                    "score": max(88 - index * 14, 40),
                    "reason": f"{job.get('role', '目标岗位')} 与当前简历项目存在可解释匹配点。",
                    "blocking_gaps": [] if bucket == "优先投递" else ["需要补充岗位关键词证据"],
                    "recommended_next_action": "生成定制版简历" if bucket != "暂不建议投递" else "暂缓投递，先补项目证据",
                }
            )
        return {"scores": scores}

    def generate_interview_prep_pack(self, prompt: str) -> Dict[str, Any]:
        payload = json.loads(prompt)
        job = payload.get("job", {})
        role = job.get("role", "目标岗位")
        return {
            "technical_questions": [f"如何设计一个面向 {role} 的 AI Web 服务？", "如何处理 AI 输出结构化校验和失败重试？"],
            "project_deep_dive_questions": ["请介绍 CareerPilot 的前后端架构。", "Postgres JSONB store 如何支撑快速迭代？"],
            "behavioral_questions": ["讲一次你推进复杂功能落地的经历。"],
            "self_introduction_outline": ["求职定位", "核心项目", "与岗位匹配的技术证据"],
            "interviewer_questions": ["团队当前 AI 应用落地的主要场景是什么？"],
            "weak_point_defense_notes": ["对不熟悉的领域说明学习路径和已完成的补足动作。"],
        }

    def extract_evidence_candidates(self, prompt: str) -> Dict[str, Any]:
        payload = json.loads(prompt)
        sources = payload.get("sources", [])
        first = sources[0] if sources else {}
        return {
            "candidates": [
                {
                    "source_type": first.get("source_type", "resume"),
                    "source_id": first.get("source_id"),
                    "proposed_type": "project-evidence",
                    "title": "AI 求职助手项目证据",
                    "content": "基于已有简历和求职数据，用户完成 AI 求职助手的前后端 Web 开发，覆盖岗位匹配、简历优化和 PDF 导出。",
                    "tags": ["AI", "求职"],
                    "related_skills": ["Python", "FastAPI", "React"],
                    "confidence": 0.86,
                },
                {
                    "source_type": first.get("source_type", "resume"),
                    "source_id": first.get("source_id"),
                    "proposed_type": "skill-evidence",
                    "title": "结构化 AI 输出校验",
                    "content": "在 AI 工作流中使用结构化 JSON、状态记录和失败处理，避免无证据占位输出进入生产链路。",
                    "tags": ["AI", "工程质量"],
                    "related_skills": ["Python", "测试"],
                    "confidence": 0.78,
                },
            ]
        }

    def select_evidence_for_context(self, prompt: str) -> Dict[str, Any]:
        payload = json.loads(prompt)
        items = payload.get("evidence_items", [])
        return {"evidence_item_ids": [item["id"] for item in items[:3] if item.get("id")]}


class FailingMockProvider(AiProvider):
    provider_name = "mock-fail"

    def generate_match_report(self, prompt: str) -> Any:
        raise AiEngineError("mock provider failed")

    def generate_job_analysis(self, prompt: str) -> Any:
        raise AiEngineError("mock provider failed")

    def generate_resume_suggestions(self, prompt: str) -> Any:
        raise AiEngineError("mock provider failed")

    def generate_career_strategy(self, prompt: str) -> Any:
        raise AiEngineError("mock provider failed")

    def generate_job_priority_scores(self, prompt: str) -> Any:
        raise AiEngineError("mock provider failed")

    def generate_interview_prep_pack(self, prompt: str) -> Any:
        raise AiEngineError("mock provider failed")

    def extract_evidence_candidates(self, prompt: str) -> Any:
        raise AiEngineError("mock provider failed")

    def select_evidence_for_context(self, prompt: str) -> Any:
        raise AiEngineError("mock provider failed")


class InvalidMockProvider(AiProvider):
    provider_name = "mock-invalid"

    def generate_match_report(self, prompt: str) -> Any:
        return {"score": 101, "rewrite_plan": [{"target_section": "private_notes"}]}

    def generate_job_analysis(self, prompt: str) -> Any:
        return {"requirements": "invalid"}

    def generate_resume_suggestions(self, prompt: str) -> Any:
        return {"suggestions": "invalid"}

    def generate_career_strategy(self, prompt: str) -> Any:
        return {"direction_analysis": 123}

    def generate_job_priority_scores(self, prompt: str) -> Any:
        return {"scores": [{"score": 999}]}

    def generate_interview_prep_pack(self, prompt: str) -> Any:
        return {"technical_questions": "invalid"}

    def extract_evidence_candidates(self, prompt: str) -> Any:
        return {"candidates": [{"proposed_type": "unknown", "title": "", "content": ""}]}

    def select_evidence_for_context(self, prompt: str) -> Any:
        return {"evidence_item_ids": "invalid"}


class OpenAICompatibleProvider(AiProvider):
    @property
    def provider_name(self) -> str:
        return self.config.provider

    def _chat_json(self, prompt: str, system: str) -> Any:
        if not self.config.api_key:
            raise AiEngineError("未配置 AI API key")
        url = self.config.base_url.rstrip("/") + "/chat/completions"
        payload = {
            "model": self.config.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.2,
            "response_format": {"type": "json_object"},
        }
        if self.config.provider == "dashscope":
            payload["enable_thinking"] = self.config.enable_thinking
        body = json.dumps(payload).encode("utf-8")
        req = request.Request(
            url,
            data=body,
            headers={
                "Authorization": f"Bearer {self.config.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        last_error: Optional[Exception] = None
        for _ in range(max(self.config.retry_count, 0) + 1):
            started = time.monotonic()
            try:
                with request.urlopen(req, timeout=self.config.timeout_seconds) as response:
                    data = json.loads(response.read().decode("utf-8"))
                    return data["choices"][0]["message"]["content"]
            except (error.URLError, TimeoutError, KeyError, json.JSONDecodeError) as exc:
                last_error = exc
                if (time.monotonic() - started) >= self.config.timeout_seconds:
                    break
        raise AiEngineError(f"AI provider 调用失败: {last_error}")

    def _chat_json_stream(self, prompt: str, system: str) -> Generator[str, None, None]:
        if not self.config.api_key:
            raise AiEngineError("未配置 AI API key")
        url = self.config.base_url.rstrip("/") + "/chat/completions"
        payload = {
            "model": self.config.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.2,
            "response_format": {"type": "json_object"},
            "stream": True,
        }
        if self.config.provider == "dashscope":
            payload["enable_thinking"] = self.config.enable_thinking
        req = request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.config.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with request.urlopen(req, timeout=self.config.timeout_seconds) as response:
                for raw_line in response:
                    line = raw_line.decode("utf-8", errors="replace").strip()
                    if not line or not line.startswith("data:"):
                        continue
                    data = line[5:].strip()
                    if data == "[DONE]":
                        break
                    try:
                        payload = json.loads(data)
                        delta = payload["choices"][0].get("delta", {}).get("content")
                    except (KeyError, TypeError, json.JSONDecodeError):
                        delta = None
                    if delta:
                        yield delta
        except (error.URLError, TimeoutError) as exc:
            raise AiEngineError(f"AI provider 流式调用失败: {exc}") from None

    def generate_match_report(self, prompt: str) -> Any:
        return self._chat_json(prompt, "你是严谨的 AI 求职匹配分析引擎，只返回合法 JSON。")

    def generate_job_analysis(self, prompt: str) -> Any:
        return self._chat_json(prompt, "你是严谨的 JD 结构化分析引擎，只返回合法 JSON。")

    def generate_resume_suggestions(self, prompt: str) -> Any:
        return self._chat_json(prompt, "你是严谨的简历优化建议引擎，只返回合法 JSON。")

    def generate_career_strategy(self, prompt: str) -> Any:
        return self._chat_json(prompt, "你是严谨的 AI 求职策略顾问，只返回合法 JSON。")

    def stream_career_strategy(self, prompt: str) -> Generator[str, None, None]:
        yield from self._chat_json_stream(prompt, "你是严谨的 AI 求职策略顾问，只返回合法 JSON。")

    def generate_job_priority_scores(self, prompt: str) -> Any:
        return self._chat_json(prompt, "你是严谨的岗位投递优先级分析引擎，只返回合法 JSON。")

    def generate_interview_prep_pack(self, prompt: str) -> Any:
        return self._chat_json(prompt, "你是严谨的面试准备教练，只返回合法 JSON。")

    def stream_interview_prep_pack(self, prompt: str) -> Generator[str, None, None]:
        yield from self._chat_json_stream(prompt, "你是严谨的面试准备教练，只返回合法 JSON。")

    def extract_evidence_candidates(self, prompt: str) -> Any:
        return self._chat_json(prompt, "你是严谨的求职素材抽取引擎，只返回合法 JSON。")

    def select_evidence_for_context(self, prompt: str) -> Any:
        return self._chat_json(prompt, "你是严谨的求职素材检索引擎，只返回合法 JSON。")


def provider_for_config(config: AiEngineConfig) -> AiProvider:
    if config.app_env == "production" and config.provider in {"mock", "mock-fail", "mock-invalid"}:
        raise ValueError("production must not use mock AI provider")
    if config.app_env == "production" and not config.api_key:
        raise ValueError("production AI provider requires an API key")
    if config.app_env == "production" and config.output_mode != "strict":
        raise ValueError("production AI provider requires strict output mode")
    if config.provider == "mock":
        return MockProvider(config)
    if config.provider == "mock-fail":
        return FailingMockProvider(config)
    if config.provider == "mock-invalid":
        return InvalidMockProvider(config)
    return OpenAICompatibleProvider(config)
