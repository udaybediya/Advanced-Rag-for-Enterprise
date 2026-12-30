from langchain_groq import ChatGroq

from app.config.env import GROQ_API_KEY

MODEL_NAME = "openai/gpt-oss-20b"
TIMEOUT = 90  # seconds
MAX_TOKENS = 4096  # for one answer

# What the user sees when Groq refuses a request: its status code -> (message, our status)
GROQ_ERRORS = {
    401: ("The AI model is unavailable: the Groq API key is missing or wrong.", 503),
    413: ("This chat is too long for the AI model. Please start a new chat.", 413),
    429: ("The AI model has reached its usage limit. Please wait a minute and try again.", 503),
}
DEFAULT_ERROR = ("The AI model couldn't answer. Please try again.", 502)


class MainModelError(Exception):
    """The main model gave no answer. The text is safe to show to the user."""

    def __init__(self, message, status):
        super().__init__(message)
        self.status = status


class MainModel:
    """The model that writes the answers. It runs on Groq."""

    def __init__(self, client):
        self.client = client

    def answer(self, system_prompt, message, history=()):
        """Answer a message. history holds the earlier {question, answer} turns, oldest first."""
        messages = [{"role": "system", "content": system_prompt}]
        for turn in history:
            messages.append({"role": "user", "content": turn["question"]})
            messages.append({"role": "assistant", "content": turn["answer"]})
        messages.append({"role": "user", "content": message})

        try:
            text = (self.client.invoke(messages).content or "").strip()
        except Exception as e:
            print(f"The main model failed: {e}")
            raise MainModelError(*GROQ_ERRORS.get(getattr(e, "status_code", None), DEFAULT_ERROR)) from e
        if not text:
            raise MainModelError(
                "The AI model returned an empty answer. Please try again.",
                502,
            )

        return text


def m_model():
    """Connect to the main model. Nothing is downloaded."""

    client = ChatGroq(
        api_key=GROQ_API_KEY,
        model=MODEL_NAME,
        temperature=0.7,
        max_tokens=MAX_TOKENS,
        timeout=TIMEOUT,
    )

    return MainModel(client)
