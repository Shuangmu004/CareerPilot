from __future__ import annotations

from backend.app.ai_engine import load_ai_config, provider_for_config


def main() -> int:
    config = load_ai_config({"output_mode": "strict"})
    provider = provider_for_config(config)
    prompt = (
        "请只返回 JSON object，字段包含 requirements、responsibilities、keywords、"
        "seniority、risk_flags。岗位：Python FastAPI AI 应用开发工程师，负责后端接口和 LLM 集成。"
    )
    result = provider.generate_job_analysis(prompt)
    print(f"AI_OK provider={config.provider} model={config.model} chars={len(str(result))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
