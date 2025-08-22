"""통합 에이전트 노드 모듈 테스트

src.nodes.agent_nodes 모듈의 통합 에이전트 시스템을 테스트합니다.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from src.nodes.agent_nodes import (
    agent_decide_node,
    agent_question_node,
    agent_answer_node
)
from src.state import ChatState


@pytest.fixture
def agent_state_empty() -> ChatState:
    """빈 상태 (첫 대화) - 통합 에이전트용"""
    return {
        "messages": [],
        "turn_count": 0,
        "current_agent": "Odin",
        "current_phase": "decide",
        "prepared_content": "",
        "thinking_process": "",
        "is_finished": False,
        "next_action": None,
        "last_action": None
    }


@pytest.fixture
def agent_state_after_question() -> ChatState:
    """질문 후 상태 - 통합 에이전트용"""
    return {
        "messages": [
            {
                "speaker": "Odin",
                "content": "안녕하세요! 오늘 어떻게 지내고 계신가요?",
                "turn": 1,
                "action_type": "question",
                "timestamp": None
            }
        ],
        "turn_count": 1,
        "current_agent": "Tim",
        "current_phase": "decide",
        "prepared_content": "",
        "thinking_process": "",
        "is_finished": False,
        "next_action": None,
        "last_action": "question"
    }


@pytest.fixture
def agent_state_after_answer() -> ChatState:
    """답변 후 상태 - 통합 에이전트용"""
    return {
        "messages": [
            {
                "speaker": "Odin",
                "content": "안녕하세요! 오늘 어떻게 지내고 계신가요?",
                "turn": 1,
                "action_type": "question",
                "timestamp": None
            },
            {
                "speaker": "Tim",
                "content": "안녕하세요! 좋은 하루 보내고 있어요.",
                "turn": 2,
                "action_type": "answer",
                "timestamp": None
            }
        ],
        "turn_count": 2,
        "current_agent": "Tim",
        "current_phase": "decide",
        "prepared_content": "",
        "thinking_process": "",
        "is_finished": False,
        "next_action": None,
        "last_action": "answer"
    }


@pytest.fixture
def agent_state_late_game() -> ChatState:
    """후반 게임 상태 (8턴 이후) - 통합 에이전트용"""
    messages = []
    for i in range(1, 9):  # 8턴의 대화
        if i % 2 == 1:  # 홀수 턴: 질문
            messages.append({
                "speaker": "Odin" if (i // 2) % 2 == 0 else "Tim",
                "content": f"{i}번째 질문입니다.",
                "turn": i,
                "action_type": "question",
                "timestamp": None
            })
        else:  # 짝수 턴: 답변
            messages.append({
                "speaker": "Tim" if (i // 2) % 2 == 1 else "Odin",
                "content": f"{i}번째 답변입니다.",
                "turn": i,
                "action_type": "answer",
                "timestamp": None
            })

    return {
        "messages": messages,
        "turn_count": 8,
        "current_agent": "Tim",
        "current_phase": "decide",
        "prepared_content": "",
        "thinking_process": "",
        "is_finished": False,
        "next_action": None,
        "last_action": "answer"
    }


class TestAgentDecideNode:
    """agent_decide_node 테스트 클래스"""

    @pytest.mark.unit
    @patch('src.nodes.agent_nodes.nature_print')
    @patch('src.nodes.agent_nodes.get_conversation_history')
    def test_first_conversation_starts_with_question(self, mock_history, mock_print, agent_state_empty):
        """첫 대화는 항상 질문으로 시작"""
        mock_history.return_value = ""
        
        result = agent_decide_node(agent_state_empty)
        
        assert result["next_action"] == "question"
        assert result["current_phase"] == "question"
        assert result["thinking_process"] == "첫 대화 - 질문으로 시작"
        mock_history.assert_called_once_with(agent_state_empty, limit=6)

    @pytest.mark.unit
    @patch('src.nodes.agent_nodes.nature_print')
    @patch('src.nodes.agent_nodes.get_conversation_history')
    def test_after_question_forces_answer(self, mock_history, mock_print, agent_state_after_question):
        """질문 후에는 반드시 답변 강제"""
        mock_history.return_value = "Odin: 안녕하세요! 오늘 어떻게 지내고 계신가요?"
        
        result = agent_decide_node(agent_state_after_question)
        
        assert result["next_action"] == "answer"
        assert result["current_phase"] == "answer"
        assert "질문 후 답변 강제" in result["thinking_process"]

    @pytest.mark.unit
    @patch('src.nodes.agent_nodes.nature_print')
    @patch('src.nodes.agent_nodes.get_conversation_history')
    @patch('src.nodes.agent_nodes.random.random')
    def test_early_game_after_answer_forces_question(self, mock_random, mock_history, mock_print, agent_state_after_answer):
        """초기 게임에서 답변 후에는 항상 질문으로 이어짐"""
        mock_history.return_value = "Recent conversation..."
        mock_random.return_value = 0.5  # 60% 확률 테스트를 위해 중간값
        
        result = agent_decide_node(agent_state_after_answer)
        
        assert result["next_action"] == "question"
        assert result["current_phase"] == "question"
        assert "답변 후 질문 강제" in result["thinking_process"]

    @pytest.mark.unit
    @patch('src.nodes.agent_nodes.nature_print')
    @patch('src.nodes.agent_nodes.get_conversation_history')
    @patch('src.nodes.agent_nodes.random.random')
    def test_late_game_random_decision_continue(self, mock_random, mock_history, mock_print, agent_state_late_game):
        """후반 게임에서 70% 확률로 대화 계속"""
        mock_history.return_value = "Long conversation..."
        mock_random.side_effect = [0.8, 0.3]  # 첫 번째: 대화 계속 (70%), 두 번째: 에이전트 선택
        
        result = agent_decide_node(agent_state_late_game)
        
        assert result["next_action"] == "question"
        assert result["current_phase"] == "question"
        assert "답변 후 질문 강제" in result["thinking_process"]

    @pytest.mark.unit
    @patch('src.nodes.agent_nodes.nature_print')
    @patch('src.nodes.agent_nodes.get_conversation_history')
    @patch('src.nodes.agent_nodes.random.random')
    @patch('src.nodes.agent_nodes.create_default_llm')
    def test_late_game_ai_decision_continue(self, mock_llm_factory, mock_random, mock_history, mock_print, agent_state_late_game):
        """후반 게임에서 AI 결정으로 대화 계속"""
        mock_history.return_value = "Long conversation..."
        mock_random.side_effect = [0.2, 0.4]  # 첫 번째: AI 결정으로 넘김 (30%), 두 번째: 에이전트 선택
        
        # AI가 "continue" 결정
        mock_llm = Mock()
        mock_response = Mock()
        mock_response.content = "continue"
        mock_llm.invoke.return_value = mock_response
        mock_llm_factory.return_value = mock_llm
        
        result = agent_decide_node(agent_state_late_game)
        
        assert result["next_action"] == "question"
        assert result["current_phase"] == "question"
        assert "AI 결정: 대화 계속" in result["thinking_process"]
        mock_llm.invoke.assert_called_once()

    @pytest.mark.unit
    @patch('src.nodes.agent_nodes.nature_print')
    @patch('src.nodes.agent_nodes.get_conversation_history')
    @patch('src.nodes.agent_nodes.random.random')
    @patch('src.nodes.agent_nodes.create_default_llm')
    def test_late_game_ai_decision_end(self, mock_llm_factory, mock_random, mock_history, mock_print, agent_state_late_game):
        """후반 게임에서 AI 결정으로 대화 종료"""
        mock_history.return_value = "Long conversation..."
        mock_random.return_value = 0.2  # AI 결정으로 넘김 (30%)
        
        # AI가 "end" 결정
        mock_llm = Mock()
        mock_response = Mock()
        mock_response.content = "end"
        mock_llm.invoke.return_value = mock_response
        mock_llm_factory.return_value = mock_llm
        
        result = agent_decide_node(agent_state_late_game)
        
        assert result["next_action"] is None
        assert result["current_phase"] == "end"
        assert result["is_finished"] is True
        assert "AI 결정: 대화 종료" in result["thinking_process"]

    @pytest.mark.unit
    @patch('src.nodes.agent_nodes.nature_print')
    @patch('src.nodes.agent_nodes.get_conversation_history')
    @patch('src.nodes.agent_nodes.random.random')
    @patch('src.nodes.agent_nodes.create_default_llm')
    def test_ai_decision_failure_fallback(self, mock_llm_factory, mock_random, mock_history, mock_print, agent_state_late_game):
        """AI 호출 실패 시 폴백 메커니즘"""
        mock_history.return_value = "Long conversation..."
        mock_random.side_effect = [0.2, 0.4]  # 첫 번째: AI 결정으로 넘김, 두 번째: 에이전트 선택
        
        # AI 호출 실패
        mock_llm = Mock()
        mock_llm.invoke.side_effect = Exception("LLM 호출 실패")
        mock_llm_factory.return_value = mock_llm
        
        result = agent_decide_node(agent_state_late_game)
        
        assert result["next_action"] == "question"
        assert result["current_phase"] == "question"
        assert "폴백 결정" in result["thinking_process"]

    @pytest.mark.unit  
    @patch('src.nodes.agent_nodes.nature_print')
    @patch('src.nodes.agent_nodes.get_conversation_history')
    @patch('src.nodes.agent_nodes.random.random')
    @patch('src.nodes.agent_nodes.create_default_llm')
    def test_ai_decision_failure_safety_exit(self, mock_llm_factory, mock_random, mock_history, mock_print):
        """AI 호출 실패 + 긴 대화 시 안전 종료"""
        # 10턴 이후 상태 생성
        very_late_state = {
            "messages": [{"speaker": "Odin", "content": "test", "turn": i, "action_type": "answer"} for i in range(1, 11)],
            "turn_count": 10,
            "current_agent": "Tim",
            "current_phase": "decide",
            "prepared_content": "",
            "thinking_process": "",
            "is_finished": False,
            "next_action": None,
            "last_action": "answer"
        }
        
        mock_history.return_value = "Very long conversation..."
        mock_random.return_value = 0.2  # AI 결정으로 넘김
        
        # AI 호출 실패
        mock_llm = Mock()
        mock_llm.invoke.side_effect = Exception("LLM 호출 실패")
        mock_llm_factory.return_value = mock_llm
        
        result = agent_decide_node(very_late_state)
        
        assert result["next_action"] is None
        assert result["current_phase"] == "end"
        assert result["is_finished"] is True
        assert "AI 호출 실패로 인한 안전 종료" in result["thinking_process"]

    @pytest.mark.unit
    @patch('src.nodes.agent_nodes.nature_print')
    @patch('src.nodes.agent_nodes.get_conversation_history')
    @patch('src.nodes.agent_nodes.random.random')
    def test_agent_switching_logic(self, mock_random, mock_history, mock_print, agent_state_after_answer):
        """에이전트 전환 로직 테스트"""
        mock_history.return_value = "Recent conversation..."
        mock_random.return_value = 0.4  # 60% 확률로 다른 에이전트가 질문 (Tim -> Odin)
        
        result = agent_decide_node(agent_state_after_answer)
        
        # Tim이 현재 에이전트이므로 다른 에이전트인 Odin이 다음 질문자가 되어야 함
        assert result["current_agent"] == "Odin"
        assert result["next_action"] == "question"

    @pytest.mark.unit
    @patch('src.nodes.agent_nodes.nature_print')
    @patch('src.nodes.agent_nodes.get_conversation_history')
    @patch('src.nodes.agent_nodes.random.random')
    def test_same_agent_continues(self, mock_random, mock_history, mock_print, agent_state_after_answer):
        """같은 에이전트가 계속하는 경우"""
        mock_history.return_value = "Recent conversation..."
        mock_random.return_value = 0.8  # 40% 확률로 같은 에이전트가 계속 (Tim -> Tim)
        
        result = agent_decide_node(agent_state_after_answer)
        
        # Tim이 현재 에이전트이고 계속해야 함
        assert result["current_agent"] == "Tim"
        assert result["next_action"] == "question"

    @pytest.mark.unit
    @patch('src.nodes.agent_nodes.nature_print')
    @patch('src.nodes.agent_nodes.get_conversation_history')
    @patch('src.nodes.agent_nodes.create_default_llm')
    def test_invalid_ai_response_fallback(self, mock_llm_factory, mock_history, mock_print, agent_state_late_game):
        """AI가 잘못된 응답을 한 경우 폴백"""
        mock_history.return_value = "Long conversation..."
        
        # AI가 잘못된 응답
        mock_llm = Mock()
        mock_response = Mock()
        mock_response.content = "invalid_response"
        mock_llm.invoke.return_value = mock_response
        mock_llm_factory.return_value = mock_llm
        
        with patch('src.nodes.agent_nodes.random.random', return_value=0.2):  # AI 결정으로 넘김
            with patch('src.nodes.agent_nodes.random.random', return_value=0.4):  # 에이전트 선택
                result = agent_decide_node(agent_state_late_game)
        
        assert result["next_action"] == "question"
        assert result["current_phase"] == "question"
        assert "잘못된 응답 처리" in result["thinking_process"]


class TestAgentQuestionNode:
    """agent_question_node 테스트 클래스"""

    @pytest.mark.unit
    @patch('src.nodes.agent_nodes.nature_print')
    @patch('src.nodes.agent_nodes.get_conversation_history')
    @patch('src.nodes.agent_nodes.add_message')
    def test_first_question_without_topic(self, mock_add_message, mock_history, mock_print, agent_state_empty):
        """주제 없는 첫 질문 생성"""
        mock_history.return_value = ""
        mock_add_message.return_value = {
            "speaker": "Odin",
            "content": "안녕하세요! 오늘 어떻게 지내고 계신가요?",
            "turn": 1,
            "action_type": "question",
            "timestamp": None
        }
        
        result = agent_question_node(agent_state_empty)
        
        assert result["turn_count"] == 1
        assert result["current_agent"] == "Tim"  # Odin -> Tim 전환
        assert result["current_phase"] == "decide"
        assert result["last_action"] == "question"
        mock_add_message.assert_called_once()

    @pytest.mark.unit
    @patch('src.nodes.agent_nodes.nature_print')
    @patch('src.nodes.agent_nodes.get_conversation_history')
    @patch('src.nodes.agent_nodes.add_message')
    def test_first_question_with_topic(self, mock_add_message, mock_history, mock_print):
        """주제 있는 첫 질문 생성"""
        state_with_topic = {
            "messages": [],
            "turn_count": 0,
            "current_agent": "Odin",
            "current_phase": "question",
            "topic": "여행",
            "prepared_content": "",
            "thinking_process": "",
            "is_finished": False
        }
        
        mock_history.return_value = ""
        mock_add_message.return_value = {
            "speaker": "Odin",
            "content": "안녕하세요! 여행에 대해 이야기해보면 좋을 것 같아요. 어떻게 생각하시나요?",
            "turn": 1,
            "action_type": "question",
            "timestamp": None
        }
        
        result = agent_question_node(state_with_topic)
        
        # add_message 호출 확인
        call_args = mock_add_message.call_args[1]
        assert "여행에 대해 이야기해보면" in call_args["content"]
        assert call_args["speaker"] == "Odin"
        assert call_args["action_type"] == "question"

    @pytest.mark.unit
    @patch('src.nodes.agent_nodes.nature_print')
    @patch('src.nodes.agent_nodes.get_conversation_history')
    @patch('src.nodes.agent_nodes.add_message')
    @patch('src.nodes.agent_nodes.create_creative_llm')
    def test_ai_generated_question_success(self, mock_llm_factory, mock_add_message, mock_history, mock_print, agent_state_after_answer):
        """AI 생성 질문 성공 케이스"""
        mock_history.return_value = "Tim: 안녕하세요! 좋은 하루 보내고 있어요."
        
        # AI 성공 응답
        mock_llm = Mock()
        mock_response = Mock()
        mock_response.content = "그렇다면 오늘 특별한 계획이 있으신가요?"
        mock_llm.invoke.return_value = mock_response
        mock_llm_factory.return_value = mock_llm
        
        mock_add_message.return_value = {
            "speaker": "Tim",
            "content": "그렇다면 오늘 특별한 계획이 있으신가요?",
            "turn": 3,
            "action_type": "question",
            "timestamp": None
        }
        
        result = agent_question_node(agent_state_after_answer)
        
        mock_llm.invoke.assert_called_once()
        call_args = mock_add_message.call_args[1]
        assert call_args["content"] == "그렇다면 오늘 특별한 계획이 있으신가요?"

    @pytest.mark.unit
    @patch('src.nodes.agent_nodes.nature_print')
    @patch('src.nodes.agent_nodes.get_conversation_history')
    @patch('src.nodes.agent_nodes.add_message')
    @patch('src.nodes.agent_nodes.create_creative_llm')
    def test_ai_generated_question_failure_fallback(self, mock_llm_factory, mock_add_message, mock_history, mock_print, agent_state_after_answer):
        """AI 생성 질문 실패 시 폴백 질문 사용"""
        mock_history.return_value = "Tim: 안녕하세요! 좋은 하루 보내고 있어요."
        
        # AI 호출 실패
        mock_llm = Mock()
        mock_llm.invoke.side_effect = Exception("LLM 호출 실패")
        mock_llm_factory.return_value = mock_llm
        
        mock_add_message.return_value = {
            "speaker": "Tim",
            "content": "그것에 대해 더 자세히 말씀해주실 수 있나요?",
            "turn": 3,
            "action_type": "question",
            "timestamp": None
        }
        
        result = agent_question_node(agent_state_after_answer)
        
        # 폴백 질문 중 하나가 사용되어야 함
        call_args = mock_add_message.call_args[1]
        fallback_questions = [
            "그것에 대해 더 자세히 말씀해주실 수 있나요?",
            "어떤 생각이 드시나요?",
            "그 경험은 어떠셨나요?",
            "다른 의견은 어떠세요?"
        ]
        assert call_args["content"] in fallback_questions

    @pytest.mark.unit
    @patch('src.nodes.agent_nodes.nature_print')
    @patch('src.nodes.agent_nodes.get_conversation_history')
    @patch('src.nodes.agent_nodes.add_message')
    def test_agent_switching_odin_to_tim(self, mock_add_message, mock_history, mock_print, agent_state_empty):
        """Odin에서 Tim으로 에이전트 전환"""
        agent_state_empty["current_agent"] = "Odin"
        
        mock_history.return_value = ""
        mock_add_message.return_value = {
            "speaker": "Odin",
            "content": "안녕하세요! 오늘 어떻게 지내고 계신가요?",
            "turn": 1,
            "action_type": "question",
            "timestamp": None
        }
        
        result = agent_question_node(agent_state_empty)
        
        assert result["current_agent"] == "Tim"  # Odin -> Tim
        call_args = mock_add_message.call_args[1]
        assert call_args["speaker"] == "Odin"

    @pytest.mark.unit
    @patch('src.nodes.agent_nodes.nature_print')
    @patch('src.nodes.agent_nodes.get_conversation_history')
    @patch('src.nodes.agent_nodes.add_message')
    def test_agent_switching_tim_to_odin(self, mock_add_message, mock_history, mock_print, agent_state_empty):
        """Tim에서 Odin으로 에이전트 전환"""
        agent_state_empty["current_agent"] = "Tim"
        
        mock_history.return_value = ""
        mock_add_message.return_value = {
            "speaker": "Tim",
            "content": "안녕하세요! 오늘 어떻게 지내고 계신가요?",
            "turn": 1,
            "action_type": "question",
            "timestamp": None
        }
        
        result = agent_question_node(agent_state_empty)
        
        assert result["current_agent"] == "Odin"  # Tim -> Odin
        call_args = mock_add_message.call_args[1]
        assert call_args["speaker"] == "Tim"

    @pytest.mark.unit
    @patch('src.nodes.agent_nodes.nature_print')
    @patch('src.nodes.agent_nodes.get_conversation_history')
    @patch('src.nodes.agent_nodes.add_message')
    def test_state_update_after_question(self, mock_add_message, mock_history, mock_print, agent_state_empty):
        """질문 후 상태 업데이트 확인"""
        mock_history.return_value = ""
        mock_add_message.return_value = {
            "speaker": "Odin",
            "content": "안녕하세요!",
            "turn": 1,
            "action_type": "question",
            "timestamp": None
        }
        
        result = agent_question_node(agent_state_empty)
        
        assert result["turn_count"] == 1
        assert result["current_phase"] == "decide"
        assert result["last_action"] == "question"
        assert result["next_action"] is None
        assert result["prepared_content"] == ""
        assert result["thinking_process"] == ""
        assert len(result["messages"]) == 1


class TestAgentAnswerNode:
    """agent_answer_node 테스트 클래스"""

    @pytest.mark.unit
    @patch('src.nodes.agent_nodes.nature_print')
    def test_no_question_fallback(self, mock_print, agent_state_empty):
        """질문이 없는 경우 기본 처리"""
        result = agent_answer_node(agent_state_empty)
        
        assert result["prepared_content"] == "안녕하세요! 무엇을 도와드릴까요?"
        assert result["thinking_process"] == "질문 없음 - 기본 인사"

    @pytest.mark.unit
    @patch('src.nodes.agent_nodes.nature_print')
    @patch('src.nodes.agent_nodes.get_conversation_history')
    @patch('src.nodes.agent_nodes.add_message')
    @patch('src.nodes.agent_nodes.should_conversation_end')
    @patch('src.nodes.agent_nodes.create_creative_llm')
    def test_ai_generated_answer_success(self, mock_llm_factory, mock_should_end, mock_add_message, mock_history, mock_print, agent_state_after_question):
        """AI 생성 답변 성공 케이스"""
        mock_history.return_value = "Odin: 안녕하세요! 오늘 어떻게 지내고 계신가요?"
        mock_should_end.return_value = False
        
        # AI 성공 응답
        mock_llm = Mock()
        mock_response = Mock()
        mock_response.content = "안녕하세요! 오늘은 정말 좋은 하루예요."
        mock_llm.invoke.return_value = mock_response
        mock_llm_factory.return_value = mock_llm
        
        mock_add_message.return_value = {
            "speaker": "Tim",
            "content": "안녕하세요! 오늘은 정말 좋은 하루예요.",
            "turn": 2,
            "action_type": "answer",
            "timestamp": None
        }
        
        result = agent_answer_node(agent_state_after_question)
        
        mock_llm.invoke.assert_called_once()
        call_args = mock_add_message.call_args[1]
        assert call_args["content"] == "안녕하세요! 오늘은 정말 좋은 하루예요."
        assert call_args["action_type"] == "answer"

    @pytest.mark.unit
    @patch('src.nodes.agent_nodes.nature_print')
    @patch('src.nodes.agent_nodes.get_conversation_history')
    @patch('src.nodes.agent_nodes.add_message')
    @patch('src.nodes.agent_nodes.should_conversation_end')
    @patch('src.nodes.agent_nodes.create_creative_llm')
    def test_ai_generated_answer_failure_fallback(self, mock_llm_factory, mock_should_end, mock_add_message, mock_history, mock_print, agent_state_after_question):
        """AI 생성 답변 실패 시 폴백 답변 사용"""
        mock_history.return_value = "Odin: 안녕하세요! 오늘 어떻게 지내고 계신가요?"
        mock_should_end.return_value = False
        
        # AI 호출 실패
        mock_llm = Mock()
        mock_llm.invoke.side_effect = Exception("LLM 호출 실패")
        mock_llm_factory.return_value = mock_llm
        
        mock_add_message.return_value = {
            "speaker": "Tim",
            "content": "좋은 질문이네요! 생각해볼게요.",
            "turn": 2,
            "action_type": "answer",
            "timestamp": None
        }
        
        result = agent_answer_node(agent_state_after_question)
        
        # 폴백 답변 중 하나가 사용되어야 함
        call_args = mock_add_message.call_args[1]
        fallback_responses = [
            "좋은 질문이네요! 생각해볼게요.",
            "그렇게 생각해보니 흥미로운 주제네요.",
            "정말 재미있는 얘기네요!",
            "그런 게 있었군요. 새로운걸 알게 되었어요."
        ]
        assert call_args["content"] in fallback_responses

    @pytest.mark.unit
    @patch('src.nodes.agent_nodes.nature_print')
    @patch('src.nodes.agent_nodes.get_conversation_history')
    @patch('src.nodes.agent_nodes.add_message')
    @patch('src.nodes.agent_nodes.should_conversation_end')
    def test_conversation_end_detection(self, mock_should_end, mock_add_message, mock_history, mock_print, agent_state_after_question):
        """대화 종료 감지"""
        mock_history.return_value = "Long conversation..."
        mock_should_end.return_value = True  # 대화 종료
        
        mock_add_message.return_value = {
            "speaker": "Tim",
            "content": "좋은 질문이네요! 생각해볼게요.",
            "turn": 2,
            "action_type": "answer",
            "timestamp": None
        }
        
        result = agent_answer_node(agent_state_after_question)
        
        assert result["is_finished"] is True
        assert result["current_phase"] == "end"
        assert result["current_agent"] == "finished"
        mock_should_end.assert_called_once()

    @pytest.mark.unit
    @patch('src.nodes.agent_nodes.nature_print')
    @patch('src.nodes.agent_nodes.get_conversation_history')
    @patch('src.nodes.agent_nodes.add_message')
    @patch('src.nodes.agent_nodes.should_conversation_end')
    def test_conversation_continues(self, mock_should_end, mock_add_message, mock_history, mock_print, agent_state_after_question):
        """대화 계속"""
        mock_history.return_value = "Short conversation..."
        mock_should_end.return_value = False  # 대화 계속
        
        mock_add_message.return_value = {
            "speaker": "Tim",
            "content": "좋은 질문이네요! 생각해볼게요.",
            "turn": 2,
            "action_type": "answer",
            "timestamp": None
        }
        
        result = agent_answer_node(agent_state_after_question)
        
        assert result["is_finished"] is False
        assert result["current_phase"] == "decide"
        assert result["current_agent"] == "Tim"  # 현재 에이전트 유지

    @pytest.mark.unit
    @patch('src.nodes.agent_nodes.nature_print')
    @patch('src.nodes.agent_nodes.get_conversation_history')
    @patch('src.nodes.agent_nodes.add_message')
    @patch('src.nodes.agent_nodes.should_conversation_end')
    def test_state_update_after_answer(self, mock_should_end, mock_add_message, mock_history, mock_print, agent_state_after_question):
        """답변 후 상태 업데이트 확인"""
        mock_history.return_value = "Recent conversation..."
        mock_should_end.return_value = False
        
        mock_add_message.return_value = {
            "speaker": "Tim",
            "content": "좋은 답변입니다.",
            "turn": 2,
            "action_type": "answer",
            "timestamp": None
        }
        
        result = agent_answer_node(agent_state_after_question)
        
        assert result["turn_count"] == 2
        assert result["last_action"] == "answer"
        assert result["next_action"] is None
        assert result["prepared_content"] == ""
        assert result["thinking_process"] == ""
        assert len(result["messages"]) == 2

    @pytest.mark.unit
    @patch('src.nodes.agent_nodes.nature_print')
    @patch('src.nodes.agent_nodes.get_conversation_history')
    @patch('src.nodes.agent_nodes.add_message')
    @patch('src.nodes.agent_nodes.should_conversation_end')
    @patch('src.nodes.agent_nodes.create_creative_llm')
    def test_answer_with_topic(self, mock_llm_factory, mock_should_end, mock_add_message, mock_history, mock_print):
        """주제가 있는 상태에서 답변 생성"""
        state_with_topic = {
            "messages": [
                {
                    "speaker": "Odin",
                    "content": "여행에 대해 어떻게 생각하시나요?",
                    "turn": 1,
                    "action_type": "question",
                    "timestamp": None
                }
            ],
            "turn_count": 1,
            "current_agent": "Tim",
            "current_phase": "answer",
            "topic": "여행",
            "prepared_content": "",
            "thinking_process": "",
            "is_finished": False
        }
        
        mock_history.return_value = "Odin: 여행에 대해 어떻게 생각하시나요?"
        mock_should_end.return_value = False
        
        # AI 성공 응답
        mock_llm = Mock()
        mock_response = Mock()
        mock_response.content = "여행은 정말 좋아해요! 새로운 문화를 경험할 수 있어서요."
        mock_llm.invoke.return_value = mock_response
        mock_llm_factory.return_value = mock_llm
        
        mock_add_message.return_value = {
            "speaker": "Tim",
            "content": "여행은 정말 좋아해요! 새로운 문화를 경험할 수 있어서요.",
            "turn": 2,
            "action_type": "answer",
            "timestamp": None
        }
        
        result = agent_answer_node(state_with_topic)
        
        # LLM 호출 시 주제 관련 지침이 포함되어야 함
        call_args = mock_llm.invoke.call_args[0][0]
        system_message = call_args[0].content
        user_message = call_args[1].content
        
        assert "여행" in system_message or "여행" in user_message


class TestAgentNodesIntegration:
    """통합 에이전트 노드 시스템 통합 테스트"""

    @pytest.mark.integration
    @patch('src.nodes.agent_nodes.nature_print')
    @patch('src.nodes.agent_nodes.get_conversation_history')
    @patch('src.nodes.agent_nodes.add_message')
    @patch('src.nodes.agent_nodes.should_conversation_end')
    @patch('src.nodes.agent_nodes.random.random')
    def test_full_conversation_flow(self, mock_random, mock_should_end, mock_add_message, mock_history, mock_print):
        """전체 대화 흐름 통합 테스트"""
        # 초기 상태
        state = {
            "messages": [],
            "turn_count": 0,
            "current_agent": "Odin",
            "current_phase": "decide",
            "prepared_content": "",
            "thinking_process": "",
            "is_finished": False,
            "next_action": None,
            "last_action": None
        }
        
        mock_random.return_value = 0.5
        mock_should_end.return_value = False
        mock_history.return_value = ""
        
        # 1. 첫 번째 결정: 질문으로 시작
        state = agent_decide_node(state)
        assert state["next_action"] == "question"
        
        # 2. 첫 번째 질문 생성
        mock_add_message.return_value = {
            "speaker": "Odin",
            "content": "안녕하세요! 오늘 어떻게 지내고 계신가요?",
            "turn": 1,
            "action_type": "question",
            "timestamp": None
        }
        
        state = agent_question_node(state)
        assert state["current_agent"] == "Tim"
        assert state["turn_count"] == 1
        
        # 상태 업데이트 (질문 후)
        state["messages"] = [mock_add_message.return_value]
        state["current_phase"] = "decide"
        
        # 3. 두 번째 결정: 답변 강제
        mock_history.return_value = "Odin: 안녕하세요! 오늘 어떻게 지내고 계신가요?"
        state = agent_decide_node(state)
        assert state["next_action"] == "answer"
        
        # 4. 첫 번째 답변 생성
        mock_add_message.return_value = {
            "speaker": "Tim",
            "content": "안녕하세요! 좋은 하루 보내고 있어요.",
            "turn": 2,
            "action_type": "answer",
            "timestamp": None
        }
        
        state = agent_answer_node(state)
        assert state["turn_count"] == 2
        assert state["current_agent"] == "Tim"

    @pytest.mark.integration
    @patch('src.nodes.agent_nodes.nature_print')
    @patch('src.nodes.agent_nodes.get_conversation_history')
    @patch('src.nodes.agent_nodes.add_message')
    @patch('src.nodes.agent_nodes.should_conversation_end')
    @patch('src.nodes.agent_nodes.create_creative_llm')
    def test_error_resilience(self, mock_llm_factory, mock_should_end, mock_add_message, mock_history, mock_print):
        """에러 상황에서의 복원력 테스트"""
        state = {
            "messages": [
                {
                    "speaker": "Odin",
                    "content": "테스트 질문",
                    "turn": 1,
                    "action_type": "question",
                    "timestamp": None
                }
            ],
            "turn_count": 1,
            "current_agent": "Tim",
            "current_phase": "answer",
            "prepared_content": "",
            "thinking_process": "",
            "is_finished": False
        }
        
        mock_history.return_value = "Odin: 테스트 질문"
        mock_should_end.return_value = False
        
        # AI 호출 실패
        mock_llm = Mock()
        mock_llm.invoke.side_effect = Exception("LLM 호출 실패")
        mock_llm_factory.return_value = mock_llm
        
        mock_add_message.return_value = {
            "speaker": "Tim",
            "content": "좋은 질문이네요! 생각해볼게요.",
            "turn": 2,
            "action_type": "answer",
            "timestamp": None
        }
        
        # 에러가 발생해도 폴백으로 정상 처리되어야 함
        result = agent_answer_node(state)
        
        assert result["turn_count"] == 2
        assert result["is_finished"] is False
        assert len(result["messages"]) == 2