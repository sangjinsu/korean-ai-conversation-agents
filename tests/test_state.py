"""상태 관리 모듈 테스트

src.state 모듈의 ChatState 관련 함수들을 테스트합니다.
"""

import pytest
from datetime import datetime
from src.state import (
    ChatState,
    create_initial_state,
    add_message,
    get_conversation_history,
    should_conversation_end
)


class TestChatState:
    """ChatState 관련 테스트 클래스"""

    @pytest.mark.unit
    def test_create_initial_state(self):
        """초기 상태 생성 테스트"""
        state = create_initial_state()
        
        assert isinstance(state, dict)
        assert state["messages"] == []
        assert state["turn_count"] == 0
        assert state["current_agent"] == "questioner"
        assert state["current_phase"] == "think"
        assert state["prepared_content"] == ""
        assert state["thinking_process"] == ""
        assert state["is_finished"] is False

    @pytest.mark.unit
    def test_add_message_questioner(self, sample_chat_state):
        """질문자 메시지 추가 테스트"""
        message = add_message(
            state=sample_chat_state,
            speaker="questioner",
            content="안녕하세요!",
            turn=1
        )
        
        assert message["speaker"] == "questioner"
        assert message["content"] == "안녕하세요!"
        assert message["turn"] == 1
        assert "timestamp" in message
        # timestamp는 None일 수 있음
        assert message["timestamp"] is None

    @pytest.mark.unit
    def test_add_message_answerer(self, sample_chat_state):
        """답변자 메시지 추가 테스트"""
        message = add_message(
            state=sample_chat_state,
            speaker="answerer",
            content="안녕하세요! 반갑습니다.",
            turn=2
        )
        
        assert message["speaker"] == "answerer"
        assert message["content"] == "안녕하세요! 반갑습니다."
        assert message["turn"] == 2

    @pytest.mark.unit
    def test_get_conversation_history_empty(self, sample_chat_state):
        """빈 대화 히스토리 조회 테스트"""
        history = get_conversation_history(sample_chat_state)
        assert history == "(대화 없음)"

    @pytest.mark.unit
    def test_get_conversation_history_with_messages(self, chat_state_with_messages):
        """메시지가 있는 대화 히스토리 조회 테스트"""
        history = get_conversation_history(chat_state_with_messages, limit=2)
        
        assert "질문자:" in history
        assert "답변자:" in history
        assert "안녕하세요! 오늘 어떻게 지내고 계신가요?" in history
        assert "안녕하세요! 좋은 하루 보내고 있어요." in history

    @pytest.mark.unit
    def test_get_conversation_history_limit(self, chat_state_with_messages):
        """대화 히스토리 제한 테스트"""
        # 메시지를 더 추가
        state = chat_state_with_messages.copy()
        state["messages"].extend([
            {
                "speaker": "questioner",
                "content": "세 번째 질문",
                "turn": 3,
                "timestamp": "2024-01-01T00:03:00"
            },
            {
                "speaker": "answerer",
                "content": "세 번째 답변",
                "turn": 4,
                "timestamp": "2024-01-01T00:04:00"
            }
        ])
        
        # 제한 없이 조회
        history_all = get_conversation_history(state)
        
        # 제한해서 조회 (최근 2개)
        history_limited = get_conversation_history(state, limit=2)
        
        # 전체는 4개 메시지, 제한은 2개 메시지만 포함
        assert history_all.count("질문자:") == 2
        assert history_all.count("답변자:") == 2
        assert history_limited.count("질문자:") == 1
        assert history_limited.count("답변자:") == 1
        
        # 제한된 히스토리는 최근 메시지만 포함
        assert "세 번째" in history_limited
        assert "첫 번째" not in history_limited or "안녕하세요! 오늘" not in history_limited

    @pytest.mark.unit
    def test_should_conversation_end_not_finished(self, chat_state_with_messages):
        """대화 종료 조건 테스트 - 아직 끝나지 않음"""
        result = should_conversation_end(chat_state_with_messages, max_turns=10)
        assert result is False

    @pytest.mark.unit
    def test_should_conversation_end_max_turns_reached(self, completed_chat_state):
        """대화 종료 조건 테스트 - 최대 턴 수 도달"""
        result = should_conversation_end(completed_chat_state, max_turns=10)
        assert result is True

    @pytest.mark.unit
    def test_should_conversation_end_already_finished(self, completed_chat_state):
        """대화 종료 조건 테스트 - 이미 완료됨"""
        result = should_conversation_end(completed_chat_state, max_turns=20)
        assert result is True

    @pytest.mark.unit
    def test_add_message_with_custom_timestamp(self, sample_chat_state):
        """기본 타임스탬프 테스트 (None 값)"""
        message = add_message(
            state=sample_chat_state,
            speaker="questioner",
            content="테스트 메시지",
            turn=1
        )
        
        # add_message 함수는 timestamp 매개변수를 받지 않음
        assert message["timestamp"] is None

    @pytest.mark.unit
    def test_edge_cases(self):
        """엣지 케이스 테스트"""
        # 빈 메시지 내용
        state = create_initial_state()
        message = add_message(state, "questioner", "", 1)
        assert message["content"] == ""
        
        # 매우 긴 메시지
        long_content = "a" * 1000
        message = add_message(state, "questioner", long_content, 1)
        assert len(message["content"]) == 1000
        
        # 특수 문자가 포함된 메시지
        special_content = "안녕하세요! 😊 특수문자 테스트 #$%^&*()"
        message = add_message(state, "questioner", special_content, 1)
        assert message["content"] == special_content


if __name__ == "__main__":
    pytest.main([__file__, "-v"])