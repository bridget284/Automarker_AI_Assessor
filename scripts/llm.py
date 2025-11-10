import os

from langchain_anthropic import ChatAnthropic
from langchain_openai import AzureChatOpenAI


def generate_llm(model, **kwargs):
    """
    Generate an LLM instance based on the provided model name.
    """
    # TODO: to be extended to other models 
    accepted = {"claude-3-5-sonnet-20241022", "gpt-4o-mini"}

    if model not in accepted:
        raise ValueError(f"Unsupported model: {model}. Allowed models: {accepted}")

    temperature = kwargs.get("temperature", 0)
    max_tokens = kwargs.get("max_tokens", 1024)
    timeout = kwargs.get("timeout", None)
    max_retries = kwargs.get("max_retries", 2)
    callback_manager = kwargs.get("model_kwargs", {}).get("callback_manager", None)

    mapper = {
        "claude": {
            "class": ChatAnthropic,
            "params": {
                "model": model,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "anthropic_api_key": os.environ["ANTHROPIC_API_KEY"],
                "timeout": timeout,
                "max_retries": max_retries,
                "model_kwargs": {
                    "callback_manager": callback_manager,
                },
            },
        },
        "gpt": {
            "class": AzureChatOpenAI,
            "params": {
                "model": model,
                "azure_deployment": model,
                "api_version": kwargs.get("api_version", "2025-01-01-preview"),
                "temperature": temperature,
                "max_tokens": max_tokens,
                "api_key": os.environ.get("AZURE_OPENAI_API_KEY"),
                "azure_endpoint": os.environ.get("AZURE_OPENAI_ENDPOINT"),
                "timeout": timeout,
                "max_retries": max_retries,
            },
        },
    }
    if "claude" in model:
        llm_class = mapper["claude"]["class"]
        params = mapper["claude"]["params"]
        params["model"] = model
        return llm_class(**params)

    if "gpt" in model:
        llm_class = mapper["gpt"]["class"]
        params = mapper["gpt"]["params"]
        params["model"] = model
        return llm_class(**params)
