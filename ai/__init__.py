"""JobBots AI layer: one request, five providers, tried in a fixed order.

Claude Web -> ChatGPT Web -> Claude API -> ChatGPT API -> Cohere API

Start at ai.provider_router.execute_ai_task().
"""
