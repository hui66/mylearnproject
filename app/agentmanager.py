from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
import sys
import os

# 添加项目根目录到Python路径，以便导入其他模块
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models import Agent, get_db
from zhipuai import create_agent, get_agent, get_all_agents, update_agent, delete_agent

# 创建API路由器
router = APIRouter(prefix="/agents", tags=["agents"])

# Pydantic模型定义
class AgentCreate(BaseModel):
    name: str
    description: str
    system_prompt: str

class AgentUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    system_prompt: Optional[str] = None

# 智能体管理API端点
@router.post("/", response_model=Agent)
async def create_new_agent(agent: AgentCreate):
    """创建新智能体"""
    try:
        created_agent = create_agent(name=agent.name, description=agent.description, system_prompt=agent.system_prompt)
        return created_agent
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/{agent_id}", response_model=Agent)
async def get_single_agent(agent_id: int):
    """获取单个智能体信息"""
    agent = get_agent(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    return agent

@router.get("/", response_model=List[Agent])
async def get_all_agents_endpoint():
    """获取所有智能体"""
    agents = get_all_agents()
    return agents

@router.put("/{agent_id}", response_model=Agent)
async def update_existing_agent(agent_id: int, agent_update: AgentUpdate):
    """更新智能体信息"""
    agent = get_agent(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    # 构建更新参数
    update_data = agent_update.dict(exclude_unset=True)
    
    updated_agent = update_agent(agent_id, **update_data)
    return updated_agent

@router.delete("/{agent_id}")
async def delete_existing_agent(agent_id: int):
    """删除智能体"""
    agent = get_agent(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    delete_agent(agent_id)
    return {"message": "Agent deleted successfully"}
