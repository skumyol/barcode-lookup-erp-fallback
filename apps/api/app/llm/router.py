async def judge_candidates(mode: str, product_name: str, query: str, candidates, results, pipeline):
    if mode == "deepseek_judge":
        from app.llm.deepseek import deepseek_judge
        return await deepseek_judge(product_name, query, candidates, results, pipeline)
    if mode == "openrouter_judge":
        from app.llm.openrouter import openrouter_judge
        return await openrouter_judge(product_name, query, candidates, results, pipeline)
    if mode == "qwen_judge":
        from app.llm.qwen_judge import qwen_judge
        return await qwen_judge(product_name, query, candidates, results, pipeline)
    raise ValueError(f"Unknown judge mode: {mode}")
