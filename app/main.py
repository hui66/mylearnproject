from fastapi import FastAPI, Depends, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from app.zhipuai import chat_with_context, get_conversation_history, clear_conversation_history, \
    get_all_conversation_ids, clear_all_conversations
import uvicorn
from fastapi.middleware.cors import CORSMiddleware  # 导入CORS中间件

app = FastAPI()

# 添加CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 在生产环境中应该指定具体的前端地址，如 ["http://localhost:5173"]
    allow_credentials=True,
    allow_methods=["*"],  # 允许所有HTTP方法
    allow_headers=["*"],  # 允许所有请求头
)


# Pydantic 模型定义
class Message(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    messages: List[Message]
    conversation_id: Optional[str] = None
    system_prompt: Optional[str] = None
    model: Optional[str] = "glm-4"
    temperature: Optional[float] = 0.7


class ChatResponse(BaseModel):
    response: str
    conversation_id: str


class GetHistoryRequest(BaseModel):
    conversation_id: str


class GetHistoryResponse(BaseModel):
    messages: List[Message]


class ClearHistoryRequest(BaseModel):
    conversation_id: str


class GetAllConversationsResponse(BaseModel):
    conversation_ids: List[str]


@app.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    try:
        # 获取最后一条用户消息作为输入
        user_message = request.messages[-1].content if request.messages else ""

        # 调用带上下文的聊天函数
        ai_response, conversation_id = chat_with_context(
            user_input=user_message,
            conversation_id=request.conversation_id,
            system_prompt=request.system_prompt,
            model=request.model,
            temperature=request.temperature
        )

        return ChatResponse(response=ai_response, conversation_id=conversation_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/get_history", response_model=GetHistoryResponse)
async def get_history_endpoint(request: GetHistoryRequest):
    try:
        messages = get_conversation_history(request.conversation_id)
        return GetHistoryResponse(messages=[Message(role=msg["role"], content=msg["content"]) for msg in messages])
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/clear_history")
async def clear_history_endpoint(request: ClearHistoryRequest):
    try:
        clear_conversation_history(request.conversation_id)
        return {"message": "历史记录已清空"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/clear_all_histories")
async def clear_all_histories_endpoint():
    try:
        clear_all_conversations()
        return {"message": "所有历史记录已清空"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/get_all_conversations", response_model=GetAllConversationsResponse)
async def get_all_conversations_endpoint():
    try:
        conversation_ids = get_all_conversation_ids()
        return GetAllConversationsResponse(conversation_ids=conversation_ids)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/")
async def root():
    return {"message": "欢迎使用聊天API！"}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)