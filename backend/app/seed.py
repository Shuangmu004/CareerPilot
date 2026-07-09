from pathlib import Path

from .schemas import (
    Application,
    ApplicationStatus,
    BasicInfo,
    EducationItem,
    ExperienceItem,
    JobOpportunity,
    ProjectItem,
    Resume,
    ResumeContent,
    TemplateSettings,
)
from .store import BaseStore, JsonStore, choose_store
from .ai_engine import _env, _load_dotenv


SAMPLE_JD = """我们正在寻找一名 AI 应用全栈开发工程师，负责构建面向用户的 AI Web 产品。
要求熟悉 React、Python、FastAPI、数据库建模、LLM API 集成和 PDF/文档处理。
候选人需要能够把 AI 能力拆成可控工作流，重视工程质量、用户体验和可维护性。
有 Prompt 设计、结构化输出校验、Playwright 或自动化测试经验者优先。"""


def sample_resume_content() -> ResumeContent:
    return ResumeContent(
        basic=BasicInfo(
            name="林知远",
            role="AI 应用全栈开发工程师",
            email="lin@example.com",
            phone="138 0000 0000",
            location="上海",
            links=["github.com/linzy"],
        ),
        summary="具备前后端 Web 开发与 AI 应用落地经验，熟悉 React、Python、FastAPI 和数据库建模。",
        education=[
            EducationItem(
                school="某某大学",
                degree="本科",
                major="软件工程",
                start_date="2021.09",
                end_date="2025.06",
            )
        ],
        experience=[
            ExperienceItem(
                company="某科技公司",
                role="前端开发实习生",
                start_date="2025.06",
                end_date="2025.09",
                bullets=[
                    "负责后台管理系统的列表、表单和权限页面开发。",
                    "参与接口联调和性能优化，将核心页面首屏渲染时间降低 32%。",
                ],
            )
        ],
        projects=[
            ProjectItem(
                name="CareerPilot",
                role="全栈开发",
                start_date="2026.03",
                end_date="2026.06",
                bullets=[
                    "设计 AI 求职工作台，支持 JD 分析、简历优化建议和 PDF 导出。",
                    "将简历抽象为结构化 JSON，分离内容生成与版式渲染。",
                ],
            )
        ],
        skills=["React", "JavaScript", "Python", "FastAPI", "LLM API", "Playwright", "PDF"],
    )


def seed_if_empty(store: BaseStore) -> None:
    dotenv = _load_dotenv()
    app_env = (_env("APP_ENV", dotenv) or _env("ENV", dotenv) or "local").lower()
    if app_env == "production":
        return

    state = store.load()
    if state.resumes or state.jobs:
        return

    resume = Resume(
        title="基础简历",
        content=sample_resume_content(),
        template_settings=TemplateSettings(),
    )
    job = JobOpportunity(
        company="Nova AI",
        role="AI 应用全栈开发工程师",
        source_url="https://example.com/jobs/ai-fullstack",
        description=SAMPLE_JD,
    )
    application = Application(job_id=job.id, status=ApplicationStatus.saved)
    state.resumes.append(resume)
    state.jobs.append(job)
    state.applications.append(application)
    store.save(state)


def default_store() -> BaseStore:
    dotenv = _load_dotenv()
    data_path_value = _env("CAREERPILOT_JSON_PATH", dotenv)
    data_path = Path(data_path_value) if data_path_value else Path(__file__).resolve().parents[1] / "data" / "careerpilot.json"
    store = choose_store(data_path)
    seed_if_empty(store)
    return store
