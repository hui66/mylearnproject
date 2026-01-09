import os
from typing import List, Optional
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage, BaseMessage
from langchain_community.chat_message_histories import ChatMessageHistory
from langchain_openai import ChatOpenAI
from app.logger.loggerConfig import logger
from app.models import Message as MessageModel, create_tables, get_db
from app.configenv import settings
from sqlalchemy.orm import Session
import uuid

# 创建 LLM
llm = ChatOpenAI(
    temperature=0.7,
    model="glm-4",
    openai_api_key=settings.zhipu_api_key,
    openai_api_base="https://open.bigmodel.cn/api/paas/v4/"
)


class ConversationManager:
    def __init__(self):
        self.histories = {}  # 用于存储不同会话的历史记录
        create_tables()  # 确保数据库表存在

    def get_history(self, conversation_id: str) -> ChatMessageHistory:
        """获取指定会话的历史记录，如果不存在则创建新的"""
        if conversation_id not in self.histories:
            self.histories[conversation_id] = ChatMessageHistory()
            # 从数据库加载历史记录
            self.load_history_from_db(conversation_id)
        return self.histories[conversation_id]

    def load_history_from_db(self, conversation_id: str):
        """从数据库加载历史记录到内存"""
        history = self.get_history(conversation_id)

        # 从数据库获取历史消息
        db = next(get_db())
        try:
            db_messages = db.query(MessageModel).filter(
                MessageModel.conversation_id == conversation_id
            ).order_by(MessageModel.timestamp).all()

            # 清空当前历史记录
            history.clear()

            # 根据角色添加消息到历史记录
            for db_message in db_messages:
                if db_message.role == "user":
                    history.add_user_message(db_message.content)
                elif db_message.role == "assistant":
                    history.add_ai_message(db_message.content)
                elif db_message.role == "system":
                    history.add_message(SystemMessage(content=db_message.content))
        except Exception as e:
            logger.error(f"从数据库加载历史记录失败: {str(e)}")
        finally:
            db.close()

    def save_message_to_db(self, conversation_id: str, role: str, content: str):
        """保存消息到数据库"""
        db = next(get_db())
        try:
            db_message = MessageModel(
                conversation_id=conversation_id,
                role=role,
                content=content
            )
            db.add(db_message)
            db.commit()
        except Exception as e:
            logger.error(f"保存消息到数据库失败: {str(e)}")
            db.rollback()
        finally:
            db.close()

    def add_user_message(self, conversation_id: str, content: str):
        """添加用户消息"""
        history = self.get_history(conversation_id)
        history.add_user_message(content)
        self.save_message_to_db(conversation_id, "user", content)

    def add_ai_message(self, conversation_id: str, content: str):
        """添加AI消息"""
        history = self.get_history(conversation_id)
        history.add_ai_message(content)
        self.save_message_to_db(conversation_id, "assistant", content)

    def add_system_message(self, conversation_id: str, content: str):
        """添加系统消息"""
        history = self.get_history(conversation_id)
        history.add_message(SystemMessage(content=content))
        self.save_message_to_db(conversation_id, "system", content)

    def clear_history(self, conversation_id: str):
        """清空指定会话的历史记录"""
        if conversation_id in self.histories:
            self.histories[conversation_id].clear()

        # 同时从数据库中删除相关记录
        db = next(get_db())
        try:
            db.query(MessageModel).filter(
                MessageModel.conversation_id == conversation_id
            ).delete()
            db.commit()
        except Exception as e:
            logger.error(f"清空数据库历史记录失败: {str(e)}")
            db.rollback()
        finally:
            db.close()

    def get_all_conversations(self) -> List[str]:
        """获取所有会话ID"""
        db = next(get_db())
        try:
            conversation_ids = db.query(MessageModel.conversation_id).distinct().all()
            return [cid[0] for cid in conversation_ids]
        except Exception as e:
            logger.error(f"获取所有会话ID失败: {str(e)}")
            return []
        finally:
            db.close()

    def get_conversation_count(self) -> int:
        """获取会话总数"""
        db = next(get_db())
        try:
            count = db.query(MessageModel.conversation_id).distinct().count()
            return count
        except Exception as e:
            logger.error(f"获取会话总数失败: {str(e)}")
            return 0
        finally:
            db.close()

    def clear_all_histories(self):
        """清空所有历史记录"""
        self.histories.clear()

        # 同时清空数据库中的所有消息
        db = next(get_db())
        try:
            db.query(MessageModel).delete()
            db.commit()
        except Exception as e:
            logger.error(f"清空所有数据库历史记录失败: {str(e)}")
            db.rollback()
        finally:
            db.close()


