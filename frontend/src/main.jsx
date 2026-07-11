import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import "./styles.css";

const API = import.meta.env.VITE_API_URL || "/api";
const ACTIVE_TASK_IDS_KEY = "careerpilot.activeTaskIds";
const PAGE_BACKEND_ENDPOINTS = {
  bulkAnalyzeJobs: "/jobs/bulk-analyze",
  archiveJob: "/archive",
  restoreJob: "/restore",
  copyVersion: "/copy",
  renameVersion: "/rename",
  rollbackVersion: "/rollback",
  retryMatchReport: "/retry",
  applicationEvents: "/events",
  configHealth: "/config/health",
  extractEvidenceCandidates: "/evidence-candidates/extract",
  streamStrategyReports: "/strategy-reports/stream",
  streamInterviewPrepPacks: "/interview-prep-packs/stream",
};
const TABS = [
  { id: "Dashboard", label: "总览", hint: "进展与待办" },
  { id: "Profile", label: "\u4e2a\u4eba", hint: "\u8d44\u4ea7\u4e0e\u5f85\u529e" },
  { id: "Jobs", label: "岗位", hint: "JD 分析" },
  { id: "Resume Studio", label: "简历工作台", hint: "编辑与导出" },
  { id: "Strategy", label: "策略", hint: "AI 决策" },
  { id: "Evidence", label: "素材", hint: "真实证据" },
  { id: "Applications", label: "投递", hint: "状态管道" },
  { id: "Settings", label: "设置", hint: "本地配置" },
];
const TAB_HASH = {
  "#dashboard": "Dashboard",
  "#profile": "Profile",
  "#jobs": "Jobs",
  "#resume-studio": "Resume Studio",
  "#strategy": "Strategy",
  "#evidence": "Evidence",
  "#applications": "Applications",
  "#settings": "Settings",
};
const TAB_TO_HASH = Object.fromEntries(Object.entries(TAB_HASH).map(([hash, tab]) => [tab, hash]));
const APPLICATION_COLUMNS = ["saved", "ready-to-apply", "applied", "interview", "offer", "rejected", "archived"];
const STATUS_LABELS = {
  saved: "已收藏",
  "ready-to-apply": "待投递",
  applied: "已投递",
  interview: "面试中",
  offer: "已 offer",
  rejected: "已拒绝",
  archived: "已归档",
  active: "启用",
  pending: "待处理",
  queued: "排队中",
  running: "运行中",
  succeeded: "已完成",
  cancelled: "已取消",
  stale: "已过期",
  accepted: "已接受",
  superseded: "已替换",
  completed: "已完成",
  failed: "失败",
  "status-change": "状态变更",
  "follow-up": "跟进",
  note: "备注",
  "email-draft": "邮件草稿",
};
const AI_STATUS_LABELS = {
  ai: "AI 生成",
  rules: "历史规则记录",
  fallback: "历史降级记录",
  completed: "已完成",
  failed: "生成失败",
  strict: "严格 AI 模式",
};
const AI_STAGE_LABELS = {
  "queued": "排队中",
  "preparing_context": "准备上下文",
  "cache_lookup": "查询缓存",
  "cache_hit": "缓存命中",
  "calling_model": "调用模型",
  "streaming": "流式生成中",
  "validating_output": "校验输出",
  "saving_result": "保存结果",
  "completed": "已完成",
  "failed": "生成失败",
  "succeeded": "已完成",
  "cancelled": "已取消",
};
const AI_RUN_STAGES = [
  { id: "preparing_context", progress: 12 },
  { id: "queued", progress: 18 },
  { id: "calling_model", progress: 34 },
  { id: "streaming", progress: 58 },
  { id: "validating_output", progress: 76 },
  { id: "saving_result", progress: 90 },
  { id: "succeeded", progress: 100 },
  { id: "failed", progress: 100 },
  { id: "cancelled", progress: 100 },
  { id: "reconnecting", progress: 42 },
];

const EVIDENCE_TYPE_LABELS = {
  "project-evidence": "项目证据",
  "skill-evidence": "技能证据",
  "star-story": "STAR 故事",
  "metric-result": "量化成果",
  "personal-highlight": "个人亮点",
};
const EVIDENCE_SELECT_OPTIONS = Object.entries(EVIDENCE_TYPE_LABELS).map(([value, label]) => ({ value, label }));
const PAGE_ACTION_MATRIX = [
  { page: "Dashboard", actions: ["查看待办", "查看跟进"] },
  { page: "Profile", actions: ["\u67e5\u770b\u7b80\u5386\u7248\u672c", "\u67e5\u770b\u76ee\u6807\u5c97\u4f4d", "\u67e5\u770b\u6295\u9012\u8bb0\u5f55", "\u5904\u7406\u5f85\u529e"] },
  { page: "Jobs", actions: ["保存岗位", "分析 JD", "生成匹配报告", "生成定制版简历"] },
  { page: "Resume Studio", actions: ["保存草稿", "保存版本", "生成 AI 建议", "导出 PDF", "下载导出"] },
  { page: "Strategy", actions: ["生成策略报告", "生成岗位优先级", "生成面试准备包"] },
  { page: "Evidence", actions: ["创建真实素材", "抽取候选素材", "确认候选", "拒绝候选", "查看引用"] },
  { page: "Applications", actions: ["创建投递记录", "更新状态", "查看跟进事件"] },
  { page: "Settings", actions: ["查看上线检查", "查看基础设施"] },
];
const ACTION_FILTERS = [
  { id: "all", label: "全部" },
  { id: "priority", label: "高优先级" },
  { id: "follow-up", label: "跟进" },
  { id: "saved", label: "已收藏" },
];

function labelStatus(value) {
  return STATUS_LABELS[value] || value || "未知";
}

function labelAiStatus(value) {
  return AI_STATUS_LABELS[value] || labelStatus(value);
}

function labelResumeSection(value) {
  const labels = {
    summary: "个人摘要",
    skills: "技能",
    project: "项目经历",
    "projects.0.bullets.0": "项目经历",
    experience: "工作/实习经历",
    "experience.0.bullets.0": "工作/实习经历",
    education: "教育经历",
  };
  return labels[value] || value || "简历内容";
}

function isTerminalTaskStatus(status) {
  return ["succeeded", "failed", "cancelled", "stale"].includes(status);
}

function isTerminalAiRun(run = {}) {
  return ["succeeded", "failed", "cancelled", "completed", "saved"].includes(run.status || run.stage);
}

function getAiRunStageMeta(stage, status) {
  const stageId = stage || status || "queued";
  const normalizedStage = stageId === "completed" || stageId === "saved" ? "succeeded" : stageId;
  const meta = AI_RUN_STAGES.find((item) => item.id === normalizedStage) || AI_RUN_STAGES.find((item) => item.id === "queued");
  return {
    ...meta,
    id: normalizedStage,
    label: AI_STAGE_LABELS[normalizedStage] || labelStatus(normalizedStage),
  };
}

function normalizeTaskAiRun(task = {}, processTranscript = "", workerOnline = true) {
  const reconnecting = Boolean(task.reconnecting);
  const stage = reconnecting ? "reconnecting" : task.stage || task.status || "queued";
  const meta = getAiRunStageMeta(stage, task.status);
  const terminal = isTerminalTaskStatus(task.status);
  return {
    id: task.id,
    source: "task",
    stage: meta.id,
    status: task.status || meta.id,
    progress: task.progress ?? meta.progress,
    message: task.latest_message || task.error_message || formatTaskStage(task, workerOnline),
    delta: processTranscript,
    processTranscript,
    elapsed_ms: task.elapsed_ms || 0,
    reconnecting,
    terminal,
    resultAction: task.status === "succeeded" ? "official_result_pending" : "",
    presentation: terminal ? "official_result_pending" : "generation_progress",
    cache_hit: task.cache_hit,
  };
}

function normalizeStreamAiRun(run = {}, processTranscript = "") {
  const stage = run?.stage || run?.event_type || "queued";
  const meta = getAiRunStageMeta(stage, run?.status);
  const terminal = isTerminalAiRun({ ...run, stage: meta.id });
  return {
    id: run?.run_id || run?.id || "page-stream",
    source: "page-stream",
    stage: meta.id,
    status: terminal ? "succeeded" : run?.status || meta.id,
    progress: run?.progress ?? meta.progress,
    message: run?.message || meta.label,
    delta: run?.delta || "",
    processTranscript,
    elapsed_ms: run?.elapsed_ms || 0,
    reconnecting: false,
    terminal,
    resultAction: terminal ? "official_result_pending" : "",
    presentation: terminal ? "official_result_pending" : "generation_progress",
    cache_hit: run?.cache_hit,
    ["provider"]: run?.provider,
    ["model"]: run?.model,
  };
}

function mergeAiRunEvent(current = {}, event = {}) {
  const next = {
    ...current,
    ...event,
    stage: event.stage || event.event_type || current.stage,
    message: event.message || current.message,
    elapsed_ms: event.elapsed_ms ?? current.elapsed_ms,
  };
  return normalizeStreamAiRun(next, current.processTranscript || "");
}

function formatTaskStage(task = {}, workerOnline = true) {
  if (isTerminalTaskStatus(task.status)) return labelStatus(task.status);
  if (task.status === "queued" && !workerOnline) return "等待 AI worker";
  if (task.status === "queued") return "后台准备中";
  if (task.stage && AI_STAGE_LABELS[task.stage]) return AI_STAGE_LABELS[task.stage];
  if (task.stage) return task.stage;
  if (task.status === "running") return "AI 正在处理";
  return labelStatus(task.status);
}

const FIELD_LABELS = {
  company: "公司",
  role: "岗位",
  description: "岗位描述",
  title: "标题",
  content: "内容",
  name: "姓名",
  email: "邮箱",
  phone: "电话",
  location: "所在地",
  status: "状态",
  score: "分数",
  confidence: "置信度",
  resume_id: "简历",
  resume_version_id: "简历版本",
  target_job_id: "目标岗位",
  job_id: "岗位",
  application_id: "投递记录",
  due_date: "截止日期",
  follow_up_date: "跟进日期",
};

function labelField(loc = []) {
  const key = loc.filter((item) => item !== "body").slice(-1)[0];
  if (typeof key === "number") return `第 ${key + 1} 项`;
  return FIELD_LABELS[key] || key || "字段";
}

function translateValidationMessage(error) {
  const field = labelField(error.loc || []);
  const type = error.type || "";
  const ctx = error.ctx || {};
  if (type === "missing") return `${field}为必填项`;
  if (type === "string_too_short") return `${field}至少填写 ${ctx.min_length || 1} 个字符`;
  if (type === "string_too_long") return `${field}最多填写 ${ctx.max_length} 个字符`;
  if (type === "url_parsing" || type === "url_scheme" || type === "url_type") return `${field}格式不正确，请填写完整的 https:// 链接或留空`;
  if (type === "greater_than_equal") return `${field}不能小于 ${ctx.ge}`;
  if (type === "less_than_equal") return `${field}不能大于 ${ctx.le}`;
  if (type === "enum") return `${field}不是支持的选项`;
  if (type === "date_from_datetime_parsing" || type === "date_parsing") return `${field}日期格式不正确`;
  if (type === "int_parsing" || type === "float_parsing") return `${field}必须是数字`;
  if (type === "list_type") return `${field}必须是列表`;
  if (type === "dict_type" || type === "model_attributes_type") return `${field}格式不正确`;
  return `${field}校验未通过`;
}

function formatApiErrorDetail(detail) {
  if (Array.isArray(detail)) {
    return detail.map(translateValidationMessage).join("；");
  }
  if (typeof detail === "string") return detail;
  return "请求失败";
}

async function request(path, options = {}) {
  const method = (options.method || "GET").toUpperCase();
  const headers = { ...(options.headers || {}) };
  if (options.body !== undefined && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }
  let response;
  try {
    response = await fetch(`${API}${path}`, {
      ...options,
      method,
      headers,
    });
  } catch (error) {
    throw new Error(error.message === "Failed to fetch" ? "后端服务不可访问，请确认 API 服务已启动。" : error.message);
  }
  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: response.statusText }));
    throw new Error(formatApiErrorDetail(error.detail));
  }
  return response.json();
}

