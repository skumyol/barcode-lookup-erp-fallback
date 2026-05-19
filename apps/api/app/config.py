from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    query_word: str = "barkodu nedir"
    default_mode: str = "openrouter_web_search"
    cors_origins: str = "*"

    erp_mode: str = "mock"
    erp_database_url: str = ""
    erp_sql_query: str = ""

    search_provider: str = "mock"
    serper_api_key: str = ""
    google_cse_api_key: str = ""
    google_cse_id: str = ""
    serpapi_api_key: str = ""

    search_locale_gl: str = "tr"
    search_locale_hl: str = "tr"
    search_timeout_seconds: int = 20
    max_results: int = 10
    max_search_retries: int = 2
    min_confidence: float = 0.85

    enable_llm_judge: bool = False
    llm_judge_threshold: float = 0.75

    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-chat"

    openrouter_api_key: str = ""
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    openrouter_judge_model: str = "deepseek/deepseek-v4-flash"
    openrouter_search_model: str = "qwen/qwen3.6-flash"
    # OpenRouter model mappings for legacy modes (all LLMs now route through OpenRouter)
    openrouter_deepseek_judge_model: str = "deepseek/deepseek-v4-flash"
    openrouter_qwen_judge_model: str = "qwen/qwen3.6-flash"
    openrouter_qwen_search_model: str = "qwen/qwen3.6-flash"

    dashscope_api_key: str = ""
    qwen_model: str = "qwen3-max"
    qwen_responses_base_url: str = "https://dashscope-intl.aliyuncs.com/compatible-mode/v1"

    enable_search_cache: bool = True
    search_cache_ttl_seconds: int = 86400
    enable_cost_logging: bool = True

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
