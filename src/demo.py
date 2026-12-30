from app.config.env import GROQ_API_KEY
from langchain_groq import ChatGroq


model = ChatGroq(
    api_key=GROQ_API_KEY,
    model="openai/gpt-oss-20b",
    temperature=0.7,
    max_tokens=1000,
)

response=model.invoke('hello')
print(response)