async function streamRequest(path, body, onEvent) {
  const response = await fetch(`${API}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body || {}),
  });
  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: response.statusText }));
    throw new Error(formatApiErrorDetail(error.detail));
  }
  if (!response.body) {
    throw new Error("当前浏览器不支持流式响应，请使用回退同步重试。");
  }
  const reader = response.body.getReader();
  const decoder = new TextDecoder("utf-8");
  let buffer = "";
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const chunks = buffer.split("\n\n");
    buffer = chunks.pop() || "";
    for (const chunk of chunks) {
      const dataLine = chunk.split("\n").find((line) => line.startsWith("data: "));
      if (!dataLine) continue;
      const event = JSON.parse(dataLine.slice(6));
      onEvent(event);
      if (event.event_type === "error") {
        throw new Error(event.message || "AI 流式生成失败，请使用回退同步重试。");
      }
    }
  }
}

const emptyJob = {
  company: "",
  role: "",
  source_url: "",
  description: "",
};

const blankResumePayload = {
  title: "我的简历",
  content: {
    basic: {
      name: "姓名",
      role: "目标岗位",
      email: "",
      phone: "",
      location: "",
      links: [],
    },
    summary: "用 2-3 句话概括你的目标方向、核心能力和最能支撑岗位匹配的项目结果。",
    education: [],
    internships: [],
    experience: [],
    projects: [],
    additional_experience: [],
    skills: [],
  },
  template_settings: {
    template: "modern",
    template_id: "",
    density: "standard",
    accent_color: "#146c94",
    visible_sections: {
      skills: true,
      education: true,
      internships: true,
      experience: true,
      projects: true,
      additional_experience: true,
    },
  },
};

const RESUME_SECTION_LABELS = {
  skills: "技能",
  education: "教育背景",
  internships: "实习经历",
  experience: "工作经历",
  projects: "项目经历",
  additional_experience: "其他经历",
};
const RESUME_SECTION_ORDER = ["skills", "education", "internships", "experience", "projects", "additional_experience"];
const RESUME_EDITOR_TABS = [
  { key: "basic", label: "个人信息" },
  { key: "education", label: "教育背景" },
  { key: "internships", label: "实习经历" },
  { key: "experience", label: "工作经历" },
  { key: "projects", label: "项目经历" },
  { key: "additional_experience", label: "其他经历" },
  { key: "skills", label: "个人技能" },
  { key: "settings", label: "模板设置" },
];
const RESUME_TEMPLATES = [
  {
    id: "sysu-technical",
    name: "中文技术岗精简版",
    description: "参考中文技术简历的单列 A4 结构，适合后端、AI、工程实习和校招场景。",
    tags: ["推荐", "中文技术岗", "一列", "可多页"],
    recommended: true,
    previewClass: "technical",
    defaultSettings: { accent_color: "#315b26", density: "compact" },
  },
  {
    id: "classic-sidebar",
    name: "经典侧栏版",
    description: "保留原有左右分栏模板，适合信息较少、希望突出联系方式和技能的简历。",
    tags: ["经典", "侧栏", "一页优先"],
    recommended: false,
    previewClass: "classic",
    defaultSettings: { accent_color: "#146c94", density: "standard" },
  },
];

function resolveResumeTemplate(templateId) {
  return RESUME_TEMPLATES.find((template) => template.id === templateId) || RESUME_TEMPLATES.find((template) => template.id === "classic-sidebar") || RESUME_TEMPLATES[0];
}

function sanitizeList(value) {
  return Array.isArray(value) ? value : [];
}

function normalizeBullets(value) {
  return sanitizeList(value).filter(Boolean);
}

function normalizeResumeContent(content = {}) {
  const basic = content.basic || {};
  return {
    ...content,
    basic: {
      name: basic.name || "求职者",
      role: basic.role || "目标岗位",
      email: basic.email || "",
      phone: basic.phone || "",
      location: basic.location || "",
      links: sanitizeList(basic.links),
    },
    summary: content.summary || "",
    education: sanitizeList(content.education).map((item) => ({
      date: item.date || item.period || "",
      school: item.school || item.name || "",
      major: item.major || "",
      degree: item.degree || "",
      description: item.description || "",
    })),
    internships: sanitizeList(content.internships).map((item) => ({
      date: item.date || item.period || "",
      organization: item.organization || item.company || "",
      role: item.role || "",
      description: item.description || "",
      bullets: normalizeBullets(item.bullets),
    })),
    experience: sanitizeList(content.experience).map((item) => ({
      date: item.date || item.period || "",
      company: item.company || item.organization || "",
      role: item.role || "",
      description: item.description || "",
      bullets: normalizeBullets(item.bullets),
    })),
    projects: sanitizeList(content.projects).map((item) => ({
      date: item.date || item.period || "",
      name: item.name || item.title || "",
      role: item.role || "",
      tech_stack: item.tech_stack || item.techStack || "",
      description: item.description || "",
      bullets: normalizeBullets(item.bullets),
    })),
    additional_experience: sanitizeList(content.additional_experience).map((item) => ({
      date: item.date || item.period || "",
      title: item.title || item.name || "",
      organization: item.organization || item.company || "",
      role: item.role || "",
      description: item.description || "",
      bullets: normalizeBullets(item.bullets),
    })),
    skills: sanitizeList(content.skills),
  };
}

function normalizeResumeDraft(resume) {
  const templateSettings = resume?.template_settings || {};
  const visibleSections = templateSettings.visible_sections || {};
  return {
    ...resume,
    content: normalizeResumeContent(resume?.content || {}),
    template_settings: {
      ...templateSettings,
      template_id: templateSettings.template_id || "",
      density: templateSettings.density || "standard",
      accent_color: templateSettings.accent_color || "#146c94",
      visible_sections: Object.fromEntries(RESUME_SECTION_ORDER.map((section) => [section, visibleSections[section] !== false])),
      section_order: sanitizeList(templateSettings.section_order).length ? templateSettings.section_order : RESUME_SECTION_ORDER,
    },
  };
}

function isStarterResumeContent(content = {}) {
  const normalized = normalizeResumeContent(content);
  return (
    ["", "姓名", "求职者"].includes(normalized.basic.name) &&
    ["", "目标岗位"].includes(normalized.basic.role) &&
    !normalized.education.length &&
    !normalized.internships.length &&
    !normalized.experience.length &&
    !normalized.projects.length &&
    !normalized.additional_experience.length &&
    !normalized.skills.length
  );
}

function buildTechnicalTemplateSampleContent(content = {}) {
  const base = normalizeResumeContent(content);
  return {
    ...base,
    basic: {
      ...base.basic,
      name: base.basic.name && base.basic.name !== "姓名" ? base.basic.name : "求职者",
      role: base.basic.role && base.basic.role !== "目标岗位" ? base.basic.role : "后端开发",
      email: base.basic.email || "candidate@example.com",
      phone: base.basic.phone || "13800000000",
      location: base.basic.location || "广东",
      links: base.basic.links.length ? base.basic.links : ["github.com/candidate-dev"],
    },
    summary: "具备 Java、Spring Boot、Redis、MySQL 与 AI 应用项目经验，关注高并发架构、数据一致性、任务编排与工程化落地。",
    education: [
      { date: "2023.09 - 至今", school: "某大学", major: "计算机相关专业", degree: "学士学位", description: "" },
    ],
    internships: [
      {
        date: "2026.03 - 2026.05",
        organization: "某内容科技公司",
        role: "后端开发",
        description: "面向新闻生产的 AI 辅助平台，覆盖资讯汇聚、选题策划、编辑写稿、审核流转与个人知识库，实现从线索入库到稿件定稿的线上化协作。",
        bullets: [
          "资讯汇聚：外部入库接口、信源与 URL 去重、信源归一、异步五维 AI 评分与可信度/存疑点/推荐角度落库。",
          "编辑写稿：支持多载体稿件生成、AI 初稿续写、规则化静默建议、提交前校验、合规词库、版本与自动保存。",
          "AI 增强：接入个人知识库上传与写稿检索，沉淀 Prompt 模板；审核流程支持多级审核待办、留痕与异步 AI 预审摘要。",
        ],
      },
    ],
    experience: base.experience,
    projects: [
      {
        date: "2025.07 - 2025.10",
        name: "高并发业务平台",
        role: "后端开发",
        tech_stack: "Spring Boot、ShardingSphere、Redis、Redisson、Kafka、MySQL",
        description: "面向高并发库存扣减场景，基于多级缓存、异步下单与分库分表架构，解决库存扣减、数据一致性及超卖问题。",
        bullets: [
          "分库分表与路由优化：采用基因法生成订单号，保证用户与订单维度的 Sharding 路由一致性。",
          "多级缓存与防超卖：搭建 Caffeine + Redis + MySQL 多级缓存架构，通过 Lua 脚本实现 Redis 校验、扣减与锁座。",
          "细粒度并发控制：基于 AOP + Redisson 封装分布式锁组件，采用本地锁与分布式锁组合策略缓解热点竞争。",
          "异步削峰与最终一致性：引入 Kafka 改造为异步落库，设计消息记录表、定时对账与补偿机制。",
        ],
      },
      {
        date: "2025.12 - 2026.03",
        name: "智能体应用平台",
        role: "后端开发",
        tech_stack: "Spring Boot、Spring AI、pgvector、PostgreSQL、OSS",
        description: "基于 Spring Boot 与 Spring AI 集成大模型能力，构建支持多 Agent 任务编排、工具调用、长期记忆及多模态输入的智能体应用。",
        bullets: [
          "多模态输入与流式交互：支持图片 URL 多模态输入，基于 SSE 流式输出，并持久化会话与消息历史。",
          "图片稳定性治理：设计搜图、规则过滤、OSS 转存、视觉模型核验流水线，降低无关低质图答复概率。",
          "多 Agent 编排架构：基于 ReAct 实现工具调用闭环，复杂任务按分类、分解、执行调度、审查、合成进行编排。",
          "长期记忆与 RAG：依托 pgvector 搭建语义与画像记忆库，引入 HyDE 与多查询改写增强召回率。",
        ],
      },
    ],
    additional_experience: base.additional_experience,
    skills: [
      "Java/JUC",
      "Spring Boot",
      "MySQL",
      "Redis",
      "Kafka",
      "Docker",
      "Linux",
      "Spring AI",
      "RAG",
      "Tool Calling",
    ],
  };
}

function App() {
  const [active, setActive] = useState(TAB_HASH[window.location.hash] || "Dashboard");
  const [jobs, setJobs] = useState([]);
  const [resumes, setResumes] = useState([]);
  const [versions, setVersions] = useState([]);
  const [applications, setApplications] = useState([]);
  const [suggestions, setSuggestions] = useState([]);
  const [exports, setExports] = useState([]);
  const [matchReports, setMatchReports] = useState([]);
  const [strategyReports, setStrategyReports] = useState([]);
  const [jobPriorityScores, setJobPriorityScores] = useState([]);
  const [interviewPrepPacks, setInterviewPrepPacks] = useState([]);
  const [evidenceItems, setEvidenceItems] = useState([]);
  const [evidenceCandidates, setEvidenceCandidates] = useState([]);
  const [selectedEvidenceId, setSelectedEvidenceId] = useState("");
  const [evidenceUsage, setEvidenceUsage] = useState([]);
  const [dashboard, setDashboard] = useState(null);
  const [initializingDashboard, setInitializingDashboard] = useState(true);
  const [configStatus, setConfigStatus] = useState(null);
  const [configHealth, setConfigHealth] = useState(null);
  const [message, setMessage] = useState("");
  const [operationBusy, setOperationBusy] = useState("");
  const [activeTasks, setActiveTasks] = useState([]);
  const [lastEventId, setLastEventId] = useState({});
  const [taskStreamRetryTick, setTaskStreamRetryTick] = useState(0);
  const taskStreamRetryRef = useRef({});
  const [typewriterQueue, setTypewriterQueue] = useState({});
  const [typewriterText, setTypewriterText] = useState({});
  const [resultFocus, setResultFocus] = useState(null);

  async function loadResource(path, setter, fallback) {
    try {
      const data = await request(path);
      setter(data);
      return data;
    } catch (error) {
      if (fallback !== undefined) {
        setter(fallback);
      }
      setMessage((current) => current || `初始化部分接口加载失败：${path}：${error.message}`);
      return fallback;
    }
  }

  async function loadDashboardCriticalData() {
    await Promise.allSettled([
      loadResource("/jobs", setJobs, []),
      loadResource("/resumes", setResumes, []),
      loadResource("/resume-versions", setVersions, []),
      loadResource("/applications", setApplications, []),
      loadResource("/match-reports", setMatchReports, []),
      loadResource("/dashboard", setDashboard, null),
      loadResource("/ai-tasks", reconcileActiveTasks, []),
    ]);
  }

  async function loadSecondaryStartupData() {
    await Promise.allSettled([
      loadResource("/suggestions", setSuggestions, []),
      loadResource("/pdf-exports", setExports, []),
      loadResource("/strategy-reports", setStrategyReports, []),
      loadResource("/job-priority-scores", setJobPriorityScores, []),
      loadResource("/interview-prep-packs", setInterviewPrepPacks, []),
      loadResource(
        "/evidence-items",
        (items) => {
          setEvidenceItems(items);
          if (!selectedEvidenceId && items[0]) {
            setSelectedEvidenceId(items[0].id);
          }
        },
        []
      ),
      loadResource("/evidence-candidates", setEvidenceCandidates, []),
      loadResource("/config/status", setConfigStatus, null),
      loadResource(PAGE_BACKEND_ENDPOINTS.configHealth, setConfigHealth, null),
    ]);
  }

  async function bootstrapLoadAll() {
    try {
      await loadDashboardCriticalData();
    } finally {
      setInitializingDashboard(false);
    }
    loadSecondaryStartupData();
  }

  async function refreshDashboardData() {
    await loadResource("/dashboard", setDashboard, null);
  }

  async function refreshJobsData() {
    await Promise.allSettled([
      loadResource("/jobs", setJobs, []),
      loadResource("/match-reports", setMatchReports, []),
      refreshDashboardData(),
    ]);
  }

  async function refreshMatchReportsData() {
    await loadResource("/match-reports", setMatchReports, []);
  }

  async function refreshResumeData() {
    await Promise.allSettled([
      loadResource("/resumes", setResumes, []),
      loadResource("/resume-versions", setVersions, []),
      loadResource("/suggestions", setSuggestions, []),
      loadResource("/pdf-exports", setExports, []),
    ]);
  }

  async function refreshApplicationsData() {
    await Promise.allSettled([
      loadResource("/applications", setApplications, []),
      refreshDashboardData(),
    ]);
  }

  async function refreshStrategyData() {
    await Promise.allSettled([
      loadResource("/strategy-reports", setStrategyReports, []),
      loadResource("/job-priority-scores", setJobPriorityScores, []),
      loadResource("/interview-prep-packs", setInterviewPrepPacks, []),
    ]);
  }

  async function refreshStrategyReportsData() {
    await loadResource("/strategy-reports", setStrategyReports, []);
  }

  async function refreshJobPriorityScoresData() {
    await loadResource("/job-priority-scores", setJobPriorityScores, []);
  }

  async function refreshInterviewPrepPacksData() {
    await loadResource("/interview-prep-packs", setInterviewPrepPacks, []);
  }

  async function refreshEvidenceItemsData() {
    await loadResource(
      "/evidence-items",
      (items) => {
        setEvidenceItems(items);
        if (!selectedEvidenceId && items[0]) {
          setSelectedEvidenceId(items[0].id);
        }
      },
      []
    );
  }

  async function refreshEvidenceCandidatesData() {
    await loadResource("/evidence-candidates", setEvidenceCandidates, []);
  }

  async function refreshEvidenceData() {
    await Promise.allSettled([
      refreshEvidenceItemsData(),
      refreshEvidenceCandidatesData(),
    ]);
  }

  async function refreshRuntimeStatus() {
    await Promise.allSettled([
      loadResource("/config/status", setConfigStatus, null),
      loadResource(PAGE_BACKEND_ENDPOINTS.configHealth, setConfigHealth, null),
    ]);
  }

  async function refreshTaskData() {
    await loadResource("/ai-tasks", reconcileActiveTasks, []);
  }

  async function refreshTaskResultTarget(target) {
    if (target.tab === "Jobs") {
      await refreshJobsData();
      return;
    }
    if (target.tab === "Resume Studio") {
      await refreshResumeData();
      return;
    }
    if (target.tab === "Strategy") {
      await refreshStrategyData();
      return;
    }
    if (target.tab === "Evidence") {
      await refreshEvidenceData();
      return;
    }
    if (target.tab === "Applications") {
      await refreshApplicationsData();
      return;
    }
    await refreshDashboardData();
  }

  function reconcileActiveTasks(tasks) {
    const persisted = JSON.parse(localStorage.getItem(ACTIVE_TASK_IDS_KEY) || "[]");
    const visible = tasks.filter((task) => persisted.includes(task.id) || !isTerminalTaskStatus(task.status)).slice(0, 8);
    setActiveTasks(visible);
    localStorage.setItem(ACTIVE_TASK_IDS_KEY, JSON.stringify(visible.map((task) => task.id)));
  }

  async function refreshTask(taskId) {
    try {
      const task = await request(`/ai-tasks/${taskId}`);
      setActiveTasks((current) => {
        const exists = current.some((item) => item.id === task.id);
        return exists
          ? current.map((item) => {
              if (item.id !== task.id) return item;
              const existing = item;
              return {
                ...existing,
                ...task,
                stage: task.stage || existing?.stage,
                progress: task.progress ?? existing?.progress,
                latest_message: task.latest_message || existing?.latest_message,
                reconnecting: task.reconnecting ?? existing?.reconnecting,
              };
            })
          : [task, ...current].slice(0, 8);
      });
      return task;
    } catch (error) {
      setMessage(error.message);
      return null;
    }
  }

  async function submitAiTask(payload) {
    const optimisticId = `local-${Date.now()}-${Math.random().toString(16).slice(2)}`;
    const optimisticTask = {
      id: optimisticId,
      task_type: payload.task_type,
      status: "queued",
      stage: "queued",
      progress: 0,
      summary: payload.summary,
      latest_message: "正在提交生成请求。",
      client_pending: true,
      can_cancel: false,
    };
    setActiveTasks((current) => [optimisticTask, ...current].slice(0, 8));
    const response = await request("/ai-tasks", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    const queuedTask = {
      ...optimisticTask,
      id: response.task_id,
      status: response.status || "queued",
      latest_message: response.deduped ? "已有相同内容正在生成。" : "已进入后台生成。",
      client_pending: false,
    };
    setActiveTasks((current) => {
      const withoutOptimistic = current.filter((task) => task.id !== optimisticId && task.id !== response.task_id);
      return [queuedTask, ...withoutOptimistic].slice(0, 8);
    });
    refreshTask(response.task_id);
    setMessage(response.deduped ? "已有相同内容正在生成，已同步到当前工作区。" : "AI 已开始生成，可在当前页面查看进度。");
    return queuedTask;
  }

  async function handleViewTaskResult(task) {
    const result = await request(`/ai-tasks/${task.id}/result`);
    const target = taskResultTarget(task, result);
    setMessage(formatTaskResultSummary(task, result));
    await refreshTaskResultTarget(target);
    setResultFocus({ ...target, nonce: Date.now() });
    switchTab(target.tab);
    scheduleScrollToResultTarget(target);
  }

  useEffect(() => {
    bootstrapLoadAll().catch((error) => setMessage(error.message));
  }, []);

  useEffect(() => {
    if (active === "Settings") {
      refreshRuntimeStatus().catch((error) => setMessage(error.message));
    }
  }, [active]);

  useEffect(() => {
    localStorage.setItem(ACTIVE_TASK_IDS_KEY, JSON.stringify(activeTasks.map((task) => task.id)));
  }, [activeTasks]);

  useEffect(() => {
    let disposed = false;
    const retryTimers = [];
    const sources = activeTasks
      .filter((task) => !task.client_pending && !isTerminalTaskStatus(task.status))
      .map((task) => {
        const after = lastEventId[task.id] ? `?after=${encodeURIComponent(lastEventId[task.id])}` : "";
        const source = new EventSource(`${API}/ai-tasks/${task.id}/events${after}`);
        source.onmessage = (event) => handleTaskEvent(task.id, event);
        source.addEventListener("task", (event) => handleTaskEvent(task.id, event));
        source.addEventListener("token", (event) => handleTaskEvent(task.id, event));
        source.addEventListener("snapshot", (event) => handleTaskEvent(task.id, event));
        source.onerror = () => {
          source.close();
          if (disposed) return;
          taskStreamRetryRef.current[task.id] = (taskStreamRetryRef.current[task.id] || 0) + 1;
          const retryCount = taskStreamRetryRef.current[task.id];
          setActiveTasks((current) => current.map((item) => (
            item.id === task.id
              ? {
                  ...item,
                  reconnecting: !navigator.onLine,
                  latest_message: navigator.onLine ? item.latest_message : "网络已断开，恢复后会继续读取任务事件。",
                }
              : item
          )));
          const delay = navigator.onLine ? Math.min(12000, 1800 * retryCount) : 6000;
          const timer = window.setTimeout(() => {
            if (!disposed && !isTerminalTaskStatus(task.status)) {
              setTaskStreamRetryTick((current) => current + 1);
            }
          }, delay);
          retryTimers.push(timer);
        };
        return source;
      });
    return () => {
      disposed = true;
      sources.forEach((source) => source.close());
      retryTimers.forEach((timer) => window.clearTimeout(timer));
    };
  }, [activeTasks.map((task) => `${task.id}:${task.status}`).join("|"), taskStreamRetryTick]);

  useEffect(() => {
    const timer = window.setInterval(() => {
      setTypewriterQueue((current) => {
        const nextQueue = { ...current };
        const nextText = {};
        let changed = false;
        Object.entries(nextQueue).forEach(([taskId, queue]) => {
          if (!queue?.length) return;
          const [first, ...rest] = queue;
          const char = first.slice(0, 1);
          const remaining = first.slice(1);
          nextQueue[taskId] = remaining ? [remaining, ...rest] : rest;
          nextText[taskId] = char;
          changed = true;
        });
        if (changed) {
          setTypewriterText((text) => {
            const merged = { ...text };
            Object.entries(nextText).forEach(([taskId, char]) => {
              merged[taskId] = `${merged[taskId] || ""}${char}`;
            });
            return merged;
          });
        }
        return changed ? nextQueue : current;
      });
    }, 26);
    return () => window.clearInterval(timer);
  }, []);

  function handleTaskEvent(taskId, event) {
    if (event.lastEventId) {
      setLastEventId((current) => ({ ...current, [taskId]: event.lastEventId }));
    }
    taskStreamRetryRef.current[taskId] = 0;
    const data = JSON.parse(event.data || "{}");
    const terminal = isTerminalTaskStatus(data.status);
    if (data.delta && !terminal) {
      setTypewriterQueue((current) => ({ ...current, [taskId]: [...(current[taskId] || []), data.delta] }));
    }
    if (terminal) {
      setTypewriterQueue((current) => {
        if (!current[taskId]) return current;
        const next = { ...current };
        delete next[taskId];
        return next;
      });
      setTypewriterText((current) => {
        if (!current[taskId]) return current;
        const next = { ...current };
        delete next[taskId];
        return next;
      });
    }
    setActiveTasks((current) => current.map((task) => (
      task.id === taskId
        ? {
            ...task,
            status: data.status || task.status,
            stage: data.stage || task.stage,
            progress: data.progress ?? task.progress,
            latest_message: data.message || task.latest_message,
            reconnecting: false,
          }
        : task
    )));
    if (terminal) {
      refreshTask(taskId);
    }
  }

  function switchTab(tabId) {
    setActive(tabId);
    window.history.replaceState(null, "", TAB_TO_HASH[tabId] || "#dashboard");
  }

  function openWorkflowPage(tabId) {
    switchTab(tabId);
  }

  function openResumeVersionsResult() {
    const target = { tab: "Resume Studio", anchor: "resume-versions-result" };
    setResultFocus({ ...target, nonce: Date.now() });
    switchTab(target.tab);
    scheduleScrollToResultTarget(target);
  }

  async function createBlankResume() {
    setOperationBusy("createBlankResume");
    try {
      await request("/resumes", { method: "POST", body: JSON.stringify(blankResumePayload) });
      await refreshResumeData();
      setMessage("空白简历已创建，可以开始编辑。");
      switchTab("Resume Studio");
    } catch (error) {
      setMessage(error.message);
    } finally {
      setOperationBusy("");
    }
  }

  const selectedResume = resumes[0];

  return (
    <div className="app-shell immersive-shell">
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-mark">CP</span>
          <div>
            <p className="eyebrow">CareerPilot</p>
            <h1>AI 求职工作台</h1>
          </div>
        </div>
        <nav className="nav-list">
          {TABS.map((tab) => (
            <button className={active === tab.id ? "active" : ""} key={tab.id} onClick={() => switchTab(tab.id)}>
              <span>{tab.label}</span>
              <small>{tab.hint}</small>
            </button>
          ))}
        </nav>
      </aside>

      <main className="workspace immersive-war-room">
        <div className="workspace-topbar">
          {message ? (
            <div className="notice" role="status">
              <span>{message}</span>
              <button className="ghost small" onClick={() => setMessage("")}>关闭</button>
            </div>
          ) : (
            <div className="notice idle" role="status">
              <span>已同步</span>
            </div>
          )}
          <ActivityStatus
            tasks={activeTasks}
            typewriterText={typewriterText}
            workerOnline={Boolean(configHealth?.ai_runtime?.tasks?.worker?.online)}
            onCancel={async (task) => {
              await request(`/ai-tasks/${task.id}/cancel`, { method: "POST" });
              await refreshTask(task.id);
            }}
            onRetry={async (task) => {
              const response = await request(`/ai-tasks/${task.id}/retry`, { method: "POST" });
              await refreshTask(response.task_id);
            }}
            onViewResult={handleViewTaskResult}
            onDismiss={async (task) => {
              setActiveTasks((current) => current.filter((item) => item.id !== task.id));
              await request(`/ai-tasks/${task.id}`, { method: "DELETE" });
            }}
          />
        </div>
        {active === "Dashboard" && (
          <Dashboard
            dashboard={dashboard}
            jobs={jobs}
            resumes={resumes}
            applications={applications}
            matchReports={matchReports}
            versions={versions}
            loading={initializingDashboard}
            onOpenPage={openWorkflowPage}
          />
        )}
        {active === "Profile" && (
          <Profile
            resumes={resumes}
            versions={versions}
            jobs={jobs}
            applications={applications}
            matchReports={matchReports}
            dashboard={dashboard}
            onOpenPage={openWorkflowPage}
          />
        )}
        {active === "Jobs" && (
          <Jobs
            jobs={jobs}
            resumes={resumes}
            versions={versions}
            matchReports={matchReports}
            applications={applications}
            reload={refreshJobsData}
            refreshMatchReportsData={refreshMatchReportsData}
            refreshResumeData={refreshResumeData}
            setJobs={setJobs}
            setMatchReports={setMatchReports}
            onOpenResumeVersions={openResumeVersionsResult}
            switchTab={switchTab}
            setMessage={setMessage}
            submitAiTask={submitAiTask}
            resultFocus={resultFocus}
          />
        )}
        {active === "Resume Studio" && selectedResume && (
          <ResumeStudio
            resume={selectedResume}
            jobs={jobs}
            versions={versions}
            suggestions={suggestions}
            exports={exports}
            reload={refreshResumeData}
            setMessage={setMessage}
            operationBusy={operationBusy}
            setOperationBusy={setOperationBusy}
            submitAiTask={submitAiTask}
            resultFocus={resultFocus}
          />
        )}
        {active === "Resume Studio" && !selectedResume && (
          <EmptyState title="还没有简历" description="创建第一份结构化简历后，就可以编辑、预览、保存版本并导出 PDF。">
            <button disabled={operationBusy === "createBlankResume"} onClick={createBlankResume}>
              {operationBusy === "createBlankResume" ? "创建中..." : "创建空白简历"}
            </button>
          </EmptyState>
        )}
        {active === "Strategy" && (
          <Strategy
            jobs={jobs}
            resumes={resumes}
            versions={versions}
            applications={applications}
            strategyReports={strategyReports}
            jobPriorityScores={jobPriorityScores}
            interviewPrepPacks={interviewPrepPacks}
            reload={refreshStrategyData}
            refreshStrategyReportsData={refreshStrategyReportsData}
            refreshJobPriorityScoresData={refreshJobPriorityScoresData}
            refreshInterviewPrepPacksData={refreshInterviewPrepPacksData}
            setStrategyReports={setStrategyReports}
            setJobPriorityScores={setJobPriorityScores}
            setInterviewPrepPacks={setInterviewPrepPacks}
            setMessage={setMessage}
            submitAiTask={submitAiTask}
            resultFocus={resultFocus}
          />
        )}
        {active === "Evidence" && (
          <Evidence
            evidenceItems={evidenceItems}
            evidenceCandidates={evidenceCandidates}
            selectedEvidenceId={selectedEvidenceId}
            setSelectedEvidenceId={setSelectedEvidenceId}
            evidenceUsage={evidenceUsage}
            setEvidenceUsage={setEvidenceUsage}
            reload={refreshEvidenceData}
            refreshEvidenceItemsData={refreshEvidenceItemsData}
            refreshEvidenceCandidatesData={refreshEvidenceCandidatesData}
            setEvidenceItems={setEvidenceItems}
            setEvidenceCandidates={setEvidenceCandidates}
            setMessage={setMessage}
            operationBusy={operationBusy}
            setOperationBusy={setOperationBusy}
            submitAiTask={submitAiTask}
          />
        )}
        {active === "Applications" && (
          <Applications
            jobs={jobs}
            versions={versions}
            applications={applications}
            reload={refreshApplicationsData}
            setApplications={setApplications}
            setMessage={setMessage}
            operationBusy={operationBusy}
            setOperationBusy={setOperationBusy}
          />
        )}
        {active === "Settings" && (
          <Settings
            configStatus={configStatus}
            configHealth={configHealth}
            reload={refreshRuntimeStatus}
            setMessage={setMessage}
            operationBusy={operationBusy}
            setOperationBusy={setOperationBusy}
          />
        )}
      </main>
    </div>
  );
}

function ActivityStatus({ tasks, typewriterText, workerOnline, onCancel, onRetry, onViewResult, onDismiss }) {
  const runningCount = tasks.filter((task) => !isTerminalTaskStatus(task.status)).length;
  const doneCount = tasks.filter((task) => task.status === "succeeded").length;
  const failedCount = tasks.filter((task) => task.status === "failed").length;
  const summary = runningCount
    ? `AI 正在处理 ${runningCount} 项`
    : failedCount
      ? `${failedCount} 项需要处理`
      : doneCount
        ? `${doneCount} 项结果已保存`
        : "后台无生成";

  return (
    <details className="activity-status">
      <summary>
        <span className={runningCount ? "activity-dot running" : failedCount ? "activity-dot failed" : "activity-dot"} />
        <strong>{summary}</strong>
      </summary>
      <div className="activity-popover">
        {!tasks.length && (
          <div className="activity-empty">
            <strong>后台无生成</strong>
            <span>AI 结果会显示在当前页面，这里只保留轻量状态入口。</span>
          </div>
        )}
        {tasks.map((task) => {
          const run = normalizeTaskAiRun(task, typewriterText[task.id] || "", workerOnline);
          return (
            <article className={`activity-item ${task.status}`} key={task.id}>
              <div className="activity-item-head">
                <strong>{task.summary || labelAiStatus(task.task_type)}</strong>
                <small>{formatTaskStage(task, workerOnline)}</small>
              </div>
              <AiRunTimeline run={run} compact />
              <p className="activity-message">{task.latest_message || task.error_message || "后台生成状态会在这里更新。"}</p>
              {!isTerminalTaskStatus(task.status) && typewriterText[task.id] && <AiStreamingText run={run} compact />}
              <div className="activity-actions">
                {task.can_cancel && <button className="secondary small" onClick={() => onCancel(task)}>取消</button>}
                {task.status === "failed" && <button className="secondary small" onClick={() => onRetry(task)}>重试</button>}
                {task.status === "succeeded" && <button className="secondary small" onClick={() => onViewResult(task)}>查看结果</button>}
                {task.status === "succeeded" && <button className="small" onClick={() => onDismiss(task)}>完成</button>}
                {isTerminalTaskStatus(task.status) && <button className="ghost small" onClick={() => onDismiss(task)}>删除记录</button>}
              </div>
            </article>
          );
        })}
      </div>
    </details>
  );
}

function TaskTray({ tasks, typewriterText, workerOnline, onCancel, onRetry, onViewResult, onDismiss, collapsed, position, onMove, onResetPosition, onToggleCollapsed }) {
  const trayRef = useRef(null);
  const suppressNextClickRef = useRef(false);
  const runningCount = tasks.filter((task) => !isTerminalTaskStatus(task.status)).length;
  const doneCount = tasks.filter((task) => task.status === "succeeded").length;
  const trayStyle = { right: `${position.right}px`, bottom: `${position.bottom}px` };

  function startDrag(event, { allowButtonTarget = false } = {}) {
    if (event.button !== 0) return;
    const target = event.target;
    if (!allowButtonTarget && target.closest("button")) return;
    const rect = trayRef.current?.getBoundingClientRect();
    if (!rect) return;
    const startX = event.clientX;
    const startY = event.clientY;
    const offsetX = event.clientX - rect.left;
    const offsetY = event.clientY - rect.top;
    let moved = false;
    function move(pointerEvent) {
      if (Math.abs(pointerEvent.clientX - startX) > 4 || Math.abs(pointerEvent.clientY - startY) > 4) {
        moved = true;
      }
      const width = trayRef.current?.offsetWidth || rect.width;
      const height = trayRef.current?.offsetHeight || rect.height;
      const left = Math.min(Math.max(pointerEvent.clientX - offsetX, 16), window.innerWidth - width - 16);
      const top = Math.min(Math.max(pointerEvent.clientY - offsetY, 16), window.innerHeight - height - 16);
      onMove({
        right: Math.max(Math.round(window.innerWidth - left - width), 16),
        bottom: Math.max(Math.round(window.innerHeight - top - height), 16),
      });
    }
    function stop() {
      suppressNextClickRef.current = moved;
      window.removeEventListener("mousemove", move);
      window.removeEventListener("mouseup", stop);
    }
    window.addEventListener("mousemove", move);
    window.addEventListener("mouseup", stop);
  }

  if (collapsed) {
    return (
      <button
        ref={trayRef}
        className="task-tray-collapsed"
        style={trayStyle}
        onMouseDown={(event) => startDrag(event, { allowButtonTarget: true })}
        onDoubleClick={onResetPosition}
        onClick={(event) => {
          if (suppressNextClickRef.current) {
            suppressNextClickRef.current = false;
            event.preventDefault();
            event.stopPropagation();
            return;
          }
          onToggleCollapsed();
        }}
        type="button"
        aria-label="展开 AI 任务托盘"
      >
        <span>AI 任务</span>
        <strong>{runningCount ? `${runningCount} 运行中` : doneCount ? `${doneCount} 已完成` : "空闲"}</strong>
      </button>
    );
  }
  return (
    <aside ref={trayRef} className="task-tray task-tray-secondary" style={trayStyle} aria-label="AI task activity">
      <div className="task-tray-head" onMouseDown={startDrag} onDoubleClick={onResetPosition}>
        <span>AI 任务</span>
        <small>{runningCount ? `${runningCount} 个运行中` : tasks.length ? `${tasks.length} 条记录` : "空闲"}</small>
        <button className="ghost small task-collapse-button" onClick={onToggleCollapsed} type="button" aria-label="折叠 AI 任务托盘">-</button>
      </div>
      {!tasks.length && (
        <div className="task-empty">
          <strong>暂无 AI 任务</strong>
          <span>生成内容后会在这里显示进度和结果入口。</span>
        </div>
      )}
      {tasks.map((task) => {
        const run = normalizeTaskAiRun(task, typewriterText[task.id] || "", workerOnline);
        const progress = run.progress ?? (task.status === "running" ? 48 : isTerminalTaskStatus(task.status) ? 100 : 8);
        return (
          <article className={`task-card ${task.status}`} key={task.id}>
            <div className="task-card-top">
              <div>
                <strong>{task.summary || labelAiStatus(task.task_type)}</strong>
                <small>{formatTaskStage(task, workerOnline)}</small>
              </div>
              {task.reconnecting && <Badge tone="neutral">离线</Badge>}
            </div>
            <AiRunTimeline run={run} compact />
            <div className="task-progress" aria-label={`任务进度 ${progress}%`}>
              <span style={{ width: `${progress}%` }} />
            </div>
            <p className="task-message">{task.latest_message || task.error_message || "任务事件会在这里实时更新。"}</p>
            {!isTerminalTaskStatus(task.status) && typewriterText[task.id] && <AiStreamingText run={run} compact />}
            <div className="task-actions">
              {task.can_cancel && <button className="secondary small" onClick={() => onCancel(task)}>取消</button>}
              {task.status === "failed" && <button className="secondary small" onClick={() => onRetry(task)}>重试</button>}
              {task.status === "succeeded" && <button className="secondary small" onClick={() => onViewResult(task)}>查看结果</button>}
              {task.status === "succeeded" && <button className="small" onClick={() => onDismiss(task)}>完成</button>}
              {isTerminalTaskStatus(task.status) && <button className="ghost small" onClick={() => onDismiss(task)}>删除记录</button>}
            </div>
          </article>
        );
      })}
    </aside>
  );
}

function taskTargetTab(task) {
  const map = {
    "job-analysis": "Jobs",
    "match-report": "Jobs",
    "resume-suggestions": "Resume Studio",
    "career-strategy": "Strategy",
    "job-priority": "Strategy",
    "interview-prep": "Strategy",
    "evidence-extraction": "Evidence",
  };
  return map[task.task_type] || "Dashboard";
}

function taskResultTarget(task, result = {}) {
  const type = task.task_type;
  if (type === "match-report") return { tab: "Jobs", anchor: "match-report-result", reportId: result.report_id };
  if (type === "resume-suggestions") return { tab: "Resume Studio", anchor: "resume-suggestions-result", suggestionIds: result.suggestion_ids || [] };
  if (type === "career-strategy") return { tab: "Strategy", anchor: "strategy-report-result", reportId: result.report_id };
  if (type === "job-priority") return { tab: "Strategy", anchor: "job-priority-result", scoreIds: result.score_ids || [] };
  if (type === "interview-prep") return { tab: "Strategy", anchor: "interview-prep-result", packId: result.pack_id };
  if (type === "evidence-extraction") return { tab: "Evidence", anchor: "evidence-candidates-result", candidateIds: result.candidate_ids || [] };
  if (type === "job-analysis") return { tab: "Jobs", anchor: "jobs-list-result", analysisId: result.analysis_id };
  return { tab: taskTargetTab(task), anchor: "workspace-result" };
}

function scrollToResultTarget(target) {
  const element = document.getElementById(target.anchor);
  if (!element) return false;
  element.scrollIntoView({ behavior: "smooth", block: "start" });
  element.classList.add("result-focus-pulse");
  window.setTimeout(() => element.classList.remove("result-focus-pulse"), 1600);
  return true;
}

function scheduleScrollToResultTarget(target, attempts = 10) {
  let remaining = attempts;
  function tryScroll() {
    if (scrollToResultTarget(target)) return;
    remaining -= 1;
    if (remaining > 0) {
      window.setTimeout(tryScroll, 140);
    }
  }
  window.setTimeout(tryScroll, 80);
}

function formatTaskResultSummary(task, result = {}) {
  const type = task.task_type;
  if (type === "resume-suggestions") return `任务结果已生成：${result.count || result.suggestion_ids?.length || 0} 条简历建议，可在简历工作台查看。`;
  if (type === "match-report") return `任务结果已生成：匹配报告已保存${result.score !== undefined ? `，匹配度 ${result.score}%` : ""}。`;
  if (type === "job-analysis") return "任务结果已生成：岗位 JD 分析已保存。";
  if (type === "career-strategy") return "任务结果已生成：策略报告已保存，可在决策页面查看。";
  if (type === "job-priority") return `任务结果已生成：${result.count || result.score_ids?.length || 0} 个岗位优先级已更新。`;
  if (type === "interview-prep") return "任务结果已生成：面试准备包已保存。";
  if (type === "evidence-extraction") return `任务结果已生成：${result.count || result.candidate_ids?.length || 0} 条候选素材待确认。`;
  return "任务结果已生成，可刷新当前页面查看。";
}

function PageHeader({ eyebrow, title, description, actions }) {
  return (
    <header className="page-head">
      <div className="page-copy">
        <p className="eyebrow">{eyebrow}</p>
        <h2>{title}</h2>
        {description && <p>{description}</p>}
      </div>
      {actions && <div className="actions">{actions}</div>}
    </header>
  );
}

function getDashboardBrief({ actionRequired, jobs, resumes, applications }) {
  if (!jobs.length) {
    return {
      label: "建立目标池",
      title: "先锁定一个真实目标岗位",
      description: "添加完整 JD 后，CareerPilot 才能把简历、素材和投递动作组织成可执行的职业简报。",
      tone: "warning",
    };
  }
  if (!resumes.length) {
    return {
      label: "补齐核心资产",
      title: "先准备一份可追踪简历",
      description: "有了结构化简历后，岗位匹配、素材引用和定制版导出才能形成闭环。",
      tone: "warning",
    };
  }
  if (actionRequired.length) {
    return {
      label: "优先信号",
      title: `优先推进 ${Math.min(actionRequired.length, 3)} 个关键动作`,
      description: "这些动作来自当前投递管道和跟进状态，建议先处理最接近投递或面试推进的事项。",
      tone: "warning",
    };
  }
  if (applications.length) {
    return {
      label: "管道稳定",
      title: "当前投递管道暂无阻塞",
      description: "继续补充目标岗位、维护跟进日期，并定期生成策略报告检查机会质量。",
      tone: "success",
    };
  }
  return {
    label: "准备投递",
    title: "把已分析岗位推进到投递管道",
    description: "当前已有基础素材，可以选择高匹配岗位生成定制版简历并创建投递记录。",
    tone: "neutral",
  };
}

function getAdvisorNote({ actionRequired, jobs, resumes, followups }) {
  if (!jobs.length) return "先添加一个目标 JD，让后续分析、简历改写和策略判断有真实依据。";
  if (!resumes.length) return "先创建或导入真实简历内容，再开始岗位匹配和 PDF 导出。";
  if (actionRequired[0]) return "先处理最靠前的下一步动作，再生成新的策略报告，避免建议建立在过期状态上。";
  if (followups.length) return "今天重点检查已有跟进日期的记录，保持机会管道持续推进。";
  return "选择一个高匹配岗位生成定制版简历，并把确认过的素材绑定到关键经历。";
}

function getWorkflowStage({ actionRequired, jobs, resumes, applications }) {
  if (!jobs.length) return { label: "目标池", progress: 22 };
  if (!resumes.length) return { label: "简历资产", progress: 44 };
  if (actionRequired.length) return { label: "投递推进", progress: 72 };
  if (applications.length) return { label: "跟进复盘", progress: 86 };
  return { label: "准备投递", progress: 58 };
}

function filterDashboardActions(actions, filter) {
  if (filter === "priority") {
    return actions.filter((item) => ["ready-to-apply", "interview", "saved"].includes(item.status));
  }
  if (filter === "follow-up") {
    return actions.filter((item) => item.follow_up_date || item.status === "interview");
  }
  if (filter === "saved") {
    return actions.filter((item) => item.status === "saved");
  }
  return actions;
}

function getActionDetail(action, jobs) {
  if (!action) return null;
  const job = jobs.find((item) => item.id === action.job_id);
  return {
    jobTitle: job?.role || "未关联岗位",
    company: job?.company || "未知公司",
    status: labelStatus(action.status),
    followUp: action.follow_up_date || "暂无跟进日期",
    nextStep: action.status === "saved"
      ? "补齐 JD 分析或生成定制版简历后再推进投递。"
      : action.status === "interview"
        ? "整理面试准备包，并在跟进日期前复盘关键证据。"
        : "检查当前状态并补充下一步跟进记录。",
  };
}

function findMatchReportForJob(jobId, matchReports = []) {
  return matchReports.find((report) => report.job_id === jobId && report.generation_status !== "failed") || null;
}

function findTailoredVersionForJob(jobId, versions = []) {
  return versions.find((version) => version.target_job_id === jobId) || null;
}

function findApplicationForJob(jobId, applications = []) {
  return applications.find((application) => application.job_id === jobId) || null;
}

function getFollowUpHealth(application) {
  if (!application) return { label: "未投递", tone: "neutral", action: "加入投递" };
  if (!application.follow_up_date) return { label: "未设置跟进", tone: "warning", action: "补充跟进日期" };
  const today = new Date().toISOString().slice(0, 10);
  if (application.follow_up_date < today) return { label: "跟进逾期", tone: "warning", action: "立即跟进" };
  return { label: "跟进已安排", tone: "success", action: "查看跟进" };
}

function getJobWorkflowState(job, { matchReports = [], versions = [], applications = [] } = {}) {
  const matchReport = findMatchReportForJob(job.id, matchReports);
  const tailoredVersion = findTailoredVersionForJob(job.id, versions);
  const application = findApplicationForJob(job.id, applications);
  const followUp = getFollowUpHealth(application);
  let nextAction = { key: "match-report", label: "生成匹配报告", tone: "warning" };
  if (matchReport && !tailoredVersion) nextAction = { key: "tailored-resume", label: "生成定制简历", tone: "warning" };
  if (matchReport && tailoredVersion && !application) nextAction = { key: "application", label: "加入投递", tone: "neutral" };
  if (matchReport && tailoredVersion && application) nextAction = { key: "application-detail", label: followUp.action, tone: followUp.tone };
  return { matchReport, tailoredVersion, application, followUp, nextAction };
}

function buildWorkflowActions({ jobs = [], matchReports = [], versions = [], applications = [], followups = [] } = {}) {
  const jobActions = jobs.map((job) => {
    const workflow = getJobWorkflowState(job, { matchReports, versions, applications });
    return {
      id: `job-${job.id}-${workflow.nextAction.key}`,
      title: workflow.nextAction.label,
      detail: `${job.company} · ${job.role}`,
      page: workflow.nextAction.key === "application-detail" ? "Applications" : workflow.nextAction.key === "application" ? "Applications" : "Jobs",
      tone: workflow.nextAction.tone,
    };
  });
  const followupActions = followups.map((item) => ({
    id: `followup-${item.id}`,
    title: "跟进投递",
    detail: `${item.follow_up_date} · ${item.notes || "待跟进"}`,
    page: "Applications",
    tone: "warning",
  }));
  return [...followupActions, ...jobActions].slice(0, 6);
}

function Profile({
  resumes = [],
  versions = [],
  jobs = [],
  applications = [],
  matchReports = [],
  dashboard,
  onOpenPage,
}) {
  const [section, setSection] = useState("versions");
  const followups = dashboard?.upcoming_followups || [];
  const pendingActions = buildWorkflowActions({ jobs, matchReports, versions, applications, followups });
  const activeJobs = jobs.filter((job) => job.status !== "archived");
  const latestVersions = versions.slice(0, 8);
  const latestApplications = applications.slice(0, 8);
  const tabs = [
    { id: "versions", label: "简历版本", count: versions.length },
    { id: "jobs", label: "目标岗位", count: activeJobs.length },
    { id: "applications", label: "投递记录", count: applications.length },
    { id: "pending", label: "待处理", count: pendingActions.length },
  ];

  return (
    <section className="page-stack immersive-page profile-workspace">
      <PageHeader
        eyebrow="个人"
        title="我的求职资产"
        description="集中查看简历版本、目标岗位、投递记录和当前待处理动作。"
        actions={<button onClick={() => onOpenPage("Resume Studio")}>打开简历工作台</button>}
      />

      <div className="metric-grid profile-metrics">
        <Metric label="简历版本" value={versions.length} detail={`${resumes.length} 份简历资产`} onClick={() => setSection("versions")} />
        <Metric label="目标岗位" value={activeJobs.length} detail="当前跟进岗位" onClick={() => setSection("jobs")} />
        <Metric label="投递记录" value={applications.length} detail="管道记录" onClick={() => setSection("applications")} />
        <Metric label="待处理" value={pendingActions.length} detail="下一步动作" tone={pendingActions.length ? "warning" : "normal"} onClick={() => setSection("pending")} />
      </div>

      <div className="profile-tabs" role="tablist" aria-label="个人资产分类">
        {tabs.map((tab) => (
          <button className={section === tab.id ? "active" : "secondary"} key={tab.id} onClick={() => setSection(tab.id)} type="button">
            <span>{tab.label}</span>
            <small>{tab.count}</small>
          </button>
        ))}
      </div>

      {section === "versions" && (
        <section className="panel profile-panel">
          <PanelTitle title="简历版本" description="查看通用版和针对岗位生成的定制版简历。" />
          <div className="profile-list">
            {latestVersions.length ? latestVersions.map((version) => {
              const job = jobs.find((item) => item.id === version.target_job_id);
              return (
                <button className="list-row clickthrough-row" key={version.id} onClick={() => onOpenPage("Resume Studio")} type="button">
                  <div>
                    <strong>{version.title}</strong>
                    <span>{job ? `${job.company} · ${job.role}` : "通用简历版本"}</span>
                  </div>
                  <Badge tone={version.status === "active" ? "success" : "neutral"}>{labelStatus(version.status)}</Badge>
                </button>
              );
            }) : (
              <EmptyState title="暂无简历版本" description="先进入简历工作台保存第一个版本。" compact>
                <button onClick={() => onOpenPage("Resume Studio")}>创建简历版本</button>
              </EmptyState>
            )}
          </div>
        </section>
      )}

      {section === "jobs" && (
        <section className="panel profile-panel">
          <PanelTitle title="目标岗位" description="快速回到正在跟进的岗位和匹配流程。" />
          <div className="profile-list">
            {activeJobs.length ? activeJobs.slice(0, 8).map((job) => {
              const workflow = getJobWorkflowState(job, { matchReports, versions, applications });
              return (
                <button className="list-row clickthrough-row" key={job.id} onClick={() => onOpenPage("Jobs")} type="button">
                  <div>
                    <strong>{job.role}</strong>
                    <span>{job.company} · {workflow.nextAction.label}</span>
                  </div>
                  <Badge tone={workflow.nextAction.tone}>{job.analysis_stale ? "待分析" : "已分析"}</Badge>
                </button>
              );
            }) : (
              <EmptyState title="暂无目标岗位" description="先添加一个真实 JD，再开始匹配和投递。" compact>
                <button onClick={() => onOpenPage("Jobs")}>添加目标岗位</button>
              </EmptyState>
            )}
          </div>
        </section>
      )}

      {section === "applications" && (
        <section className="panel profile-panel">
          <PanelTitle title="投递记录" description="查看已投递、面试、offer 和跟进状态。" />
          <div className="profile-list">
            {latestApplications.length ? latestApplications.map((application) => {
              const job = jobs.find((item) => item.id === application.job_id);
              const version = versions.find((item) => item.id === application.resume_version_id);
              return (
                <button className="list-row clickthrough-row" key={application.id} onClick={() => onOpenPage("Applications")} type="button">
                  <div>
                    <strong>{job?.role || "未关联岗位"}</strong>
                    <span>{job?.company || "未知公司"} · {version?.title || "未关联简历版本"}</span>
                  </div>
                  <Badge tone={application.status === "interview" || application.status === "offer" ? "success" : "neutral"}>{labelStatus(application.status)}</Badge>
                </button>
              );
            }) : (
              <EmptyState title="暂无投递记录" description="把目标岗位和简历版本加入投递管道。" compact>
                <button onClick={() => onOpenPage("Applications")}>创建投递记录</button>
              </EmptyState>
            )}
          </div>
        </section>
      )}

      {section === "pending" && (
        <section className="panel profile-panel">
          <PanelTitle title="待处理" description="按岗位匹配、定制简历、投递和跟进状态生成下一步。" />
          <div className="profile-list">
            {pendingActions.length ? pendingActions.map((action) => (
              <button className="list-row clickthrough-row" key={action.id} onClick={() => onOpenPage(action.page)} type="button">
                <div>
                  <strong>{action.title}</strong>
                  <span>{action.detail}</span>
                </div>
                <Badge tone={action.tone}>{action.page}</Badge>
              </button>
            )) : (
              <EmptyState title="暂无待处理事项" description="继续补充岗位、简历或投递记录后，这里会出现下一步动作。" compact />
            )}
          </div>
        </section>
      )}
    </section>
  );
}

function Dashboard({
  dashboard,
  jobs,
  resumes,
  applications,
  matchReports = [],
  versions = [],
  loading,
  onOpenPage,
}) {
  const [activeActionFilter, setActiveActionFilter] = useState("all");
  const [selectedActionId, setSelectedActionId] = useState("");
  if (loading) {
    return (
      <section className="page-stack dashboard-enter immersive-page dashboard-loading-shell" aria-busy="true">
        <header className="dashboard-brief dashboard-enter-item">
          <div className="page-copy">
            <p className="eyebrow">职业简报</p>
            <h2 className="brief-title">首页数据加载中</h2>
            <p>正在同步岗位、简历、投递和 AI 任务状态，加载完成后再生成职业判断。</p>
          </div>
          <div className="dashboard-command skeleton-card" aria-hidden="true">
            <span />
            <strong />
          </div>
        </header>
        <div className="dashboard-loading-grid dashboard-enter-item" aria-hidden="true">
          <div className="panel loading-panel wide"><AiSkeleton lines={4} /></div>
          <div className="panel loading-panel"><AiSkeleton lines={3} /></div>
          <div className="panel loading-panel"><AiSkeleton lines={5} /></div>
          <div className="panel loading-panel"><AiSkeleton lines={3} /></div>
        </div>
      </section>
    );
  }
  const actionRequired = dashboard?.action_required || [];
  const recentJobs = jobs.slice(0, 3);
  const followups = dashboard?.upcoming_followups || [];
  const statusTotals = dashboard?.totals || {};
  const brief = getDashboardBrief({ actionRequired, jobs, resumes, applications });
  const advisorNote = getAdvisorNote({ actionRequired, jobs, resumes, followups });
  const workflowStage = getWorkflowStage({ actionRequired, jobs, resumes, applications });
  const filteredActions = filterDashboardActions(actionRequired, activeActionFilter);
  const selectedAction = filteredActions.find((item) => item.id === selectedActionId) || filteredActions[0];
  const selectedActionDetail = getActionDetail(selectedAction, jobs);
  const workflowActions = buildWorkflowActions({ jobs, matchReports, versions, applications, followups });

  return (
    <section className="page-stack dashboard-enter immersive-page">
      <header className="dashboard-brief dashboard-enter-item">
        <div className="page-copy">
          <p className="eyebrow">职业简报</p>
          <h2 className="brief-title">今天该推进哪一个机会？</h2>
          <p>由求职进展总览升级而来，把岗位、简历版本、投递状态和下一步动作收束成一页职业判断。</p>
        </div>
        <button className="dashboard-command clickthrough-target" onClick={() => onOpenPage("Strategy")} type="button">
          <span>CareerPilot Advisor</span>
          <strong>{brief.label}</strong>
        </button>
      </header>

      <div className="dashboard-priority-grid dashboard-enter-item">
        <section className={`panel priority-signal ${brief.tone}`}>
          <button
            className="priority-signal-main clickthrough-target"
            onClick={() => onOpenPage("Strategy")}
            type="button"
          >
            <div className="priority-copy">
              <p className="eyebrow">优先信号</p>
              <h3>{brief.title}</h3>
              <p>{brief.description}</p>
            </div>
            <div className="workflow-pulse" aria-label={`当前阶段：${workflowStage.label}`}>
              <div>
                <span>当前阶段</span>
                <strong>{workflowStage.label}</strong>
              </div>
              <div className="workflow-track">
                <span style={{ width: `${workflowStage.progress}%` }} />
              </div>
            </div>
          </button>
          <div className="metric-grid">
            <Metric label="目标岗位" value={jobs.length} detail="已保存 JD" onClick={() => onOpenPage("Jobs")} />
            <Metric label="简历" value={resumes.length} detail="结构化数据" onClick={() => onOpenPage("Resume Studio")} />
            <Metric label="投递" value={applications.length} detail="管道记录" onClick={() => onOpenPage("Applications")} />
            <Metric label="待处理" value={actionRequired.length} detail="需要推进" tone={actionRequired.length ? "warning" : "normal"} onClick={() => onOpenPage("Applications")} />
          </div>
        </section>

        <button className="advisor-note advisor-rail clickthrough-card" onClick={() => onOpenPage("Strategy")} type="button">
          <p className="eyebrow">顾问提示</p>
          <strong>{advisorNote}</strong>
          <div className="advisor-evidence">
            <span>阶段：{workflowStage.label}</span>
            <span>待处理：{actionRequired.length}</span>
            <span>跟进：{followups.length}</span>
          </div>
          <span>基于当前页面数据生成，不伪装为 AI 输出。</span>
        </button>
      </div>

      <section className="panel workflow-action-cockpit dashboard-enter-item">
        <PanelTitle title="今日行动" description="按岗位、匹配报告、定制简历、投递和跟进状态生成下一步。" />
        {workflowActions.length ? (
          <div className="workflow-action-list">
            {workflowActions.map((action) => (
              <button className="workflow-action-row clickthrough-row" key={action.id} onClick={() => onOpenPage(action.page)} type="button">
                <Badge tone={action.tone}>{action.title}</Badge>
                <span>{action.detail}</span>
              </button>
            ))}
          </div>
        ) : (
          <EmptyState title="暂无今日行动" description="添加岗位、简历或投递记录后，这里会显示下一步建议。" compact />
        )}
      </section>

      <div className="dashboard-grid editorial dashboard-enter-item">
        <section className="panel panel-tall next-actions-panel">
          <PanelTitle title="下一步动作" description="优先处理待投递、已收藏和面试中的记录。" />
          <div className="action-filter-bar" role="tablist" aria-label="筛选下一步动作">
            {ACTION_FILTERS.map((filter) => (
              <button
                className={activeActionFilter === filter.id ? "active" : ""}
                key={filter.id}
                onClick={() => {
                  setActiveActionFilter(filter.id);
                  setSelectedActionId("");
                }}
                type="button"
              >
                {filter.label}
              </button>
            ))}
          </div>
          {filteredActions.length ? (
            <>
              <div className="task-list interactive">
                {filteredActions.slice(0, 5).map((item) => (
                  <button
                    className={selectedAction?.id === item.id ? "task-select active" : "task-select"}
                    key={item.id}
                    onClick={() => {
                      setSelectedActionId(item.id);
                      onOpenPage("Applications");
                    }}
                    type="button"
                  >
                    <ApplicationSummary application={item} jobs={jobs} />
                  </button>
                ))}
              </div>
              {selectedActionDetail && (
                <div className="action-detail">
                  <span>行动详情</span>
                  <strong>{selectedActionDetail.jobTitle}</strong>
                  <dl>
                    <dt>公司</dt>
                    <dd>{selectedActionDetail.company}</dd>
                    <dt>状态</dt>
                    <dd>{selectedActionDetail.status}</dd>
                    <dt>跟进</dt>
                    <dd>{selectedActionDetail.followUp}</dd>
                    <dt>建议</dt>
                    <dd>{selectedActionDetail.nextStep}</dd>
                  </dl>
                </div>
              )}
            </>
          ) : (
            <EmptyState title="暂无匹配动作" description="当前筛选下没有待处理事项，切换筛选或继续补充投递记录。" compact />
          )}
        </section>

        <section className="panel">
          <PanelTitle title="最近岗位" description="快速回到正在分析的目标岗位。" />
          {recentJobs.length ? (
            <div className="compact-list">
              {recentJobs.map((job) => (
                <button className="list-row clickthrough-row" key={job.id} onClick={() => onOpenPage("Jobs")} type="button">
                  <div>
                    <strong>{job.role}</strong>
                    <span>{job.company}</span>
                  </div>
                  <Badge tone={job.analysis_stale ? "neutral" : "success"}>{job.analysis_stale ? "待分析" : "已分析"}</Badge>
                </button>
              ))}
            </div>
          ) : (
            <EmptyState title="还没有岗位" description="先在岗位页面添加一个目标岗位 JD。" compact />
          )}
        </section>

        <section className="panel">
          <PanelTitle title="投递状态" description="按阶段扫描当前求职管道。" />
          <div className="status-bars">
            {APPLICATION_COLUMNS.map((status) => (
              <button className="status-bar clickthrough-row" key={status} onClick={() => onOpenPage("Applications")} type="button">
                <span>{labelStatus(status)}</span>
                <strong>{statusTotals[status] || 0}</strong>
              </button>
            ))}
          </div>
        </section>

        <section className="panel">
          <PanelTitle title="跟进提醒" description="有跟进日期的记录会在这里集中展示。" />
          {followups.length ? (
            <div className="compact-list">
              {followups.map((item) => (
                <button className="list-row clickthrough-row" key={item.id} onClick={() => onOpenPage("Applications")} type="button">
                  <div>
                    <strong>{item.follow_up_date}</strong>
                    <span>{item.notes || "待跟进"}</span>
                  </div>
                  <Badge>{labelStatus("follow-up")}</Badge>
                </button>
              ))}
            </div>
          ) : (
            <EmptyState title="暂无跟进日期" description="在投递详情中添加日期后会显示在这里。" compact />
          )}
        </section>
      </div>
    </section>
  );
}

function Metric({ label, value, detail, tone = "normal", onClick }) {
  const content = (
    <>
      <span>{label}</span>
      <strong>{value}</strong>
      <small>{detail}</small>
    </>
  );
  if (onClick) {
    return (
      <button className={`metric clickthrough-card ${tone}`} onClick={(event) => {
        event.stopPropagation();
        onClick();
      }} type="button">
        {content}
      </button>
    );
  }
  return <div className={`metric ${tone}`}>{content}</div>;
}

function AiRunStatus({ run, compact = false }) {
  if (!run) return null;
  const stageLabel = AI_STAGE_LABELS[run.stage] || run.message || "AI 正在思考";
  const meta = [
    run.elapsed_ms > 0 ? `耗时 ${run.elapsed_ms}ms` : "",
    run.cache_hit ? "缓存命中" : "",
    run.provider ? `服务商 ${run.provider}` : "",
    run.model ? `模型 ${run.model}` : "",
  ].filter(Boolean);
  return (
    <div className={`ai-run-status ${compact ? "compact" : ""}`}>
      <div>
        <span>{stageLabel}</span>
        <strong>{run.message || stageLabel}</strong>
        {meta.length > 0 && <small>{meta.join(" · ")}</small>}
      </div>
      <Badge tone={run.stage === "failed" ? "danger" : run.cache_hit ? "success" : "neutral"}>
        {run.cache_hit ? "缓存命中" : stageLabel}
      </Badge>
    </div>
  );
}

function AiSkeleton({ lines = 3 }) {
  return (
    <div className="ai-skeleton" aria-label="AI 正在思考">
      {Array.from({ length: lines }).map((_, index) => <span key={index} />)}
    </div>
  );
}

function AiRunTimeline({ run, compact = false }) {
  if (!run) return null;
  const activeIndex = Math.max(0, AI_RUN_STAGES.findIndex((stage) => stage.id === run.stage));
  const visibleStages = AI_RUN_STAGES.filter((stage) => !["failed", "cancelled", "reconnecting"].includes(stage.id));
  return (
    <div className={`ai-run-timeline ${compact ? "compact" : ""}`} aria-label="AI lifecycle">
      {visibleStages.map((stage, index) => {
        const meta = getAiRunStageMeta(stage.id);
        const active = stage.id === run.stage || index <= activeIndex;
        return (
          <span className={`ai-run-step ${active ? "active" : ""}`} key={stage.id}>
            <i aria-hidden="true" />
            <small>{meta.label}</small>
          </span>
        );
      })}
    </div>
  );
}

function AiStreamingText({ run, text, compact = false }) {
  const processTranscript = text || run?.processTranscript || run?.delta || "";
  if (!processTranscript) return null;
  return (
    <p className={`ai-streaming-text typewriter-text process-transcript ${compact ? "compact" : ""}`} data-kind={run?.presentation || "generation_progress"}>
      {processTranscript}
    </p>
  );
}

function AiStreamingSurface({ run, busy, processTranscript, onRetry }) {
  if (!run && !busy && !processTranscript) return null;
  const normalizedRun = normalizeStreamAiRun(run || { stage: busy ? "queued" : "succeeded" }, processTranscript || "");
  const saved = normalizedRun.presentation === "official_result_pending";
  return (
    <section className={`ai-streaming-surface ai-answer-card ${normalizedRun.stage}`} data-state={normalizedRun.presentation}>
      <div className="answer-summary">
        <span>{saved ? "结果已保存" : "AI 生成进度"}</span>
        <strong>{normalizedRun.message || (saved ? "结果已写入当前工作区。" : "正在准备可用结果。")}</strong>
        <small>{saved ? "可在下方正式结果区查看或继续操作。" : "生成过程仅用于进度提示，正式结果保存后才会进入业务记录。"}</small>
      </div>
      <AiRunTimeline run={normalizedRun} />
      {busy && <AiSkeleton />}
      <div className="answer-process">
        <span>生成过程</span>
        <strong>当前结论</strong>
        <AiStreamingText run={normalizedRun} />
        {!normalizedRun.processTranscript && <p>{saved ? "结果已完成保存。" : "正在整理上下文和候选答案。"}</p>}
        {normalizedRun.stage === "failed" && onRetry && <button className="secondary" onClick={onRetry}>重试</button>}
      </div>
    </section>
  );
}

function Jobs({ jobs, resumes, versions = [], matchReports, applications = [], reload, refreshMatchReportsData, refreshResumeData, setJobs, setMatchReports, onOpenResumeVersions, switchTab, setMessage, submitAiTask, resultFocus }) {
  const [form, setForm] = useState(emptyJob);
  const [analysisByJob, setAnalysisByJob] = useState({});
  const [fitByJob, setFitByJob] = useState({});
  const [busyJobId, setBusyJobId] = useState("");
  const [busyMatchJobIds, setBusyMatchJobIds] = useState([]);
  const [aiRun, setAiRun] = useState(null);
  const [activeReportId, setActiveReportId] = useState(matchReports[0]?.id || "");
  const selectedResume = resumes[0];
  const activeReport = matchReports.find((report) => report.id === activeReportId) || matchReports[0];
  const localAiRun = normalizeStreamAiRun(aiRun || {}, "");

  useEffect(() => {
    if (resultFocus?.reportId && matchReports.some((report) => report.id === resultFocus.reportId)) {
      setActiveReportId(resultFocus.reportId);
    }
  }, [resultFocus?.nonce, resultFocus?.reportId, matchReports]);

  async function createJob(event) {
    event.preventDefault();
    try {
      await request("/jobs", { method: "POST", body: JSON.stringify(cleanJob(form)) });
      setForm(emptyJob);
      await reload();
      setMessage("岗位已保存。");
    } catch (error) {
      setMessage(error.message);
    }
  }

  async function analyze(job) {
    setBusyJobId(job.id);
    setAiRun({ stage: "preparing_context", message: "准备上下文：正在读取岗位 JD。", elapsed_ms: 0 });
    try {
      if (submitAiTask) {
        await submitAiTask({
          task_type: "job-analysis",
          input_context: { job_id: job.id },
          summary: `分析 ${job.company} · ${job.role}`,
          schema_version: "job-analysis-v1",
        });
        setAiRun({ stage: "queued", message: "JD 分析任务已进入队列。", elapsed_ms: 0 });
      } else {
        const analysis = await request(`/jobs/${job.id}/analyze`, { method: "POST" });
        setAiRun({ stage: "completed", message: "JD 分析已完成。", elapsed_ms: 0, "provider": analysis.provider, "model": analysis.model, "ai_call_id": analysis.ai_call_id });
        setAnalysisByJob((current) => ({ ...current, [job.id]: analysis }));
        if (selectedResume) {
          const fit = await request(`/jobs/${job.id}/fit/${selectedResume.id}`);
          setFitByJob((current) => ({ ...current, [job.id]: fit }));
        }
        await reload();
        setMessage("JD 分析完成。");
      }
    } catch (error) {
      setMessage(error.message);
    } finally {
      setBusyJobId("");
    }
  }

  async function createMatchReport(job) {
    if (!selectedResume) {
      setMessage("请先准备一份简历。");
      return;
    }
    setBusyMatchJobIds((current) => current.includes(job.id) ? current : [...current, job.id]);
    setAiRun({ stage: "calling_model", message: "调用模型：正在生成匹配报告。", elapsed_ms: 0 });
    try {
      await submitAiTask({
        task_type: "match-report",
        input_context: { job_id: job.id, resume_id: selectedResume.id },
        summary: `生成 ${job.company} · ${job.role} 匹配报告`,
        schema_version: "match-report-v1",
      });
      setAiRun({ stage: "queued", message: "匹配报告任务已进入队列。", elapsed_ms: 0 });
    } catch (error) {
      setMessage(error.message);
    } finally {
      setBusyMatchJobIds((current) => current.filter((id) => id !== job.id));
    }
  }

  async function createTailoredVersion(report) {
    try {
      await request(`/match-reports/${report.id}/tailored-version`, { method: "POST" });
      await refreshResumeData();
      setMessage("已生成定制版简历，可继续预览并导出 PDF。");
      onOpenResumeVersions();
    } catch (error) {
      setMessage(error.message);
    }
  }

  async function archiveJob(job) {
    setBusyJobId(job.id);
    try {
      await request(`/jobs/${job.id}/archive`, { method: "POST" });
      await reload();
      setMessage("岗位已归档。");
    } catch (error) {
      setMessage(error.message);
    } finally {
      setBusyJobId("");
    }
  }

  async function restoreJob(job) {
    setBusyJobId(job.id);
    try {
      await request(`/jobs/${job.id}/restore`, { method: "POST" });
      await reload();
      setMessage("岗位已恢复。");
    } catch (error) {
      setMessage(error.message);
    } finally {
      setBusyJobId("");
    }
  }

  async function deleteJob(job) {
    const previousJobs = jobs;
    setJobs((current) => current.filter((item) => item.id !== job.id));
    setBusyJobId(job.id);
    setMessage("正在删除岗位...");
    try {
      await request(`/jobs/${job.id}`, { method: "DELETE" });
      await reload();
      setMessage("岗位已删除。");
    } catch (error) {
      setJobs(previousJobs);
      setMessage(error.message);
    } finally {
      setBusyJobId("");
    }
  }

  async function deleteMatchReport(report) {
    const previousReports = matchReports;
    setMatchReports((current) => current.filter((item) => item.id !== report.id));
    setMessage("正在删除匹配报告...");
    try {
      await request(`/match-reports/${report.id}`, { method: "DELETE" });
      await refreshMatchReportsData();
      setMessage("匹配报告已删除。");
    } catch (error) {
      setMatchReports(previousReports);
      setMessage(error.message);
    }
  }

  function handleJobNextAction(job, workflow) {
    if (workflow.nextAction.key === "match-report") {
      createMatchReport(job);
      return;
    }
    if (workflow.nextAction.key === "tailored-resume" && workflow.matchReport) {
      createTailoredVersion(workflow.matchReport);
      return;
    }
    if (workflow.nextAction.key === "application" || workflow.nextAction.key === "application-detail") {
      switchTab("Applications");
    }
  }

  return (
    <section className="page-stack">
      <PageHeader
        eyebrow="岗位"
        title="岗位 JD 分析"
        description="粘贴目标岗位 JD，提取关键词，并和当前简历做匹配分析。"
      />

      {aiRun && (
        <div className="page-local-ai-surface">
          <AiStreamingSurface run={localAiRun} busy={Boolean(busyJobId || busyMatchJobIds.length)} processTranscript="" />
        </div>
      )}

      <form className="panel job-form" onSubmit={createJob}>
        <PanelTitle title="新增目标岗位" description="建议粘贴完整 JD，后续匹配度和简历建议都会基于这段内容。" />
        <div className="form-row">
          <Field label="公司">
            <input value={form.company} onChange={(event) => setForm({ ...form, company: event.target.value })} placeholder="目标公司名称" />
          </Field>
          <Field label="岗位">
            <input value={form.role} onChange={(event) => setForm({ ...form, role: event.target.value })} placeholder="例如 AI 应用全栈开发工程师" />
          </Field>
        </div>
        <Field label="岗位描述">
          <textarea value={form.description} onChange={(event) => setForm({ ...form, description: event.target.value })} placeholder="粘贴岗位描述，至少 40 字" />
        </Field>
        <div className="form-actions">
          <button>保存岗位</button>
        </div>
      </form>
      <AiRunStatus run={aiRun} />

      <div className="job-list" id="jobs-list-result">
        {jobs.length ? jobs.map((job) => {
          const analysis = analysisByJob[job.id];
          const fit = fitByJob[job.id];
          const isBusy = busyJobId === job.id;
          const isMatchBusy = busyMatchJobIds.includes(job.id);
          const workflow = getJobWorkflowState(job, { matchReports, versions, applications });
          return (
            <article className="job-card" key={job.id}>
              <div className="job-main">
                <div className="job-heading">
                  <div>
                    <p className="eyebrow">{job.company}</p>
                    <h3>{job.role}</h3>
                  </div>
                  <Badge tone={job.analysis_stale ? "neutral" : "success"}>{job.analysis_stale ? "待分析" : "已分析"}</Badge>
                </div>
                <p className="job-description">{job.description}</p>
                {analysis ? (
                  <div className="analysis-block">
                    <h4>关键词</h4>
                    <div className="tag-row">
                      {analysis.keywords.map((keyword) => <span key={keyword}>{keyword}</span>)}
                    </div>
                  </div>
                ) : null}
              </div>
              <aside className="job-aside">
                {fit ? (
                  <div className="score-card">
                    <span>匹配度</span>
                    <strong>{fit.score}%</strong>
                    <p>缺失：{fit.missing_skills.join("、") || "暂无"}</p>
                    <p>{fit.recommendations.join("；")}</p>
                  </div>
                ) : (
                  <div className="score-card empty">
                    <span>匹配度</span>
                    <strong>--</strong>
                    <p>选择简历并分析 JD 后生成。</p>
                  </div>
                )}
                {!analysis && (
                  <p className="job-pending-hint">点击分析后会显示关键词、技能和推荐改进点。</p>
                )}
                <div className="job-readiness-trail" aria-label="机会推进状态">
                  <Badge tone={job.analysis_stale ? "neutral" : "success"}>JD {job.analysis_stale ? "待分析" : "已分析"}</Badge>
                  <Badge tone={workflow.matchReport ? "success" : "warning"}>匹配报告 {workflow.matchReport ? "已生成" : "待生成"}</Badge>
                  <Badge tone={workflow.tailoredVersion ? "success" : "neutral"}>定制简历 {workflow.tailoredVersion ? "已关联" : "未关联"}</Badge>
                  <Badge tone={workflow.application ? "success" : "neutral"}>投递 {workflow.application ? labelStatus(workflow.application.status) : "未记录"}</Badge>
                  <Badge tone={workflow.followUp.tone}>跟进 {workflow.followUp.label}</Badge>
                </div>
                <button className="full job-next-action" disabled={isMatchBusy} onClick={() => handleJobNextAction(job, workflow)}>
                  {isMatchBusy && workflow.nextAction.key === "match-report" ? "生成中..." : workflow.nextAction.label}
                </button>
                <button className="full" disabled={isBusy} onClick={() => analyze(job)}>
                  {isBusy ? "分析中..." : "分析 JD"}
                </button>
                <button className="secondary full" disabled={isBusy} onClick={() => archiveJob(job)}>移出当前跟进</button>
                <button className="secondary full" disabled={isBusy} onClick={() => restoreJob(job)}>恢复跟进</button>
                <button className="ghost full" disabled={isBusy} onClick={() => deleteJob(job)}>删除岗位</button>
              </aside>
            </article>
          );
        }) : (
          <EmptyState title="还没有岗位" description="先添加一个目标岗位，再开始 JD 分析。" />
        )}
      </div>

      <MatchReportPanel
        report={activeReport}
        jobs={jobs}
        onSelect={(reportId) => setActiveReportId(reportId)}
        reports={matchReports}
        onCreateVersion={createTailoredVersion}
        onDelete={deleteMatchReport}
      />
    </section>
  );
}

function matchGenerationLabel(report) {
  if (report.generation_status === "failed") return { label: "生成失败", tone: "danger" };
  if (report.generation_status === "fallback" || report.source === "rules") return { label: "历史降级记录", tone: "warning" };
  return { label: "AI 生成", tone: "success" };
}

function MatchReportPanel({ report, reports, jobs, onSelect, onCreateVersion, onDelete }) {
  if (!report) {
    return (
      <section className="panel match-report" id="match-report-result">
        <PanelTitle title="匹配报告" description="选择岗位后生成报告，系统会展示能力匹配、缺口和改写计划。" />
        <EmptyState title="暂无匹配报告" description="点击岗位卡片里的“生成匹配报告”开始。" compact />
      </section>
    );
  }
  const job = jobs.find((item) => item.id === report.job_id);
  const generation = matchGenerationLabel(report);
  const canCreateTailoredVersion = report.generation_status !== "failed";
  return (
    <section className="panel match-report" id="match-report-result">
      <div className="match-report-head">
        <PanelTitle title="匹配报告" description={`${job?.company || "目标公司"} · ${job?.role || "目标岗位"}`} />
        <div className="match-report-controls">
          {reports.length > 1 && (
            <CustomSelect
              value={report.id}
              onChange={onSelect}
              options={reports.map((item) => {
                const itemJob = jobs.find((jobItem) => jobItem.id === item.job_id);
                return { value: item.id, label: `${itemJob?.role || "匹配报告"} · ${item.score}%` };
              })}
            />
          )}
          <button className="ghost" onClick={() => onDelete(report)}>删除匹配报告</button>
          <button disabled={!canCreateTailoredVersion} onClick={() => onCreateVersion(report)}>生成定制版简历</button>
        </div>
      </div>

      <div className="ai-status-strip">
        <Badge tone={generation.tone}>{generation.label}</Badge>
        <span>服务商：{report.provider || "历史规则"}</span>
        <span>模型：{report.model || "本地规则"}</span>
        {report.fallback_reason && <strong>{report.generation_status === "failed" ? "失败原因" : "降级原因"}：{report.fallback_reason}</strong>}
        {report.generation_status === "fallback" && <p>当前报告仍可用于生成定制版简历和 PDF 导出。</p>}
      </div>

      {report.generation_status === "failed" && (
        <EmptyState
          title="AI 生成失败"
          description="当前报告没有可用的匹配分数、证据或改写计划。请检查 AI 配置后从岗位卡片重新发起生成。"
          compact
        />
      )}

      {canCreateTailoredVersion && (
        <>
          <div className="match-decision-summary">
            <div>
              <span>决策建议</span>
              <strong>{report.score >= 75 ? "建议优先推进" : report.score >= 55 ? "可投但需补强" : "谨慎投入时间"}</strong>
              <p>{report.score >= 75 ? "匹配度较高，优先生成定制简历并进入投递准备。" : report.score >= 55 ? "存在可补强空间，先处理简历改写计划。" : "缺口较多，建议先评估时间成本。"}</p>
            </div>
            <div>
              <span>核心优势</span>
              <strong>{report.matched_requirements.slice(0, 2).join(" / ") || "暂无明确优势"}</strong>
            </div>
            <div>
              <span>主要风险</span>
              <strong>{report.risks.slice(0, 2).join(" / ") || "暂无明显风险"}</strong>
            </div>
            <div>
              <span>下一步</span>
              <strong>{canCreateTailoredVersion ? "生成定制版简历" : "检查报告状态"}</strong>
            </div>
          </div>
          <div className="match-summary">
            <div className="match-score">
              <span>材料匹配度</span>
              <strong>{report.score}%</strong>
            </div>
            <div>
              <h4>已匹配</h4>
              <div className="tag-row">{report.matched_requirements.map((item) => <span key={item}>{item}</span>)}</div>
            </div>
            <div>
              <h4>缺口与风险</h4>
              <ul>{report.risks.map((item) => <li key={item}>{item}</li>)}</ul>
            </div>
          </div>

          <div className="evidence-list">
            <h4>匹配证据</h4>
            {report.evidence.map((item) => (
              <article key={`${item.job_requirement}-${item.resume_section}`}>
                <strong>{item.job_requirement}</strong>
                <span>{item.resume_section}</span>
                <p>{item.excerpt}</p>
              </article>
            ))}
          </div>

          <div className="rewrite-plan">
            <h4>改写计划</h4>
            {report.rewrite_plan.map((item) => (
              <article key={`${item.target_section}-${item.job_requirement}`}>
                <div className="rewrite-head">
                  <strong>{labelResumeSection(item.target_section)}</strong>
                  <Badge tone={item.priority === "high" ? "warning" : "neutral"}>{item.priority}</Badge>
                </div>
                <dl>
                  <dt>原文</dt>
                  <dd>{item.original}</dd>
                  <dt>建议改写</dt>
                  <dd>{item.proposed}</dd>
                  <dt>对应要求</dt>
                  <dd>{item.job_requirement}</dd>
                  <dt>理由</dt>
                  <dd>{item.rationale}</dd>
                </dl>
              </article>
            ))}
          </div>
        </>
      )}
    </section>
  );
}

function cleanJob(form) {
  return { ...form, source_url: form.source_url || null };
}

function ResumeStudio({ resume, jobs, versions, suggestions, exports, reload, setMessage, operationBusy, setOperationBusy, submitAiTask, resultFocus }) {
  const [draft, setDraft] = useState(() => normalizeResumeDraft(resume));
  const [selectedJobId, setSelectedJobId] = useState(jobs[0]?.id || "");
  const [activeAssistTab, setActiveAssistTab] = useState("suggestions");
  const [fullPreviewOpen, setFullPreviewOpen] = useState(false);
  const [overflow, setOverflow] = useState(null);
  const [aiRun, setAiRun] = useState(null);
  const [showTemplateGallery, setShowTemplateGallery] = useState(!resume.template_settings?.template_id);
  const [activeResumeTab, setActiveResumeTab] = useState("basic");
  const paperRef = useRef(null);
  const currentVersions = versions.filter((version) => version.resume_id === resume.id);
  const currentVersionIds = new Set(currentVersions.map((version) => version.id));
  const traceableSuggestions = suggestions.filter((item) => item.ai_call_id && currentVersionIds.has(item.resume_version_id));
  const currentExports = exports.filter((item) => currentVersionIds.has(item.resume_version_id));
  const localAiRun = normalizeStreamAiRun(aiRun || {}, "");

  useEffect(() => {
    const nextDraft = normalizeResumeDraft(resume);
    setDraft(nextDraft);
    setShowTemplateGallery(!nextDraft.template_settings.template_id);
  }, [resume.id]);

  useEffect(() => {
    if (resultFocus?.anchor === "resume-suggestions-result") {
      setActiveAssistTab("suggestions");
    }
    if (resultFocus?.anchor === "resume-versions-result") {
      setActiveAssistTab("versions");
    }
  }, [resultFocus?.nonce, resultFocus?.anchor]);

  useEffect(() => {
    const element = paperRef.current;
    if (!element) return;
    const timer = window.setTimeout(() => {
      const ratio = element.scrollHeight / (297 * 96 / 25.4);
      const pages = Math.max(1, Math.ceil(ratio));
      setOverflow(pages > 1 ? `当前约 ${pages} 页，可继续编辑或导出多页 PDF。` : null);
    }, 120);
    return () => window.clearTimeout(timer);
  }, [draft]);

  async function saveResume() {
    setOperationBusy("save-resume");
    try {
      await request(`/resumes/${resume.id}`, { method: "PUT", body: JSON.stringify(toResumePayload(normalizeResumeDraft(draft))) });
      await reload();
      setMessage("简历草稿已保存。");
    } catch (error) {
      setMessage(error.message);
    } finally {
      setOperationBusy("");
    }
  }

  async function saveVersion() {
    setOperationBusy("save-version");
    try {
      const version = await request("/resume-versions", {
        method: "POST",
        body: JSON.stringify({
          resume_id: resume.id,
          target_job_id: selectedJobId || null,
          title: `${draft.content.basic.role} 定制版`,
          content: normalizeResumeDraft(draft).content,
          template_settings: normalizeResumeDraft(draft).template_settings,
        }),
      });
      await reload();
      setMessage(`已保存简历版本：${version.title}`);
    } catch (error) {
      setMessage(error.message);
    } finally {
      setOperationBusy("");
    }
  }

  async function updateVersion() {
    const version = currentVersions[0];
    if (!version) {
      await saveVersion();
      return;
    }
    setOperationBusy("updateVersion");
    try {
      const updated = await request(`/resume-versions/${version.id}`, {
        method: "PUT",
        body: JSON.stringify({
          resume_id: resume.id,
          target_job_id: selectedJobId || null,
          title: `${draft.content.basic.role} 当前版本`,
          content: normalizeResumeDraft(draft).content,
          template_settings: normalizeResumeDraft(draft).template_settings,
        }),
      });
      await reload();
      setMessage(`已更新简历版本：${updated.title}`);
    } catch (error) {
      setMessage(error.message);
    } finally {
      setOperationBusy("");
    }
  }

  async function deleteResume() {
    setOperationBusy("deleteResume");
    try {
      await request(`/resumes/${resume.id}`, { method: "DELETE" });
      await reload();
      setMessage("简历已删除。");
    } catch (error) {
      setMessage(error.message);
    } finally {
      setOperationBusy("");
    }
  }

  async function deleteSuggestion(item) {
    setOperationBusy(`deleteSuggestion-${item.id}`);
    try {
      await request(`/suggestions/${item.id}`, { method: "DELETE" });
      await reload();
      setMessage("AI 建议已删除。");
    } catch (error) {
      setMessage(error.message);
    } finally {
      setOperationBusy("");
    }
  }

  async function cleanupGeneratedRecords() {
    setOperationBusy("cleanupGeneratedRecords");
    try {
      const result = await request("/generated-records/cleanup", {
        method: "POST",
        body: JSON.stringify({ dry_run: false }),
      });
      await reload();
      setMessage(`清理历史建议完成：共清理 ${result.total} 条生成型历史记录。`);
    } catch (error) {
      setMessage(error.message);
    } finally {
      setOperationBusy("");
    }
  }

  async function deleteExport(item) {
    setOperationBusy(`deleteExport-${item.id}`);
    try {
      await request(`/pdf-exports/${item.id}`, { method: "DELETE" });
      await reload();
      setMessage("删除导出记录完成。");
    } catch (error) {
      setMessage(error.message);
    } finally {
      setOperationBusy("");
    }
  }

  async function suggest() {
    setOperationBusy("resume-suggestions");
    setAiRun({ stage: "preparing_context", message: "准备上下文：正在读取当前简历版本和目标岗位。", elapsed_ms: 0 });
    try {
      const version = currentVersions[0] || await createVersionForDraft(resume.id, selectedJobId, draft, "AI 建议临时版本");
      setAiRun({ stage: "queued", message: "AI 建议任务已进入队列。", elapsed_ms: 0 });
      await submitAiTask({
        task_type: "resume-suggestions",
        input_context: { resume_version_id: version.id, target_job_id: selectedJobId || null, prompt_intent: "job-tailoring" },
        summary: `生成 ${version.title} 的简历建议`,
        schema_version: "resume-suggestions-v1",
      });
    } catch (error) {
      setAiRun({ stage: "failed", message: error.message, elapsed_ms: 0 });
      setMessage(error.message);
    } finally {
      setOperationBusy("");
    }
  }

  async function exportResume() {
    setOperationBusy("export-resume");
    try {
      const version = currentVersions[0] || await createVersionForDraft(resume.id, selectedJobId, draft, "导出版");
      const exportRecord = await request(`/resume-versions/${version.id}/export`, { method: "POST" });
      await reload();
      downloadExport(exportRecord);
      setMessage(exportRecord.status === "completed" ? "PDF 已生成并打开下载链接。" : `查看导出失败原因：${exportRecord.error_message || "PDF 生成失败，已打开 HTML 预览文件。"}`);
    } catch (error) {
      setMessage(error.message);
    } finally {
      setOperationBusy("");
    }
  }

  function downloadExport(exportRecord) {
    window.open(`${API}/pdf-exports/${exportRecord.id}/download`, "_blank", "noopener,noreferrer");
  }

  function selectTemplate(template) {
    setDraft((current) => ({
      ...current,
      content: template.id === "sysu-technical" && isStarterResumeContent(current.content)
        ? buildTechnicalTemplateSampleContent(current.content)
        : current.content,
      template_settings: {
        ...current.template_settings,
        ...template.defaultSettings,
        template_id: template.id,
      },
    }));
    setShowTemplateGallery(false);
  }

  function renderActiveResumeEditor() {
    if (activeResumeTab === "basic") return <ResumeBasicEditor draft={draft} setDraft={setDraft} />;
    if (activeResumeTab === "skills") return <ResumeSkillsEditor draft={draft} setDraft={setDraft} />;
    if (activeResumeTab === "settings") {
      return (
        <section className="resume-section-editor resume-template-settings">
          <div className="section-editor-head">
            <strong>模板设置</strong>
          </div>
          <div className="resume-entry-card">
            <div className="form-row two">
              <Field label="强调色">
                <input type="color" value={draft.template_settings.accent_color} onChange={(event) => setDraft({ ...draft, template_settings: { ...draft.template_settings, accent_color: event.target.value } })} />
              </Field>
              <Field label="密度">
                <CustomSelect
                  value={draft.template_settings.density}
                  onChange={(value) => setDraft({ ...draft, template_settings: { ...draft.template_settings, density: value } })}
                  options={[
                    { value: "standard", label: "标准" },
                    { value: "compact", label: "紧凑" },
                  ]}
                />
              </Field>
            </div>
          </div>
        </section>
      );
    }
    return <ResumeEntryEditor sectionKey={activeResumeTab} draft={draft} setDraft={setDraft} />;
  }

  if (showTemplateGallery) {
    return (
      <section className="page-stack resume-page">
        <PageHeader
          eyebrow="简历工作台"
          title="选择简历模板"
          description="先选择模板，再进入结构化编辑、可视化预览、版本保存和 PDF 导出。"
        />
        <ResumeTemplateGallery selectedTemplateId={draft.template_settings.template_id} onSelectTemplate={selectTemplate} />
      </section>
    );
  }

  return (
    <section className="page-stack resume-page resume-workbench-page">
      <div className="studio resume-workbench">
        <div className="resume-workbench-toolbar" aria-label="简历工作台工具条">
          <div className="resume-toolbar-context">
            <div className="resume-template-chip">
              <span>当前模板</span>
              <strong>{resolveResumeTemplate(draft.template_settings.template_id).name}</strong>
              <button className="secondary small" onClick={() => setShowTemplateGallery(true)}>更换模板</button>
            </div>
            <div className="resume-toolbar-field">
              <span>目标岗位</span>
              <CustomSelect
                value={selectedJobId}
                onChange={setSelectedJobId}
                options={jobs.map((job) => ({ value: job.id, label: `${job.company} · ${job.role}` }))}
              />
            </div>
          </div>
          <div className="studio-action-groups resume-workbench-actions" aria-label="简历操作">
            <div className="action-group primary">
              <button disabled={operationBusy === "resume-suggestions"} onClick={suggest}>{operationBusy === "resume-suggestions" ? "生成中..." : "生成 AI 建议"}</button>
              <button disabled={operationBusy === "export-resume"} onClick={exportResume}>{operationBusy === "export-resume" ? "导出中..." : "导出 PDF"}</button>
            </div>
            <div className="action-group">
              <button className="secondary" disabled={operationBusy === "save-resume"} onClick={saveResume}>{operationBusy === "save-resume" ? "保存中..." : "保存草稿"}</button>
              <button className="secondary" disabled={operationBusy === "save-version"} onClick={saveVersion}>{operationBusy === "save-version" ? "保存中..." : "保存版本"}</button>
              <button className="secondary" disabled={operationBusy === "updateVersion"} onClick={updateVersion}>{operationBusy === "updateVersion" ? "更新中..." : "更新当前版本"}</button>
            </div>
            <details className="resume-workbench-more">
              <summary>更多</summary>
              <div className="resume-more-menu">
                <button className="secondary" disabled={operationBusy === "cleanupGeneratedRecords"} onClick={cleanupGeneratedRecords}>{operationBusy === "cleanupGeneratedRecords" ? "清理中..." : "清理历史建议"}</button>
                <button className="ghost" disabled={operationBusy === "deleteResume"} onClick={deleteResume}>{operationBusy === "deleteResume" ? "删除中..." : "删除简历"}</button>
              </div>
            </details>
          </div>
        </div>
        {aiRun && (
          <div className="page-local-ai-surface">
            <AiStreamingSurface run={localAiRun} busy={operationBusy === "resume-suggestions"} processTranscript="" onRetry={suggest} />
          </div>
        )}
        <div className="studio-core resume-workbench-core">
          <section className="preview-frame resume-preview-workbench-canvas" aria-label="简历实时预览">
            <div className="preview-toolbar">
              <span>A4 实时预览</span>
              <div className="preview-actions">
                <button className="secondary small" onClick={() => setFullPreviewOpen(true)}>整页预览</button>
                <Badge tone={overflow ? "warning" : "success"}>{overflow ? "多页" : "约 1 页"}</Badge>
              </div>
            </div>
            <div className="paper-scroll resume-preview-canvas-stage">
              <ResumePreview resume={draft} paperRef={paperRef} />
            </div>
          </section>

          <aside className="resume-editor-console" aria-label="简历编辑控制台">
            <nav className="resume-section-tabs" aria-label="简历编辑章节">
              {RESUME_EDITOR_TABS.map((tab) => (
                <button
                  className={activeResumeTab === tab.key ? "active" : "secondary"}
                  key={tab.key}
                  type="button"
                  onClick={() => setActiveResumeTab(tab.key)}
                >
                  {tab.label}
                </button>
              ))}
            </nav>
            <section className="panel editor resume-console-editor">
              <PanelTitle title="结构化编辑" description="当前章节会实时同步到左侧 A4 预览。" />
              {renderActiveResumeEditor()}
              {overflow ? <p className="success-note">{overflow}</p> : <p className="success-note">当前约 1 页。</p>}
            </section>
          </aside>
        </div>

        <section className="panel studio-assist" id="resume-suggestions-result">
          <div className="assist-tabs" role="tablist" aria-label="简历辅助信息">
            <button className={activeAssistTab === "suggestions" ? "active" : "secondary"} onClick={() => setActiveAssistTab("suggestions")}>AI 建议</button>
            <button className={activeAssistTab === "versions" ? "active" : "secondary"} onClick={() => setActiveAssistTab("versions")}>版本记录</button>
            <button className={activeAssistTab === "exports" ? "active" : "secondary"} onClick={() => setActiveAssistTab("exports")}>导出记录</button>
          </div>

          {activeAssistTab === "suggestions" && (
            <div className="assist-panel">
              <PanelTitle title="AI 建议" description="逐条审查，不会自动覆盖你的简历。" />
              {operationBusy === "resume-suggestions" && <AiSkeleton />}
              {traceableSuggestions.length ? traceableSuggestions.map((item) => (
                <article key={item.id} className="suggestion">
                  <div className="suggestion-head">
                    <strong>{item.source_section}</strong>
                    <Badge tone={item.status === "accepted" ? "success" : item.status === "rejected" ? "danger" : "neutral"}>{labelStatus(item.status)}</Badge>
                  </div>
                  <dl>
                    <dt>原文</dt>
                    <dd>{item.original}</dd>
                    <dt>建议</dt>
                    <dd>{item.proposed}</dd>
                    <dt>理由</dt>
                    <dd>{item.rationale}</dd>
                  </dl>
                  <div className="actions small-actions">
                    <button onClick={() => updateSuggestion(item.id, "accepted", reload, setMessage)}>接受</button>
                    <button className="secondary" onClick={() => updateSuggestion(item.id, "rejected", reload, setMessage)}>拒绝</button>
                    <button className="ghost" disabled={operationBusy === `deleteSuggestion-${item.id}`} onClick={() => deleteSuggestion(item)}>删除建议</button>
                  </div>
                </article>
              )) : (
                <EmptyState title="暂无真实 AI 建议" description="点击“生成 AI 建议”后，会展示可追踪的真实 AI 结果。" compact />
              )}
            </div>
          )}

          {activeAssistTab === "versions" && (
            <div className="assist-panel" id="resume-versions-result">
              <PanelTitle title="版本记录" description="跟踪保存的简历版本。" />
              <RecordList
                emptyTitle="暂无版本"
                items={currentVersions.map((version) => ({
                  id: version.id,
                  title: version.title,
                  meta: `${jobs.find((job) => job.id === version.target_job_id)?.role || "未关联目标岗位"} · ${labelStatus(version.export_status) || "未导出"}`,
                }))}
              />
            </div>
          )}

          {activeAssistTab === "exports" && (
            <div className="assist-panel">
              <PanelTitle title="导出记录" description="查看 PDF 导出状态和文件路径。" />
              <RecordList
                emptyTitle="暂无导出"
                items={currentExports.map((item) => ({
                  id: item.id,
                  title: labelStatus(item.status),
                  meta: item.file_path || item.error_message || "等待生成",
                  actions: (
                    <>
                      <button className="secondary small" onClick={() => downloadExport(item)}>下载导出</button>
                      <button className="ghost small" disabled={operationBusy === `deleteExport-${item.id}`} onClick={() => deleteExport(item)}>删除导出记录</button>
                    </>
                  ),
                }))}
              />
            </div>
          )}
        </section>
      </div>

      {fullPreviewOpen && (
        <div className="full-preview-modal" role="dialog" aria-modal="true" aria-label="A4 整页预览">
          <div className="full-preview-head">
            <div>
              <p className="eyebrow">A4 预览</p>
              <h3>整页预览</h3>
            </div>
            <div className="actions">
              <button className="secondary" onClick={exportResume}>导出 PDF</button>
              <button onClick={() => setFullPreviewOpen(false)}>关闭</button>
            </div>
          </div>
          <div className="full-preview-stage">
            <div className="full-preview-paper">
              <ResumePreview resume={draft} />
            </div>
          </div>
        </div>
      )}
    </section>
  );
}

async function createVersionForDraft(resumeId, selectedJobId, draft, title) {
  const normalizedDraft = normalizeResumeDraft(draft);
  return request("/resume-versions", {
    method: "POST",
    body: JSON.stringify({
      resume_id: resumeId,
      target_job_id: selectedJobId || null,
      title,
      content: normalizedDraft.content,
      template_settings: normalizedDraft.template_settings,
    }),
  });
}

function toResumePayload(resume) {
  const normalizedResume = normalizeResumeDraft(resume);
  return {
    title: normalizedResume.title,
    content: normalizedResume.content,
    template_settings: normalizedResume.template_settings,
  };
}

function updateBasic(setDraft, key, value) {
  setDraft((draft) => ({
    ...draft,
    content: { ...draft.content, basic: { ...draft.content.basic, [key]: value } },
  }));
}

function updateContent(setDraft, key, value) {
  setDraft((draft) => ({ ...draft, content: { ...draft.content, [key]: value } }));
}

function updateNestedBullets(setDraft, collection, index, value) {
  setDraft((draft) => {
    const nextItems = [...draft.content[collection]];
    const current = nextItems[index] || { bullets: [] };
    nextItems[index] = { ...current, bullets: value.split("\n").map((item) => item.trim()).filter(Boolean) };
    return { ...draft, content: { ...draft.content, [collection]: nextItems } };
  });
}

function createEmptyResumeEntry(sectionKey) {
  if (sectionKey === "education") return { date: "", school: "学校名称", major: "专业名称", degree: "学历/学位", description: "" };
  if (sectionKey === "projects") return { date: "", name: "项目名称", role: "负责角色", tech_stack: "", description: "", bullets: [] };
  if (sectionKey === "additional_experience") return { date: "", title: "经历名称", organization: "", role: "", description: "", bullets: [] };
  if (sectionKey === "internships") return { date: "", organization: "某科技公司", role: "实习岗位", description: "", bullets: [] };
  return { date: "", company: "某科技公司", role: "工作岗位", description: "", bullets: [] };
}

function updateResumeEntry(setDraft, sectionKey, index, key, value) {
  setDraft((draft) => {
    const nextItems = [...sanitizeList(draft.content[sectionKey])];
    nextItems[index] = { ...(nextItems[index] || createEmptyResumeEntry(sectionKey)), [key]: value };
    return { ...draft, content: { ...draft.content, [sectionKey]: nextItems } };
  });
}

function updateSectionVisible(setDraft, sectionKey, visible) {
  setDraft((draft) => ({
    ...draft,
    template_settings: {
      ...draft.template_settings,
      visible_sections: { ...draft.template_settings.visible_sections, [sectionKey]: visible },
    },
  }));
}

function addResumeEntry(setDraft, sectionKey) {
  setDraft((draft) => ({
    ...draft,
    content: { ...draft.content, [sectionKey]: [...sanitizeList(draft.content[sectionKey]), createEmptyResumeEntry(sectionKey)] },
  }));
}

function deleteResumeEntry(setDraft, sectionKey, index) {
  setDraft((draft) => ({
    ...draft,
    content: { ...draft.content, [sectionKey]: sanitizeList(draft.content[sectionKey]).filter((_, itemIndex) => itemIndex !== index) },
  }));
}

function moveResumeEntry(setDraft, sectionKey, index, direction) {
  setDraft((draft) => {
    const nextItems = [...sanitizeList(draft.content[sectionKey])];
    const targetIndex = index + direction;
    if (targetIndex < 0 || targetIndex >= nextItems.length) return draft;
    [nextItems[index], nextItems[targetIndex]] = [nextItems[targetIndex], nextItems[index]];
    return { ...draft, content: { ...draft.content, [sectionKey]: nextItems } };
  });
}

function ResumeSectionVisibility({ sectionKey, draft, setDraft }) {
  const visible = draft.template_settings.visible_sections?.[sectionKey] !== false;
  return (
    <label className="section-visibility">
      <input type="checkbox" checked={visible} onChange={(event) => updateSectionVisible(setDraft, sectionKey, event.target.checked)} />
      <span>在预览中显示{RESUME_SECTION_LABELS[sectionKey]}</span>
    </label>
  );
}

function ResumeTemplateGallery({ selectedTemplateId, onSelectTemplate }) {
  return (
    <section className="resume-template-gallery" aria-label="简历模板库">
      {RESUME_TEMPLATES.map((template, index) => (
        <button
          className={`resume-template-card ${template.previewClass} ${template.id === selectedTemplateId ? "active" : ""}`}
          key={template.id}
          onClick={() => onSelectTemplate(template)}
          type="button"
        >
          <div className="template-mini-paper" aria-hidden="true">
            <div className="template-mini-head"></div>
            <div className="template-mini-line wide"></div>
            <div className="template-mini-line"></div>
            <div className="template-mini-line short"></div>
            <div className="template-mini-section"></div>
            <div className="template-mini-line wide"></div>
            <div className="template-mini-line"></div>
            <div className="template-mini-line"></div>
          </div>
          <span className="template-index">{index + 1}</span>
          {template.recommended && <Badge tone="success">推荐</Badge>}
          <strong>{template.name}</strong>
          <p>{template.description}</p>
          <span className="template-tags">{template.tags.join(" / ")}</span>
        </button>
      ))}
    </section>
  );
}

function ResumeBasicEditor({ draft, setDraft }) {
  const linksValue = draft.content.basic.links.join("\n");
  return (
    <section className="resume-section-editor resume-basic-editor">
      <div className="section-editor-head">
        <strong>个人信息</strong>
      </div>
      <div className="resume-entry-card">
        <div className="form-row two">
          <Field label="姓名">
            <input value={draft.content.basic.name} onChange={(event) => updateBasic(setDraft, "name", event.target.value)} />
          </Field>
          <Field label="目标岗位">
            <input value={draft.content.basic.role} onChange={(event) => updateBasic(setDraft, "role", event.target.value)} />
          </Field>
        </div>
        <div className="form-row two">
          <Field label="电话">
            <input value={draft.content.basic.phone} onChange={(event) => updateBasic(setDraft, "phone", event.target.value)} />
          </Field>
          <Field label="邮箱">
            <input value={draft.content.basic.email} onChange={(event) => updateBasic(setDraft, "email", event.target.value)} />
          </Field>
        </div>
        <Field label="所在地">
          <input value={draft.content.basic.location} onChange={(event) => updateBasic(setDraft, "location", event.target.value)} />
        </Field>
        <Field label="链接，每行一个">
          <textarea
            value={linksValue}
            onChange={(event) => updateBasic(setDraft, "links", event.target.value.split("\n").map((item) => item.trim()).filter(Boolean))}
          />
        </Field>
      </div>
    </section>
  );
}

function ResumeSkillsEditor({ draft, setDraft }) {
  const visible = draft.template_settings.visible_sections?.skills !== false;
  return (
    <section className="resume-section-editor resume-skills-editor">
      <div className="section-editor-head">
        <label>
          <input type="checkbox" checked={visible} onChange={(event) => updateSectionVisible(setDraft, "skills", event.target.checked)} />
          <strong>个人技能</strong>
        </label>
      </div>
      <div className="resume-entry-card">
        <Field label="技能，逗号分隔">
          <textarea
            className="skills-textarea"
            value={draft.content.skills.join(", ")}
            onChange={(event) => updateContent(setDraft, "skills", event.target.value.split(",").map((item) => item.trim()).filter(Boolean))}
          />
        </Field>
      </div>
    </section>
  );
}

function ResumeEntryEditor({ sectionKey, draft, setDraft }) {
  const entries = sanitizeList(draft.content[sectionKey]);
  const visible = draft.template_settings.visible_sections?.[sectionKey] !== false;
  return (
    <section className="resume-section-editor">
      <div className="section-editor-head">
        <label>
          <input type="checkbox" checked={visible} onChange={(event) => updateSectionVisible(setDraft, sectionKey, event.target.checked)} />
          <strong>{RESUME_SECTION_LABELS[sectionKey]}</strong>
        </label>
        <button className="secondary small" type="button" onClick={() => addResumeEntry(setDraft, sectionKey)}>添加</button>
      </div>
      {entries.length ? entries.map((entry, index) => (
        <article className="resume-entry-card" key={`${sectionKey}-${index}`}>
          <div className="entry-card-actions">
            <span>#{index + 1}</span>
            <button className="ghost small" type="button" onClick={() => moveResumeEntry(setDraft, sectionKey, index, -1)}>上移</button>
            <button className="ghost small" type="button" onClick={() => moveResumeEntry(setDraft, sectionKey, index, 1)}>下移</button>
            <button className="ghost small" type="button" onClick={() => deleteResumeEntry(setDraft, sectionKey, index)}>删除</button>
          </div>
          <ResumeEntryFields sectionKey={sectionKey} entry={entry} index={index} setDraft={setDraft} />
        </article>
      )) : (
        <button className="empty-add-row" type="button" onClick={() => addResumeEntry(setDraft, sectionKey)}>添加{RESUME_SECTION_LABELS[sectionKey]}</button>
      )}
    </section>
  );
}

function ResumeEntryFields({ sectionKey, entry, index, setDraft }) {
  if (sectionKey === "education") {
    return (
      <>
        <div className="form-row two">
          <Field label="时间"><input value={entry.date} onChange={(event) => updateResumeEntry(setDraft, sectionKey, index, "date", event.target.value)} /></Field>
          <Field label="学校"><input value={entry.school} onChange={(event) => updateResumeEntry(setDraft, sectionKey, index, "school", event.target.value)} /></Field>
        </div>
        <div className="form-row two">
          <Field label="专业"><input value={entry.major} onChange={(event) => updateResumeEntry(setDraft, sectionKey, index, "major", event.target.value)} /></Field>
          <Field label="学历"><input value={entry.degree} onChange={(event) => updateResumeEntry(setDraft, sectionKey, index, "degree", event.target.value)} /></Field>
        </div>
      </>
    );
  }
  const titleKey = sectionKey === "projects" ? "name" : sectionKey === "additional_experience" ? "title" : sectionKey === "internships" ? "organization" : "company";
  const titleLabel = sectionKey === "projects" ? "项目名称" : sectionKey === "additional_experience" ? "经历名称" : sectionKey === "internships" ? "实习单位" : "公司";
  return (
    <>
      <div className="form-row two">
        <Field label="时间"><input value={entry.date} onChange={(event) => updateResumeEntry(setDraft, sectionKey, index, "date", event.target.value)} /></Field>
        <Field label={titleLabel}><input value={entry[titleKey]} onChange={(event) => updateResumeEntry(setDraft, sectionKey, index, titleKey, event.target.value)} /></Field>
      </div>
      <div className="form-row two">
        <Field label="角色"><input value={entry.role} onChange={(event) => updateResumeEntry(setDraft, sectionKey, index, "role", event.target.value)} /></Field>
        {sectionKey === "projects" && <Field label="技术栈"><input value={entry.tech_stack} onChange={(event) => updateResumeEntry(setDraft, sectionKey, index, "tech_stack", event.target.value)} /></Field>}
      </div>
      <Field label="描述">
        <textarea className="resume-long-textarea resume-description-textarea" value={entry.description} onChange={(event) => updateResumeEntry(setDraft, sectionKey, index, "description", event.target.value)} />
      </Field>
      <Field label="要点，每行一条">
        <textarea className="resume-long-textarea resume-bullets-textarea" value={sanitizeList(entry.bullets).join("\n")} onChange={(event) => updateResumeEntry(setDraft, sectionKey, index, "bullets", event.target.value.split("\n").map((item) => item.trim()).filter(Boolean))} />
      </Field>
    </>
  );
}

async function updateSuggestion(id, action, reload, setMessage) {
  try {
    await request(`/suggestions/${id}`, { method: "PATCH", body: JSON.stringify({ action }) });
    await reload();
    setMessage(action === "accepted" ? "建议已应用到简历版本。" : "建议已拒绝。");
  } catch (error) {
    setMessage(error.message);
  }
}

function ResumePreview({ resume, paperRef }) {
  const normalizedResume = normalizeResumeDraft(resume);
  const template = resolveResumeTemplate(normalizedResume.template_settings.template_id);
  if (template.id === "sysu-technical") return <TechnicalResumePreview resume={normalizedResume} paperRef={paperRef} />;
  return <ClassicSidebarResumePreview resume={normalizedResume} paperRef={paperRef} />;
}

function isSectionVisible(resume, sectionKey) {
  return resume.template_settings.visible_sections?.[sectionKey] !== false;
}

function ClassicSidebarResumePreview({ resume, paperRef }) {
  const content = resume.content;
  const accent = resume.template_settings.accent_color;
  const compact = resume.template_settings.density === "compact";
  return (
    <article className={`paper ${compact ? "compact" : ""}`} ref={paperRef} style={{ "--resume-accent": accent }}>
      <aside>
        <h1>{content.basic.name}</h1>
        <p className="role">{content.basic.role}</p>
        <div className="contact">
          <p>{content.basic.email}</p>
          <p>{content.basic.phone}</p>
          <p>{content.basic.location}</p>
          {content.basic.links.map((link) => <p key={link}>{link}</p>)}
        </div>
        <h2>技能</h2>
        <div className="skill-list">{content.skills.map((skill) => <span key={skill}>{skill}</span>)}</div>
      </aside>
      <main>
        {isSectionVisible(resume, "projects") && <ClassicResumeSection title="项目经历" items={content.projects} getTitle={(item) => item.name} />}
        {isSectionVisible(resume, "internships") && <ClassicResumeSection title="实习经历" items={content.internships} getTitle={(item) => item.organization} />}
        {isSectionVisible(resume, "experience") && <ClassicResumeSection title="工作经历" items={content.experience} getTitle={(item) => item.company} />}
        {isSectionVisible(resume, "education") && <ClassicEducationSection items={content.education} />}
      </main>
    </article>
  );
}

function ClassicResumeSection({ title, items, getTitle }) {
  if (!items.length) return null;
  return (
    <>
      <h2>{title}</h2>
      {items.map((item, index) => (
        <section key={`${title}-${index}`}>
          <h3>{getTitle(item)} <em>{item.role}</em></h3>
          {item.description && <p>{item.description}</p>}
          <ul>{sanitizeList(item.bullets).map((bullet) => <li key={bullet}>{bullet}</li>)}</ul>
        </section>
      ))}
    </>
  );
}

function ClassicEducationSection({ items }) {
  if (!items.length) return null;
  return (
    <>
      <h2>教育背景</h2>
      {items.map((item, index) => (
        <section key={`education-${index}`}>
          <h3>{item.school} <em>{item.degree}</em></h3>
          <p>{[item.date, item.major].filter(Boolean).join(" · ")}</p>
        </section>
      ))}
    </>
  );
}

function TechnicalResumePreview({ resume, paperRef }) {
  const content = resume.content;
  const accent = resume.template_settings.accent_color || "#315b26";
  return (
    <article className="paper technical-resume-paper" ref={paperRef} style={{ "--resume-accent": accent }}>
      <header className="technical-resume-hero">
        <div className="technical-avatar technical-hero-mark">{(content.basic.name || "求").slice(0, 1)}</div>
        <div className="technical-identity technical-identity-main">
          <h1>姓名：{content.basic.name || "求职者"}</h1>
          <p>求职意向：{content.basic.role || "目标岗位"}</p>
          <div className="technical-contact technical-contact-row">
            {content.basic.phone && <span>联系电话：{content.basic.phone}</span>}
            {content.basic.email && <span>邮箱：{content.basic.email}</span>}
            {content.basic.location && <span>所在地：{content.basic.location}</span>}
            {content.basic.links.map((link) => <span key={link}>{link}</span>)}
          </div>
        </div>
      </header>
      <main className="technical-resume-body">
        {isSectionVisible(resume, "education") && <TechnicalEducationSection items={content.education} />}
        {isSectionVisible(resume, "internships") && <TechnicalExperienceSection title="实习经历" items={content.internships} getTitle={(item) => item.organization} />}
        {isSectionVisible(resume, "experience") && <TechnicalExperienceSection title="工作经历" items={content.experience} getTitle={(item) => item.company} />}
        {isSectionVisible(resume, "projects") && <TechnicalExperienceSection title="项目经历" items={content.projects} getTitle={(item) => item.name} />}
        {isSectionVisible(resume, "additional_experience") && <TechnicalExperienceSection title="其他经历" items={content.additional_experience} getTitle={(item) => item.title || item.organization} />}
        {isSectionVisible(resume, "skills") && content.skills.length > 0 && (
          <section className="technical-section">
            <TechnicalSectionTitle title="个人技能" />
            <div className="technical-skills technical-skill-cloud">
              {content.skills.map((skill) => <span key={skill}>{skill}</span>)}
            </div>
          </section>
        )}
      </main>
    </article>
  );
}

function TechnicalSectionTitle({ title }) {
  return <h2 className="technical-section-title"><span className="technical-section-rule" aria-hidden="true"></span>{title}</h2>;
}

function TechnicalEducationSection({ items }) {
  if (!items.length) return null;
  return (
    <section className="technical-section">
      <TechnicalSectionTitle title="教育背景" />
      {items.map((item, index) => (
        <div className="technical-edu-row" key={`technical-education-${index}`}>
          <strong>{item.date}</strong>
          <strong>{item.school}</strong>
          <strong>{item.major}</strong>
          <strong>{item.degree}</strong>
        </div>
      ))}
    </section>
  );
}

function TechnicalExperienceSection({ title, items, getTitle }) {
  if (!items.length) return null;
  return (
    <section className="technical-section">
      <TechnicalSectionTitle title={title} />
      {items.map((item, index) => (
        <article className="technical-entry" key={`${title}-${index}`}>
          <div className="technical-entry-head technical-entry-meta">
            <strong>{item.date}</strong>
            <strong>{getTitle(item)}</strong>
            <strong>{item.role}</strong>
          </div>
          {item.description && <p className="technical-entry-detail"><strong className="technical-entry-label">项目描述：</strong>{item.description}</p>}
          {item.tech_stack && <p className="technical-entry-detail"><strong className="technical-entry-label">技术栈：</strong>{item.tech_stack}</p>}
          <ul className="technical-bullet-list">
            {sanitizeList(item.bullets).map((bullet) => <li key={bullet}>{bullet}</li>)}
          </ul>
        </article>
      ))}
    </section>
  );
}

const emptyEvidenceForm = {
  evidence_type: "project-evidence",
  title: "",
  content: "",
  tags: "",
  related_skills: "",
  source_type: "manual",
};

function Evidence({
  evidenceItems,
  evidenceCandidates,
  selectedEvidenceId,
  setSelectedEvidenceId,
  evidenceUsage,
  setEvidenceUsage,
  reload,
  refreshEvidenceItemsData,
  refreshEvidenceCandidatesData,
  setEvidenceItems,
  setEvidenceCandidates,
  setMessage,
  operationBusy,
  setOperationBusy,
  submitAiTask,
}) {
  const [form, setForm] = useState(emptyEvidenceForm);
  const [filterType, setFilterType] = useState("");
  const [aiRun, setAiRun] = useState(null);
  const visibleItems = evidenceItems.filter((item) => !filterType || item.evidence_type === filterType);
  const selectedItem = evidenceItems.find((item) => item.id === selectedEvidenceId) || visibleItems[0];
  const localAiRun = normalizeStreamAiRun(aiRun || {}, "");

  async function saveEvidence(event) {
    event.preventDefault();
    setOperationBusy("save-evidence");
    try {
      await request("/evidence-items", {
        method: "POST",
        body: JSON.stringify({
          ...form,
          tags: form.tags.split(",").map((item) => item.trim()).filter(Boolean),
          related_skills: form.related_skills.split(",").map((item) => item.trim()).filter(Boolean),
        }),
      });
      setForm(emptyEvidenceForm);
      await reload();
      setMessage("真实素材已创建");
    } catch (error) {
      setMessage(error.message);
    } finally {
      setOperationBusy("");
    }
  }

  async function archiveEvidence(item) {
    setOperationBusy(`archive-evidence-${item.id}`);
    try {
      await request(`/evidence-items/${item.id}/archive`, { method: "POST" });
      await reload();
      setMessage("素材已归档");
    } catch (error) {
      setMessage(error.message);
    } finally {
      setOperationBusy("");
    }
  }

  async function restoreEvidence(item) {
    setOperationBusy(`restore-evidence-${item.id}`);
    try {
      await request(`/evidence-items/${item.id}/restore`, { method: "POST" });
      await reload();
      setMessage("恢复素材完成。");
    } catch (error) {
      setMessage(error.message);
    } finally {
      setOperationBusy("");
    }
  }

  async function deleteEvidence(item) {
    const previousItems = evidenceItems;
    setEvidenceItems((current) => current.filter((currentItem) => currentItem.id !== item.id));
    setOperationBusy(`delete-evidence-${item.id}`);
    setMessage("正在删除素材...");
    try {
      await request(`/evidence-items/${item.id}`, { method: "DELETE" });
      await refreshEvidenceItemsData();
      setMessage("素材已删除。");
    } catch (error) {
      setEvidenceItems(previousItems);
      setMessage(error.message);
    } finally {
      setOperationBusy("");
    }
  }

  async function extractCandidates() {
    setOperationBusy("extract-evidence");
    setAiRun({ stage: "preparing_context", message: "AI 正在思考：整理简历、匹配报告和策略素材。", elapsed_ms: 0 });
    try {
      await submitAiTask({
        task_type: "evidence-extraction",
        input_context: {},
        summary: "抽取候选素材",
        schema_version: "evidence-extraction-v1",
      });
      setAiRun({ stage: "queued", message: "素材抽取任务已进入队列。", elapsed_ms: 0 });
    } catch (error) {
      setAiRun({ stage: "failed", message: error.message, elapsed_ms: 0 });
      setMessage(error.message);
    } finally {
      setOperationBusy("");
    }
  }

  async function acceptCandidate(candidate) {
    setOperationBusy(`accept-candidate-${candidate.id}`);
    try {
      await request(`/evidence-candidates/${candidate.id}/accept`, { method: "POST", body: JSON.stringify({}) });
      await reload();
      setMessage("候选素材已确认入库");
    } catch (error) {
      setMessage(error.message);
    } finally {
      setOperationBusy("");
    }
  }

  async function editAndAccept(candidate) {
    setOperationBusy(`edit-candidate-${candidate.id}`);
    try {
      await request(`/evidence-candidates/${candidate.id}/accept`, {
        method: "POST",
        body: JSON.stringify({
          title: candidate.title,
          content: candidate.content,
          evidence_type: candidate.proposed_type,
          tags: candidate.tags,
          related_skills: candidate.related_skills,
        }),
      });
      await reload();
      setMessage("编辑后确认的候选素材已入库");
    } catch (error) {
      setMessage(error.message);
    } finally {
      setOperationBusy("");
    }
  }

  async function rejectCandidate(candidate) {
    setOperationBusy(`reject-candidate-${candidate.id}`);
    try {
      await request(`/evidence-candidates/${candidate.id}/reject`, { method: "POST" });
      await reload();
      setMessage("候选素材已拒绝");
    } catch (error) {
      setMessage(error.message);
    } finally {
      setOperationBusy("");
    }
  }

  async function deleteEvidenceCandidate(candidate) {
    const previousCandidates = evidenceCandidates;
    setEvidenceCandidates((current) => current.filter((item) => item.id !== candidate.id));
    setOperationBusy(`delete-candidate-${candidate.id}`);
    setMessage("正在删除候选素材...");
    try {
      await request(`/evidence-candidates/${candidate.id}`, { method: "DELETE" });
      await refreshEvidenceCandidatesData();
      setMessage("候选素材已删除。");
    } catch (error) {
      setEvidenceCandidates(previousCandidates);
      setMessage(error.message);
    } finally {
      setOperationBusy("");
    }
  }

  async function loadUsage(item) {
    setOperationBusy(`usage-evidence-${item.id}`);
    try {
      setSelectedEvidenceId(item.id);
      const usage = await request(`/evidence-items/${item.id}/usage`);
      setEvidenceUsage(usage);
    } catch (error) {
      setMessage(error.message);
    } finally {
      setOperationBusy("");
    }
  }

  return (
    <section className="page-stack">
      <PageHeader
        eyebrow="素材"
        title="求职素材库"
        description="沉淀用户确认的项目证据、技能证据、STAR 故事和量化成果，让后续 AI 输出有真实依据。"
        actions={<button disabled={operationBusy === "extract-evidence"} onClick={extractCandidates}>{operationBusy === "extract-evidence" ? "抽取中..." : "抽取候选素材"}</button>}
      />

      {aiRun && (
        <div className="page-local-ai-surface">
          <AiStreamingSurface run={localAiRun} busy={operationBusy === "extract-evidence"} processTranscript="" onRetry={extractCandidates} />
        </div>
      )}
      {operationBusy === "extract-evidence" && <AiSkeleton />}

      <div className="evidence-workspace">
        <section className="panel evidence-editor">
          <PanelTitle title="创建真实素材" description="只录入你确认过的经历和结果。" />
          <form className="form-grid" onSubmit={saveEvidence}>
            <Field label="类型">
              <CustomSelect
                value={form.evidence_type}
                onChange={(value) => setForm({ ...form, evidence_type: value })}
                options={EVIDENCE_SELECT_OPTIONS}
              />
            </Field>
            <Field label="标题">
              <input value={form.title} onChange={(event) => setForm({ ...form, title: event.target.value })} placeholder="真实项目或成果标题" required />
            </Field>
            <Field label="内容">
              <textarea value={form.content} onChange={(event) => setForm({ ...form, content: event.target.value })} placeholder="写清背景、行动、技术和结果" required />
            </Field>
            <Field label="标签，逗号分隔">
              <input value={form.tags} onChange={(event) => setForm({ ...form, tags: event.target.value })} />
            </Field>
            <Field label="相关技能，逗号分隔">
              <input value={form.related_skills} onChange={(event) => setForm({ ...form, related_skills: event.target.value })} />
            </Field>
            <button disabled={operationBusy === "save-evidence"} type="submit">{operationBusy === "save-evidence" ? "创建中..." : "创建真实素材"}</button>
          </form>
        </section>

        <section className="panel">
          <PanelTitle title="素材列表" description="按类型筛选，查看使用次数和来源。" />
          <div className="evidence-toolbar">
            <CustomSelect
              value={filterType}
              onChange={setFilterType}
              options={[{ value: "", label: "全部类型" }, ...EVIDENCE_SELECT_OPTIONS]}
            />
          </div>
          {visibleItems.length ? (
            <div className="evidence-list">
              {visibleItems.map((item) => (
                <article className={`evidence-card ${selectedItem?.id === item.id ? "active" : ""}`} key={item.id}>
                  <button className="ghost evidence-select" onClick={() => loadUsage(item)}>
                    <strong>{item.title}</strong>
                    <span>{EVIDENCE_TYPE_LABELS[item.evidence_type] || item.evidence_type} · {item.usage_count || 0} 次引用</span>
                  </button>
                  <p>{item.content}</p>
                  <div className="tag-row">
                    {[...item.tags, ...item.related_skills].slice(0, 8).map((tag) => <Badge key={tag}>{tag}</Badge>)}
                  </div>
                  <div className="small-actions">
                    <button className="secondary small" disabled={operationBusy === `archive-evidence-${item.id}`} onClick={() => archiveEvidence(item)}>归档</button>
                    <button className="secondary small" disabled={operationBusy === `restore-evidence-${item.id}`} onClick={() => restoreEvidence(item)}>恢复素材</button>
                    <button className="ghost small" disabled={operationBusy === `delete-evidence-${item.id}`} onClick={() => deleteEvidence(item)}>删除素材</button>
                  </div>
                </article>
              ))}
            </div>
          ) : (
            <EmptyState title="请创建或抽取真实求职素材" description="素材库为空时，AI 输出不会伪造 evidence_item_ids。" />
          )}
        </section>
      </div>

      <section className="panel" id="evidence-candidates-result">
        <PanelTitle title="AI 候选素材" description="候选不是事实，必须确认、编辑后确认或拒绝。" />
        {evidenceCandidates.length ? (
          <div className="candidate-list">
            {evidenceCandidates.slice(0, 8).map((candidate) => (
              <article className="candidate-card" key={candidate.id}>
                <div>
                  <Badge tone={candidate.status === "accepted" ? "success" : candidate.status === "rejected" ? "danger" : "warning"}>{labelStatus(candidate.status)}</Badge>
                  <h3>{candidate.title}</h3>
                  <p>{candidate.content}</p>
                  <small>{EVIDENCE_TYPE_LABELS[candidate.proposed_type] || candidate.proposed_type} · 置信度 {Math.round((candidate.confidence || 0) * 100)}% · {candidate.source_type}</small>
                </div>
                <div className="small-actions">
                  <button className="small" disabled={candidate.status !== "pending" || operationBusy === `accept-candidate-${candidate.id}`} onClick={() => acceptCandidate(candidate)}>确认</button>
                  <button className="secondary small" disabled={candidate.status !== "pending" || operationBusy === `edit-candidate-${candidate.id}`} onClick={() => editAndAccept(candidate)}>编辑后确认</button>
                  <button className="ghost small" disabled={candidate.status !== "pending" || operationBusy === `reject-candidate-${candidate.id}`} onClick={() => rejectCandidate(candidate)}>拒绝</button>
                  <button className="ghost small" disabled={operationBusy === `delete-candidate-${candidate.id}`} onClick={() => deleteEvidenceCandidate(candidate)}>删除候选</button>
                </div>
              </article>
            ))}
          </div>
        ) : (
          <EmptyState title="暂无候选素材" description="点击抽取候选素材，从已有真实简历、匹配报告、策略报告和面试准备包中生成待确认项。" compact />
        )}
      </section>

      <section className="panel">
        <PanelTitle title="引用记录" description="查看素材被策略、面试准备和简历建议引用的位置。" />
        {selectedItem && <p className="muted-line">当前素材：{selectedItem.title}</p>}
        {evidenceUsage.length ? (
          <div className="record-list">
            {evidenceUsage.map((usage) => (
              <div className="record-row" key={usage.id}>
                <strong>{usage.target_type}</strong>
                <span>{usage.purpose} · {usage.target_id}</span>
              </div>
            ))}
          </div>
        ) : (
          <EmptyState title="暂无引用记录" description="当 AI 输出使用这条素材后，会在这里显示引用位置。" compact />
        )}
      </section>
    </section>
  );
}

function Applications({ jobs, versions, applications, reload, setApplications, setMessage, operationBusy, setOperationBusy }) {
  const [activeStatus, setActiveStatus] = useState("all");
  const [creatingApplication, setCreatingApplication] = useState({
    job_id: jobs[0]?.id || "",
    resume_version_id: versions[0]?.id || "",
    status: "saved",
    notes: "",
    follow_up_date: "",
  });
  const [eventDraft, setEventDraft] = useState({
    application_id: applications[0]?.id || "",
    event_type: "follow-up",
    title: "",
    detail: "",
    due_date: "",
  });
  const visibleApplications = activeStatus === "all"
    ? applications
    : applications.filter((item) => item.status === activeStatus);

  useEffect(() => {
    setCreatingApplication((current) => ({
      ...current,
      job_id: current.job_id || jobs[0]?.id || "",
      resume_version_id: current.resume_version_id || versions[0]?.id || "",
    }));
  }, [jobs.length, versions.length]);

  useEffect(() => {
    setEventDraft((current) => ({
      ...current,
      application_id: current.application_id || applications[0]?.id || "",
    }));
  }, [applications.length]);

  async function createApplication(event) {
    event.preventDefault();
    if (!creatingApplication.job_id) {
      setMessage("请先创建目标岗位，再创建投递记录。");
      return;
    }
    setOperationBusy("creatingApplication");
    try {
      await request("/applications", {
        method: "POST",
        body: JSON.stringify({
          job_id: creatingApplication.job_id,
          status: creatingApplication.status,
          resume_version_id: creatingApplication.resume_version_id || null,
          pdf_export_id: null,
          notes: creatingApplication.notes,
          follow_up_date: creatingApplication.follow_up_date || null,
          interview_prep: [],
        }),
      });
      await reload();
      setCreatingApplication({
        job_id: jobs[0]?.id || "",
        resume_version_id: versions[0]?.id || "",
        status: "saved",
        notes: "",
        follow_up_date: "",
      });
      setMessage("投递记录已创建。");
    } catch (error) {
      setMessage(error.message);
    } finally {
      setOperationBusy("");
    }
  }

  async function move(application, status) {
    setOperationBusy(`application-${application.id}`);
    try {
      await request(`/applications/${application.id}`, {
        method: "PUT",
        body: JSON.stringify({
          job_id: application.job_id,
          status,
          resume_version_id: application.resume_version_id,
          pdf_export_id: application.pdf_export_id,
          notes: application.notes,
          follow_up_date: application.follow_up_date,
          interview_prep: application.interview_prep,
        }),
      });
      await reload();
      setMessage("投递状态已更新。");
    } catch (error) {
      setMessage(error.message);
    } finally {
      setOperationBusy("");
    }
  }

  async function deleteApplication(item) {
    const previousApplications = applications;
    setApplications((current) => current.filter((application) => application.id !== item.id));
    setOperationBusy(`delete-application-${item.id}`);
    setMessage("正在删除投递记录...");
    try {
      await request(`/applications/${item.id}`, { method: "DELETE" });
      await reload();
      setMessage("投递记录已删除。");
    } catch (error) {
      setApplications(previousApplications);
      setMessage(error.message);
    } finally {
      setOperationBusy("");
    }
  }

  async function updateApplicationEvent(event, payload) {
    setOperationBusy(`update-event-${event.id}`);
    try {
      await request(`/application-events/${event.id}`, { method: "PUT", body: JSON.stringify(payload) });
      await reload();
      setMessage("投递事件已更新。");
    } catch (error) {
      setMessage(error.message);
    } finally {
      setOperationBusy("");
    }
  }

  async function deleteApplicationEvent(event) {
    setOperationBusy(`delete-event-${event.id}`);
    try {
      await request(`/application-events/${event.id}`, { method: "DELETE" });
      await reload();
      setMessage("投递事件已删除。");
    } catch (error) {
      setMessage(error.message);
    } finally {
      setOperationBusy("");
    }
  }

  async function createApplicationEvent(event) {
    event.preventDefault();
    if (!eventDraft.application_id) {
      setMessage("请先创建投递记录，再创建跟进事件。");
      return;
    }
    setOperationBusy("creatingApplicationEvent");
    try {
      await request(`/applications/${eventDraft.application_id}/events`, {
        method: "POST",
        body: JSON.stringify({
          event_type: eventDraft.event_type,
          title: eventDraft.title,
          detail: eventDraft.detail,
          due_date: eventDraft.due_date || null,
        }),
      });
      await reload();
      setEventDraft({
        application_id: applications[0]?.id || "",
        event_type: "follow-up",
        title: "",
        detail: "",
        due_date: "",
      });
      setMessage("跟进事件已创建，会同步到 Dashboard 最近动态。");
    } catch (error) {
      setMessage(error.message);
    } finally {
      setOperationBusy("");
    }
  }

  return (
    <section className="page-stack">
      <PageHeader
        eyebrow="投递"
        title="投递管道"
        description="按状态筛选并纵向扫描投递记录，避免左右拖动页面。"
      />
      <form className="panel application-create" onSubmit={createApplication}>
        <PanelTitle title="创建投递记录" description="把真实目标岗位、简历版本和跟进计划记录到管道中。" />
        <div className="form-row">
          <Field label="目标岗位">
            <CustomSelect
              value={creatingApplication.job_id}
              onChange={(value) => setCreatingApplication({ ...creatingApplication, job_id: value })}
              options={jobs.map((job) => ({ value: job.id, label: `${job.company} · ${job.role}` }))}
            />
          </Field>
          <Field label="简历版本">
            <CustomSelect
              value={creatingApplication.resume_version_id}
              onChange={(value) => setCreatingApplication({ ...creatingApplication, resume_version_id: value })}
              options={[{ value: "", label: "暂不关联" }, ...versions.map((version) => ({ value: version.id, label: version.title }))]}
            />
          </Field>
          <Field label="状态">
            <CustomSelect
              value={creatingApplication.status}
              onChange={(value) => setCreatingApplication({ ...creatingApplication, status: value })}
              options={APPLICATION_COLUMNS.map((status) => ({ value: status, label: labelStatus(status) }))}
            />
          </Field>
        </div>
        <div className="form-row two">
          <Field label="跟进日期">
            <input type="date" value={creatingApplication.follow_up_date} onChange={(event) => setCreatingApplication({ ...creatingApplication, follow_up_date: event.target.value })} />
          </Field>
          <Field label="备注">
            <input value={creatingApplication.notes} onChange={(event) => setCreatingApplication({ ...creatingApplication, notes: event.target.value })} placeholder="投递渠道、联系人或下一步动作" />
          </Field>
        </div>
        <div className="form-actions">
          <button disabled={!jobs.length || operationBusy === "creatingApplication"}>
            {operationBusy === "creatingApplication" ? "创建中..." : "创建投递记录"}
          </button>
        </div>
      </form>
      <form className="panel application-create" onSubmit={createApplicationEvent}>
        <PanelTitle title="创建跟进事件" description="记录面试、跟进、邮件草稿或其他推进动作。" />
        <div className="form-row">
          <Field label="投递记录">
            <CustomSelect
              value={eventDraft.application_id}
              onChange={(value) => setEventDraft({ ...eventDraft, application_id: value })}
              options={applications.map((application) => {
                const job = jobs.find((jobItem) => jobItem.id === application.job_id);
                return { value: application.id, label: `${job?.company || "未知公司"} · ${job?.role || application.status}` };
              })}
            />
          </Field>
          <Field label="事件类型">
            <CustomSelect
              value={eventDraft.event_type}
              onChange={(value) => setEventDraft({ ...eventDraft, event_type: value })}
              options={[
                { value: "follow-up", label: "跟进" },
                { value: "interview", label: "面试" },
                { value: "note", label: "备注" },
                { value: "email-draft", label: "邮件草稿" },
              ]}
            />
          </Field>
          <Field label="日期">
            <input type="date" value={eventDraft.due_date} onChange={(event) => setEventDraft({ ...eventDraft, due_date: event.target.value })} />
          </Field>
        </div>
        <div className="form-row two">
          <Field label="标题">
            <input required value={eventDraft.title} onChange={(event) => setEventDraft({ ...eventDraft, title: event.target.value })} placeholder="例如：三天后跟进 HR" />
          </Field>
          <Field label="详情">
            <input value={eventDraft.detail} onChange={(event) => setEventDraft({ ...eventDraft, detail: event.target.value })} placeholder="记录上下文或下一步动作" />
          </Field>
        </div>
        <div className="form-actions">
          <button disabled={!applications.length || operationBusy === "creatingApplicationEvent"}>
            {operationBusy === "creatingApplicationEvent" ? "创建中..." : "创建跟进事件"}
          </button>
        </div>
      </form>
      <div className="application-filters" role="tablist" aria-label="投递状态筛选">
        <button className={activeStatus === "all" ? "active" : "secondary"} onClick={() => setActiveStatus("all")}>
          全部 <span>{applications.length}</span>
        </button>
        {APPLICATION_COLUMNS.map((status) => {
          const count = applications.filter((item) => item.status === status).length;
          return (
            <button className={activeStatus === status ? "active" : "secondary"} key={status} onClick={() => setActiveStatus(status)}>
              {labelStatus(status)} <span>{count}</span>
            </button>
          );
        })}
      </div>

      <div className="application-list">
        {visibleApplications.length ? visibleApplications.map((item) => {
          const job = jobs.find((jobItem) => jobItem.id === item.job_id);
          const version = versions.find((versionItem) => versionItem.id === item.resume_version_id);
          const followUp = getFollowUpHealth(item);
          return (
            <article className="application-row" key={item.id}>
              <div className="application-main">
                <Badge>{labelStatus(item.status)}</Badge>
                <div>
                  <strong>{job?.role || "未知岗位"}</strong>
                  <span>{job?.company || "未关联公司"}</span>
                </div>
              </div>
              <div className="application-crm-meta">
                <span>简历：{version?.title || "未关联简历版本"}</span>
                <span>跟进：{item.follow_up_date || "未设置"}</span>
                <Badge tone={followUp.tone}>{followUp.label}</Badge>
              </div>
              <p>{item.notes || followUp.action}</p>
              <CustomSelect
                disabled={operationBusy === `application-${item.id}`}
                value={item.status}
                onChange={(value) => move(item, value)}
                options={APPLICATION_COLUMNS.map((status) => ({ value: status, label: labelStatus(status) }))}
              />
              <button className="ghost small" disabled={operationBusy === `delete-application-${item.id}`} onClick={() => deleteApplication(item)}>删除投递</button>
            </article>
          );
        }) : (
          <EmptyState title="暂无投递记录" description="当前筛选条件下没有投递记录。" />
        )}
      </div>
    </section>
  );
}

function Strategy({
  jobs,
  resumes,
  versions,
  applications,
  strategyReports,
  jobPriorityScores,
  interviewPrepPacks,
  reload,
  refreshStrategyReportsData,
  refreshJobPriorityScoresData,
  refreshInterviewPrepPacksData,
  setStrategyReports,
  setJobPriorityScores,
  setInterviewPrepPacks,
  setMessage,
  submitAiTask,
  resultFocus,
}) {
  const [busy, setBusy] = useState("");
  const [aiRun, setAiRun] = useState(null);
  const [streamText, setStreamText] = useState("");
  const localAiRun = normalizeStreamAiRun(aiRun || {}, streamText);
  const latestReport = strategyReports[0];
  const [selectedJobId, setSelectedJobId] = useState(jobs.find((job) => job.status !== "archived")?.id || jobs[0]?.id || "");
  const [selectedVersionId, setSelectedVersionId] = useState(versions[0]?.id || "");
  const selectedJob = jobs.find((job) => job.id === selectedJobId) || jobs.find((job) => job.status !== "archived") || jobs[0];
  const selectedVersion = versions.find((version) => version.id === selectedVersionId) || versions.find((version) => version.target_job_id === selectedJob?.id) || versions[0];
  const hasSourceData = resumes.length > 0 && (jobs.length > 0 || applications.length > 0);
  const conversion = applications.length
    ? Math.round((applications.filter((item) => ["interview", "offer"].includes(item.status)).length / applications.length) * 100)
    : 0;

  useEffect(() => {
    if (!selectedJobId && jobs[0]) {
      setSelectedJobId(jobs.find((job) => job.status !== "archived")?.id || jobs[0].id);
    }
  }, [jobs, selectedJobId]);

  useEffect(() => {
    if (!selectedVersionId && versions[0]) {
      setSelectedVersionId(versions.find((version) => version.target_job_id === selectedJob?.id)?.id || versions[0].id);
    }
  }, [versions, selectedVersionId, selectedJob?.id]);

  async function runStrategy() {
    setBusy("strategy");
    setStreamText("");
    setAiRun({ stage: "queued", message: "AI 正在思考：准备生成策略报告。", elapsed_ms: 0 });
    try {
      await submitAiTask({
        task_type: "career-strategy",
        input_context: { trigger: "manual" },
        summary: "生成求职策略报告",
        schema_version: "career-strategy-v1",
      });
      setAiRun({ stage: "queued", message: "策略报告任务已进入队列。", elapsed_ms: 0 });
    } catch (error) {
      setAiRun({ stage: "failed", message: error.message, elapsed_ms: 0 });
      setMessage(error.message);
    } finally {
      setBusy("");
    }
  }

  async function runPriority() {
    setBusy("priority");
    setAiRun({ stage: "calling_model", message: "调用模型：正在生成岗位优先级。", elapsed_ms: 0 });
    try {
      await submitAiTask({
        task_type: "job-priority",
        input_context: { include_archived: false },
        summary: "生成岗位优先级",
        schema_version: "job-priority-v1",
      });
      setAiRun({ stage: "queued", message: "岗位优先级任务已进入队列。", elapsed_ms: 0 });
    } catch (error) {
      setAiRun({ stage: "failed", message: error.message, elapsed_ms: 0 });
      setMessage(error.message);
    } finally {
      setBusy("");
    }
  }

  async function runPrepPack() {
    if (!selectedJob || !selectedVersion) {
      setMessage("请先准备目标岗位和简历版本。");
      return;
    }
    setBusy("prep");
    setStreamText("");
    setAiRun({ stage: "queued", message: "AI 正在思考：准备生成面试准备包。", elapsed_ms: 0 });
    try {
      await submitAiTask({
        task_type: "interview-prep",
        input_context: { job_id: selectedJob.id, resume_version_id: selectedVersion.id },
        summary: `生成 ${selectedJob.company} · ${selectedJob.role} 面试准备包`,
        schema_version: "interview-prep-v1",
      });
      setAiRun({ stage: "queued", message: "面试准备任务已进入队列。", elapsed_ms: 0 });
    } catch (error) {
      setAiRun({ stage: "failed", message: error.message, elapsed_ms: 0 });
      setMessage(error.message);
    } finally {
      setBusy("");
    }
  }

  async function deleteStrategyReport(report) {
    const previousReports = strategyReports;
    setStrategyReports((current) => current.filter((item) => item.id !== report.id));
    setBusy(`delete-strategy-${report.id}`);
    setMessage("正在删除策略报告...");
    try {
      await request(`/strategy-reports/${report.id}`, { method: "DELETE" });
      await refreshStrategyReportsData();
      setMessage("策略报告已删除。");
    } catch (error) {
      setStrategyReports(previousReports);
      setMessage(error.message);
    } finally {
      setBusy("");
    }
  }

  async function deleteJobPriorityScore(score) {
    const previousScores = jobPriorityScores;
    setJobPriorityScores((current) => current.filter((item) => item.id !== score.id));
    setBusy(`delete-priority-${score.id}`);
    setMessage("正在删除岗位优先级...");
    try {
      await request(`/job-priority-scores/${score.id}`, { method: "DELETE" });
      await refreshJobPriorityScoresData();
      setMessage("岗位优先级已删除。");
    } catch (error) {
      setJobPriorityScores(previousScores);
      setMessage(error.message);
    } finally {
      setBusy("");
    }
  }

  async function deleteInterviewPrepPack(pack) {
    const previousPacks = interviewPrepPacks;
    setInterviewPrepPacks((current) => current.filter((item) => item.id !== pack.id));
    setBusy(`delete-prep-${pack.id}`);
    setMessage("正在删除面试准备包...");
    try {
      await request(`/interview-prep-packs/${pack.id}`, { method: "DELETE" });
      await refreshInterviewPrepPacksData();
      setMessage("面试准备包已删除。");
    } catch (error) {
      setInterviewPrepPacks(previousPacks);
      setMessage(error.message);
    } finally {
      setBusy("");
    }
  }

  return (
    <section className="page-stack">
      <PageHeader
        eyebrow="策略"
        title="AI 求职策略驾驶舱"
        description="基于真实简历、目标岗位、匹配报告和投递记录，判断下一步应该投什么、改什么、准备什么。"
        actions={(
          <>
            <button disabled={!hasSourceData || busy === "strategy"} onClick={runStrategy}>
              {busy === "strategy" ? "生成中..." : "生成策略报告"}
            </button>
            <button className="secondary" disabled={!hasSourceData || busy === "priority"} onClick={runPriority}>
              {busy === "priority" ? "评分中..." : "生成岗位优先级"}
            </button>
            <button className="secondary" disabled={!selectedJob || !selectedVersion || busy === "prep"} onClick={runPrepPack}>
              {busy === "prep" ? "准备中..." : "生成面试准备包"}
            </button>
          </>
        )}
      />

      {!hasSourceData ? (
        <EmptyState title="策略数据不足" description="请先创建真实简历、岗位和投递记录，再生成 AI 求职策略。" />
      ) : (
        <div className="strategy-grid">
          {(aiRun || busy || streamText) && (
            <section className="panel strategy-wide page-local-ai-surface">
              <AiStreamingSurface
                run={localAiRun}
                busy={busy}
                processTranscript={streamText}
                onRetry={busy === "prep" ? runPrepPack : runStrategy}
              />
              <AiRunStatus run={aiRun} />
              {busy && <AiSkeleton />}
              {streamText && (
                <div className="stream-panel">
                  <strong>流式生成中</strong>
                  <p>以下内容仍在生成中，保存完成后才会成为正式 AI 结果。</p>
                  <pre>{streamText}</pre>
                  {aiRun?.stage === "failed" && <button className="secondary" onClick={busy === "prep" ? runPrepPack : runStrategy}>回退同步重试</button>}
                </div>
              )}
            </section>
          )}
          <section className="panel strategy-wide strategy-context">
            <PanelTitle title="决策上下文" description="生成面试准备包时会使用这里选中的岗位和简历版本。" />
            <div className="form-row">
              <Field label="目标岗位">
                <CustomSelect
                  value={selectedJob?.id || ""}
                  onChange={setSelectedJobId}
                  options={jobs.map((job) => ({ value: job.id, label: `${job.company} · ${job.role}` }))}
                />
              </Field>
              <Field label="简历版本">
                <CustomSelect
                  value={selectedVersion?.id || ""}
                  onChange={setSelectedVersionId}
                  options={versions.map((version) => ({ value: version.id, label: version.title }))}
                />
              </Field>
            </div>
          </section>

          <section className="panel strategy-wide strategy-overview">
            <PanelTitle title="核心指标" description="这些指标用于判断求职方向是否需要调整。" />
            <div className="strategy-metrics">
              <Metric label="目标岗位" value={jobs.length} detail="当前跟踪的岗位数量" />
              <Metric label="简历版本" value={versions.length} detail="可用于投递的版本" />
              <Metric label="投递记录" value={applications.length} detail="已有跟进样本" />
              <Metric label="面试转化" value={`${conversion}%`} detail="面试和 offer 占比" tone={conversion ? "normal" : "warning"} />
            </div>
          </section>

          <section className="panel strategy-wide strategy-report-panel" id="strategy-report-result">
            <PanelTitle title="AI 下一步建议" description={latestReport ? `最近生成：${new Date(latestReport.created_at).toLocaleString()}` : "还没有策略报告。"} />
            {latestReport ? (
              <div className="strategy-report">
                <div className="result-toolbar">
                  <button className="ghost small" disabled={busy === `delete-strategy-${latestReport.id}`} onClick={() => deleteStrategyReport(latestReport)}>删除策略报告</button>
                </div>
                <h4>{latestReport.direction_analysis}</h4>
                <StrategyList title="简历问题" items={latestReport.resume_gaps} />
                <StrategyList title="投递策略" items={latestReport.application_strategy} />
                <StrategyList title="风险提醒" items={latestReport.risks} />
                <StrategyList title="下一步行动" items={latestReport.next_actions} />
              </div>
            ) : (
              <EmptyState title="暂无策略报告" description="点击“生成策略报告”，让 AI 根据当前真实数据给出下一步动作。" compact />
            )}
          </section>

          <section className="panel strategy-wide" id="job-priority-result">
            <PanelTitle title="岗位优先级" description="优先投递、改简历后投递、暂不建议投递。" />
            {jobPriorityScores.length ? (
              <div className="priority-list">
                {jobPriorityScores.map((score) => (
                  <article className="priority-row" key={score.id}>
                    <div>
                      <Badge tone={priorityTone(score.priority_bucket)}>{score.priority_bucket}</Badge>
                      <strong>{score.company} · {score.role}</strong>
                      <span>{score.reason}</span>
                      {score.blocking_gaps?.length > 0 && <small>阻塞：{score.blocking_gaps.join("、")}</small>}
                    </div>
                    <div className="priority-action">
                      <strong>{score.score}</strong>
                      <span>{score.recommended_next_action}</span>
                      <button className="ghost small" disabled={busy === `delete-priority-${score.id}`} onClick={() => deleteJobPriorityScore(score)}>删除</button>
                    </div>
                  </article>
                ))}
              </div>
            ) : (
              <EmptyState title="暂无岗位优先级" description="点击“生成岗位优先级”，系统会按优先投递、改简历后投递、暂不建议投递分组。" compact />
            )}
          </section>

          <section className="panel strategy-wide" id="interview-prep-result">
            <PanelTitle title="面试准备包" description="围绕目标岗位和真实简历版本生成可复用准备材料。" />
            {interviewPrepPacks.length ? (
              <div className="prep-pack-list">
                {interviewPrepPacks.slice(0, 3).map((pack) => (
                  <article className="prep-pack" key={pack.id}>
                    <div className="prep-pack-head">
                      <strong>{jobTitle(jobs, pack.job_id)}</strong>
                      <div className="small-actions">
                        <Badge tone={pack.generation_status === "failed" ? "danger" : "success"}>{labelAiStatus(pack.generation_status)}</Badge>
                        <button className="ghost small" disabled={busy === `delete-prep-${pack.id}`} onClick={() => deleteInterviewPrepPack(pack)}>删除准备包</button>
                      </div>
                    </div>
                    <StrategyList title="技术题" items={pack.technical_questions} />
                    <StrategyList title="项目深挖" items={pack.project_deep_dive_questions} />
                    <StrategyList title="行为面试" items={pack.behavioral_questions} />
                    <StrategyList title="自我介绍" items={pack.self_introduction_outline} />
                    <StrategyList title="反问问题" items={pack.interviewer_questions} />
                    <StrategyList title="弱点防守" items={pack.weak_point_defense_notes} />
                  </article>
                ))}
              </div>
            ) : (
              <EmptyState title="暂无面试准备包" description="选择已有岗位和简历版本后，点击“生成面试准备包”。" compact />
            )}
          </section>
        </div>
      )}
    </section>
  );
}

function StrategyList({ title, items }) {
  return (
    <div className="strategy-list">
      <h5>{title}</h5>
      {(items || []).length ? (
        <ul>
          {items.map((item) => <li key={item}>{item}</li>)}
        </ul>
      ) : (
        <p className="muted compact-text">暂无内容</p>
      )}
    </div>
  );
}

function priorityTone(bucket) {
  if (bucket === "优先投递") return "success";
  if (bucket === "暂不建议投递") return "danger";
  return "warning";
}

function jobTitle(jobs, jobId) {
  const job = jobs.find((item) => item.id === jobId);
  return job ? `${job.company} · ${job.role}` : "目标岗位";
}

function Settings({ configStatus, configHealth, reload, setMessage, operationBusy, setOperationBusy }) {
  const database = configStatus?.database;
  const redis = configStatus?.redis;
  const ai = configStatus?.ai;
  const storage = configStatus?.storage;
  const frontend = configStatus?.frontend;
  const exportsStatus = configStatus?.exports;
  const readiness = configStatus?.production_readiness;
  const readinessChecks = readiness?.checks || {};
  const generatedRecords = configStatus?.generated_records;
  const aiRuntime = configStatus?.ai_runtime;
  const aiCache = aiRuntime?.cache;
  const streaming = aiRuntime?.streaming;

  async function cleanupGeneratedRecords() {
    setOperationBusy("settings-cleanupGeneratedRecords");
    try {
      const result = await request("/generated-records/cleanup", {
        method: "POST",
        body: JSON.stringify({ dry_run: false }),
      });
      await reload();
      setMessage(`清理历史建议完成：共清理 ${result.total} 条生成型历史记录。`);
    } catch (error) {
      setMessage(error.message);
    } finally {
      setOperationBusy("");
    }
  }

  async function clearAiCache() {
    setOperationBusy("settings-clearAiCache");
    try {
      const result = await request("/ai/cache", { method: "DELETE" });
      await request("/ai/runtime-status");
      await reload();
      setMessage(`清空 AI 缓存完成：${result.deleted} 条。`);
    } catch (error) {
      setMessage(error.message);
    } finally {
      setOperationBusy("");
    }
  }

  return (
    <section className="page-stack">
      <PageHeader
        eyebrow="设置"
        title="运行配置"
        description="查看当前 API、AI、数据库和缓存配置状态；敏感字段不会在页面展示。"
        actions={(
          <>
            <button className="secondary" disabled={operationBusy === "settings-clearAiCache"} onClick={clearAiCache}>{operationBusy === "settings-clearAiCache" ? "清理中..." : "清空 AI 缓存"}</button>
            <button className="secondary" disabled={operationBusy === "settings-cleanupGeneratedRecords"} onClick={cleanupGeneratedRecords}>{operationBusy === "settings-cleanupGeneratedRecords" ? "清理中..." : "清理历史建议"}</button>
          </>
        )}
      />
      <section className="panel settings-panel">
        <PanelTitle title="基础设施" description="生产环境必须使用 Postgres、真实 AI Provider、AI Key 和 strict 输出策略。" />
        <div className="settings-grid">
          <div>
            <span>当前 API 地址</span>
            <strong>{API}</strong>
          </div>
          <div>
            <span>AI</span>
            <strong>{ai ? `${ai.provider} / ${ai.model}` : "加载中"}</strong>
            <small>{ai?.configured ? "已配置" : "未配置"}</small>
          </div>
          <div>
            <span>AI 输出策略</span>
            <strong>{labelAiStatus(ai?.output_mode) || "加载中"}</strong>
            <small>{ai?.output_mode === "strict" ? "生产严格模式" : "允许规则降级"}</small>
          </div>
          <div>
            <span>Postgres</span>
            <strong>{database?.configured ? "已配置" : "未配置"}</strong>
            <small>{database?.host ? `${database.host}:${database.port}/${database.database}` : "等待生产数据库配置"}</small>
          </div>
          <div>
            <span>Redis</span>
            <strong>{redis?.configured ? "已配置" : "未配置"}</strong>
            <small>{redis?.host ? `${redis.host}:${redis.port}/${redis.database}` : "未接入缓存服务"}</small>
          </div>
          <div>
            <span>存储模式</span>
            <strong>{storage?.mode || "postgres-relational"}</strong>
            <small>{storage?.postgres_enabled ? "业务存储正在使用 Postgres relational" : "生产环境必须启用 Postgres relational"}</small>
          </div>
          <div>
            <span>生产就绪</span>
            <strong>{readiness?.ready ? "通过" : "未通过"}</strong>
            <small>{readiness?.required ? "当前按生产门禁检查" : "当前不是生产环境"}</small>
          </div>
          <div>
            <span>上线检查</span>
            <strong>{readiness?.ready ? "可以上线" : "需要处理"}</strong>
            <small>{readiness?.required ? "生产环境变量正在强制检查" : "生产环境变量未强制启用"}</small>
          </div>
          <div>
            <span>Postgres 门禁</span>
            <strong>{readinessChecks.postgres?.ok ? "通过" : "未通过"}</strong>
            <small>{readinessChecks.postgres?.detail || "等待后端状态"}</small>
          </div>
          <div>
            <span>AI Provider 门禁</span>
            <strong>{readinessChecks.ai_provider?.ok ? "通过" : "未通过"}</strong>
            <small>{readinessChecks.ai_provider?.detail || "等待后端状态"}</small>
          </div>
          <div>
            <span>前端构建</span>
            <strong>{frontend?.index_exists ? "已生成" : "缺失"}</strong>
            <small>{readinessChecks.frontend_build?.detail || "检查 frontend/dist/index.html"}</small>
          </div>
          <div>
            <span>静态资源</span>
            <strong>{frontend?.assets_exists ? "已生成" : "缺失"}</strong>
            <small>{readinessChecks.static_assets?.detail || "检查 frontend/dist/assets"}</small>
          </div>
          <div>
            <span>PDF 导出目录</span>
            <strong>{exportsStatus?.writable ? "可写" : "不可写"}</strong>
            <small>{readinessChecks.export_directory?.detail || "检查 backend/exports 权限"}</small>
          </div>
          <div>
            <span>健康检查</span>
            <strong>{configHealth ? "已返回" : "加载中"}</strong>
            <small>{configHealth ? `Postgres ${configHealth.postgres?.status} / 导出目录 ${configHealth.exports?.status}` : "等待后端状态"}</small>
          </div>
          <div>
            <span>历史 AI 建议</span>
            <strong>{generatedRecords ? `${generatedRecords.untraceable_suggestions} 条不可追踪` : "加载中"}</strong>
            <small>清理不会删除真实简历、岗位、素材和投递</small>
          </div>
          <div>
            <span>历史降级输出</span>
            <strong>{generatedRecords ? `${generatedRecords.total} 条待处理` : "加载中"}</strong>
            <small>规则降级和不可追踪的结果不会作为正式 AI 成果展示</small>
          </div>
          <div>
            <span>AI 缓存</span>
            <strong>{aiCache?.enabled ? "已启用" : "未启用"}</strong>
            <small>{aiCache ? `TTL ${aiCache.ttl_seconds} 秒 / 命中 ${aiCache.hits || 0} 次` : "等待后端状态"}</small>
          </div>
          <div>
            <span>流式输出</span>
            <strong>{streaming?.enabled ? "已启用" : "未启用"}</strong>
            <small>{streaming?.transport ? `传输方式 ${streaming.transport}` : "等待后端状态"}</small>
          </div>
          <div>
            <span>最近 AI 耗时</span>
            <strong>{aiRuntime?.recent_calls?.[0] ? `${aiRuntime.recent_calls[0].duration_ms}ms` : "暂无记录"}</strong>
            <small>{aiRuntime?.recent_calls?.[0]?.cache_hit ? "缓存命中" : "真实模型或暂无命中"}</small>
          </div>
        </div>
      </section>
    </section>
  );
}

function ApplicationSummary({ application, jobs }) {
  const job = jobs.find((jobItem) => jobItem.id === application.job_id);
  return (
    <div className="task-row">
      <div>
        <strong>{job?.role || "未知岗位"}</strong>
        <span>{job?.company || labelStatus(application.status)}</span>
      </div>
      <Badge tone="warning">{labelStatus(application.status)}</Badge>
    </div>
  );
}

function CustomSelect({ value, options, onChange, disabled = false, placeholder = "请选择" }) {
  const [open, setOpen] = useState(false);
  const ref = useRef(null);
  const selected = options.find((option) => option.value === value);

  useEffect(() => {
    function handlePointerDown(event) {
      if (ref.current && !ref.current.contains(event.target)) {
        setOpen(false);
      }
    }
    document.addEventListener("pointerdown", handlePointerDown);
    return () => document.removeEventListener("pointerdown", handlePointerDown);
  }, []);

  return (
    <div className={`custom-select ${open ? "open" : ""} ${disabled ? "disabled" : ""}`} ref={ref}>
      <button
        aria-expanded={open}
        className="custom-select-trigger"
        disabled={disabled}
        onClick={(event) => {
          event.preventDefault();
          setOpen((current) => !current);
        }}
        onKeyDown={(event) => {
          if (event.key === "Escape") setOpen(false);
        }}
        type="button"
      >
        <span className="custom-select-value">{selected?.label || placeholder}</span>
      </button>
      {open && (
        <div className="custom-select-menu" role="listbox">
          {options.map((option) => (
            <button
              aria-selected={option.value === value}
              className={option.value === value ? "custom-select-option active" : "custom-select-option"}
              key={option.value}
              onClick={(event) => {
                event.preventDefault();
                onChange(option.value);
                setOpen(false);
              }}
              role="option"
              type="button"
            >
              {option.label}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

function Field({ label, children }) {
  return (
    <label className="field">
      <span>{label}</span>
      {children}
    </label>
  );
}

function PanelTitle({ title, description }) {
  return (
    <div className="panel-title">
      <h3>{title}</h3>
      {description && <p>{description}</p>}
    </div>
  );
}

function Badge({ children, tone = "neutral" }) {
  return <span className={`badge ${tone}`}>{children}</span>;
}

function RecordList({ items, emptyTitle }) {
  if (!items.length) {
    return <EmptyState title={emptyTitle} description="暂无记录。" compact />;
  }
  return (
    <div className="record-list">
      {items.map((item) => (
        <div className="record-row" key={item.id}>
          <div>
            <strong>{item.title}</strong>
            <span>{item.meta}</span>
          </div>
          {item.actions && <div className="small-actions">{item.actions}</div>}
        </div>
      ))}
    </div>
  );
}

function EmptyState({ title, description, compact = false, children }) {
  return (
    <div className={`empty-state ${compact ? "compact" : ""}`}>
      <strong>{title}</strong>
      {description && <p>{description}</p>}
      {children && <div className="empty-actions">{children}</div>}
    </div>
  );
}

createRoot(document.getElementById("root")).render(<App />);
