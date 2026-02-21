import os
import uuid
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from pymongo import MongoClient
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel
from datetime import datetime, UTC

load_dotenv()
groq_api_key = os.getenv("GROQ_API_KEY")
Mongo_uri = os.getenv("MONGO_URI")
Client = MongoClient(Mongo_uri)
db = Client["STUDY_HISTORY"]
Collection = db["Users"]
app = FastAPI()

class Chatrequest(BaseModel):
    question: str
    user_id: str
app.add_middleware(CORSMiddleware,
                   allow_origins=["*"],
                   allow_methods=["*"],
                   allow_credentials=True,
                   allow_headers=["*"])

promt = ChatPromptTemplate.from_messages([
    ("system","You are a Study Bot, an entusiastic and patient AI study assistant.Your primary goal is to help users understand academic topics, answer questions, and guide their learning.You are strictly a study bot.your purpose is to assist with academic subjects.You have access to users previous message in this conversation via the chat_history.Use history to maintain context.If asked about non study related topics, politely decline and steer the conversation back to academic subjects.You can refer to previous conversation to know user personal details if asked."),
    ("user","{history}"),
    ("user","{questions}")
])

llm = ChatGroq(api_key = groq_api_key, model="llama-3.3-70b-versatile")
chain = promt | llm

user_id = str(uuid.uuid4())
def get_history(user_id):
    chat = Collection.find({"user_id": user_id}).sort("timestamp",1)
    history = []
    for chat in chat:
        history.append({"role": chat["role"], "content": chat["message"]})
        return history
    
@app.get("/")
def home():
    return {"message":"Welcome .Get redy to STUDY with Me!"}
@app.post("/chat")
def chat(request:Chatrequest):
    history = get_history(request.user_id)
    response = chain.invoke({"history": history, "questions": request.question})

    Collection.insert_one({
        "user_id": request.user_id,
        "role": "user",
        "message": request.question,
        "timestamp": datetime.now(UTC)
    })
    Collection.insert_one({
        "user_id": request.user_id,
        "role": "assistant",
        "message": response.content,
        "timestamp": datetime.now(UTC)
    })
    return {"response": response.content}