# 创建全局会话管理器实例
conversation_manager = ConversationManager()


def chat_completion(messages: List[dict], model: str = "glm-4", temperature: float = 0.7):
    """
    调用智谱AI进行聊天补全
    """
    try:
        # 更新模型参数
        llm_with_params = llm.bind(model=model, temperature=temperature)
        # 使用 LangChain 的 invoke 方法调用
        response = llm_with_params.invoke(messages)
        return response
    except Exception as e:
        logger.error(f"调用智谱AI API失败: {str(e)}")
        raise e


def chat_with_context(
        user_input: str,
        conversation_id: Optional[str] = None,
        system_prompt: Optional[str] = None,
        model: str = "glm-4",
        temperature: float = 0.7
) -> tuple[str, str]:
    """
    带上下文的聊天函数
    """
    # 如果没有提供会话ID，则生成一个新的
    if not conversation_id:
        conversation_id = str(uuid.uuid4())

    # 获取或创建会话历史
    history = conversation_manager.get_history(conversation_id)

    # 如果有系统提示词且是新会话，添加系统消息
    if system_prompt and len(history.messages) == 0:
        conversation_manager.add_system_message(conversation_id, system_prompt)

    # 添加用户消息到历史记录
    conversation_manager.add_user_message(conversation_id, user_input)

    # 准备发送给AI的消息列表，添加上下文标记
    messages = []

    # 添加一个系统消息，指导AI如何处理历史记录
    context_instruction = SystemMessage(content="以下是之前的对话历史。请参考这些信息来回答用户当前的问题。当前问题是最后一条消息。")
    messages.append(context_instruction)

    for message in history.messages:
        if isinstance(message, HumanMessage):
            messages.append(HumanMessage(content=f"[用户消息] {message.content}"))
        elif isinstance(message, AIMessage):
            messages.append(AIMessage(content=f"[AI回复] {message.content}"))
        elif isinstance(message, SystemMessage):
            messages.append(SystemMessage(content=message.content))

    # 添加当前用户输入
    messages.append(HumanMessage(content=f"[当前问题] {user_input}"))

    # 调用AI
    response = chat_completion(messages, model, temperature)
    ai_response = response.content

    # 添加AI回复到历史记录
    conversation_manager.add_ai_message(conversation_id, ai_response)

    return ai_response, conversation_id


def get_conversation_history(conversation_id: str) -> List[dict]:
    """
    获取指定会话的历史记录
    """
    history = conversation_manager.get_history(conversation_id)
    result = []
    for message in history.messages:
        if isinstance(message, HumanMessage):
            result.append({"role": "user", "content": message.content})
        elif isinstance(message, AIMessage):
            result.append({"role": "assistant", "content": message.content})
        elif isinstance(message, SystemMessage):
            result.append({"role": "system", "content": message.content})
    return result


def clear_conversation_history(conversation_id: str):
    """
    清空指定会话的历史记录
    """
    conversation_manager.clear_history(conversation_id)


def get_all_conversation_ids() -> List[str]:
    """
    获取所有会话ID
    """
    return conversation_manager.get_all_conversations()


def clear_all_conversations():
    """
    清空所有会话历史
    """
    conversation_manager.clear_all_histories()


if __name__ == "__main__":
    # 示例：使用带上下文的聊天
    user_input = "你好，今天天气怎么样？"
    ai_response, conversation_id = chat_with_context(user_input)
    print(f"用户: {user_input}")
    print(f"AI: {ai_response}")
    print(f"会话ID: {conversation_id}")

    # 继续对话
    user_input2 = "昨天呢？"
    ai_response2, _ = chat_with_context(user_input2, conversation_id=conversation_id)
    print(f"用户: {user_input2}")
    print(f"AI: {ai_response2}")

    # 获取历史记录
    history = get_conversation_history(conversation_id)
    print("完整对话历史:")
    for msg in history:
        print(f"{msg['role']}: {msg['content']}")