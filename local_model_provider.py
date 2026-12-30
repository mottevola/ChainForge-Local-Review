"""Call project-local Ollama models from ChainForge. Registration uses @provider."""
from chainforge.providers import provider
import requests

MODELS = ['qwen2.5-local:1.5b', 'llama3.2:3b', 'deepseek-r1:1.5b']


def complete(prompt: str, model: str = MODELS[0], **kwargs) -> str:
    if model not in MODELS:
        raise ValueError("请选择已部署的本地模型")
    session = requests.Session()
    session.trust_env = False
    response = session.post(
        'http://127.0.0.1:11434/api/chat',
        json={'model': model, 'messages': [{'role': 'user', 'content': prompt}],
              'stream': False, 'keep_alive': 0,
              'options': {'temperature': 0, 'num_ctx': 2048, 'num_predict': 2048}},
        timeout=300,
    )
    response.raise_for_status()
    result = response.json()
    if result.get('done_reason') == 'length':
        raise ValueError("回答达到长度上限，请缩短输入后重试")
    answer = result.get('message', {}).get('content', '')
    if not answer.strip():
        raise ValueError("模型未生成最终回答")
    return answer


def register_local_model(name, model_id):
    def generate(prompt: str, **kwargs):
        return complete(prompt, model=model_id)
    provider(name=name, emoji="💻", category="model", rate_limit="sequential")(generate)


register_local_model("Qwen2.5 1.5B（本地）", MODELS[0])
register_local_model("Llama 3.2 3B（本地）", MODELS[1])
register_local_model("DeepSeek-R1 1.5B（本地）", MODELS[2])

# Keep previously saved workflows callable. The menu hides this legacy entry.
provider(name="本地模型", emoji="💻", category="model", models=MODELS, rate_limit="sequential")(complete)
