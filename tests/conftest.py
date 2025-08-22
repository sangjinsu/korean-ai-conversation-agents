"""테스트 공통 설정 및 fixture 정의

pytest에서 사용할 공통 설정과 fixture들을 정의합니다.
"""

import pytest
import os
import sys
from unittest.mock import Mock, AsyncMock
from typing import Dict, Any, List

# 프로젝트 루트를 Python 경로에 추가
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from src.state import ChatState


@pytest.fixture
def mock_openai_response():
    """OpenAI API 응답을 모킹하는 fixture"""
    mock_response = Mock()
    mock_response.content = "테스트 응답입니다."
    return mock_response


@pytest.fixture
def mock_llm(mock_openai_response):
    """LangChain ChatOpenAI를 모킹하는 fixture"""
    mock = Mock()
    mock.invoke.return_value = mock_openai_response
    return mock


@pytest.fixture
def sample_chat_state() -> ChatState:
    """테스트용 채팅 상태 fixture"""
    return {
        "messages": [],
        "turn_count": 0,
        "current_agent": "questioner",
        "current_phase": "think",
        "prepared_content": "",
        "thinking_process": "",
        "is_finished": False
    }


@pytest.fixture
def chat_state_with_messages() -> ChatState:
    """메시지가 있는 채팅 상태 fixture"""
    return {
        "messages": [
            {
                "speaker": "questioner",
                "content": "안녕하세요! 오늘 어떻게 지내고 계신가요?",
                "turn": 1,
                "timestamp": "2024-01-01T00:00:00"
            },
            {
                "speaker": "answerer",
                "content": "안녕하세요! 좋은 하루 보내고 있어요. 감사합니다!",
                "turn": 2,
                "timestamp": "2024-01-01T00:01:00"
            }
        ],
        "turn_count": 2,
        "current_agent": "questioner",
        "current_phase": "think",
        "prepared_content": "",
        "thinking_process": "",
        "is_finished": False
    }


@pytest.fixture
def mock_env_vars(monkeypatch):
    """환경변수를 모킹하는 fixture"""
    monkeypatch.setenv("OPENAI_API_KEY", "test-api-key")
    monkeypatch.setenv("LLM_MODEL", "gpt-3.5-turbo")
    monkeypatch.setenv("LLM_TEMPERATURE", "0.7")
    monkeypatch.setenv("DEBUG", "false")


@pytest.fixture
def completed_chat_state() -> ChatState:
    """완료된 대화 상태 fixture (최대 턴 수에 도달)"""
    messages = []
    for i in range(1, 11):  # 10턴의 대화
        if i % 2 == 1:  # 홀수 턴: 질문자
            messages.append({
                "speaker": "questioner",
                "content": f"{i}번째 질문입니다.",
                "turn": i,
                "timestamp": f"2024-01-01T00:{i:02d}:00"
            })
        else:  # 짝수 턴: 답변자
            messages.append({
                "speaker": "answerer", 
                "content": f"{i}번째 답변입니다.",
                "turn": i,
                "timestamp": f"2024-01-01T00:{i:02d}:00"
            })
    
    return {
        "messages": messages,
        "turn_count": 10,
        "current_agent": "finished",
        "current_phase": "end",
        "prepared_content": "",
        "thinking_process": "",
        "is_finished": True
    }


@pytest.fixture
def mock_graph():
    """LangGraph를 모킹하는 fixture"""
    mock = Mock()
    mock.astream = AsyncMock()
    return mock


@pytest.fixture(autouse=True)
def setup_test_environment(tmp_path, monkeypatch):
    """테스트 환경 자동 설정"""
    # 임시 디렉토리로 작업 디렉토리 변경
    monkeypatch.chdir(tmp_path)
    
    # 테스트용 환경변수 설정
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("LLM_MODEL", "gpt-3.5-turbo")
    monkeypatch.setenv("LLM_TEMPERATURE", "0.7")
    
    return tmp_path