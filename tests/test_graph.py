"""그래프 구성 테스트

src.graph 모듈의 LangGraph 구성과 라우팅 함수들을 테스트합니다.
"""

import pytest
from unittest.mock import patch, Mock
from src.graph import (
    create_chat_graph,
    route_next_node,
    print_graph_info
)
from src.state import ChatState


class TestGraphRouting:
    """그래프 라우팅 테스트 클래스"""

    @pytest.mark.unit
    def test_route_next_node_questioner_think_to_ask(self, sample_chat_state):
        """질문자 think → ask 라우팅 테스트"""
        state = sample_chat_state.copy()
        state["current_agent"] = "questioner"
        state["current_phase"] = "think"
        
        next_node = route_next_node(state)
        assert next_node == "questioner_ask"

    @pytest.mark.unit
    def test_route_next_node_questioner_ask_to_answerer_listen(self, sample_chat_state):
        """질문자 ask → 답변자 listen 라우팅 테스트"""
        state = sample_chat_state.copy()
        state["current_agent"] = "answerer"
        state["current_phase"] = "listen"
        
        next_node = route_next_node(state)
        assert next_node == "answerer_listen"

    @pytest.mark.unit
    def test_route_next_node_answerer_listen_to_respond(self, sample_chat_state):
        """답변자 listen → respond 라우팅 테스트"""
        state = sample_chat_state.copy()
        state["current_agent"] = "answerer"
        state["current_phase"] = "respond"
        
        next_node = route_next_node(state)
        assert next_node == "answerer_respond"

    @pytest.mark.unit
    def test_route_next_node_answerer_respond_to_questioner_think(self, sample_chat_state):
        """답변자 respond → 질문자 think 라우팅 테스트"""
        state = sample_chat_state.copy()
        state["current_agent"] = "questioner"
        state["current_phase"] = "think"
        
        next_node = route_next_node(state)
        assert next_node == "questioner_think"

    @pytest.mark.unit
    def test_route_next_node_conversation_finished(self, completed_chat_state):
        """대화 완료 시 END 라우팅 테스트"""
        next_node = route_next_node(completed_chat_state)
        assert next_node == "END"

    @pytest.mark.unit
    def test_route_next_node_finished_agent(self, sample_chat_state):
        """finished 에이전트 상태에서 END 라우팅 테스트"""
        state = sample_chat_state.copy()
        state["current_agent"] = "finished"
        
        next_node = route_next_node(state)
        assert next_node == "END"

    @pytest.mark.unit
    def test_route_next_node_invalid_state(self, sample_chat_state):
        """잘못된 상태에서 기본 라우팅 테스트"""
        state = sample_chat_state.copy()
        state["current_agent"] = "invalid_agent"
        state["current_phase"] = "invalid_phase"
        
        # 잘못된 상태는 questioner_think로 fallback
        next_node = route_next_node(state)
        assert next_node == "questioner_think"

    @pytest.mark.unit
    def test_route_next_node_edge_cases(self):
        """엣지 케이스 라우팅 테스트"""
        # 빈 상태
        empty_state = {}
        next_node = route_next_node(empty_state)
        assert next_node == "questioner_think"
        
        # None 값들
        none_state = {
            "current_agent": None,
            "current_phase": None,
            "is_finished": None
        }
        next_node = route_next_node(none_state)
        assert next_node == "questioner_think"


class TestGraphCreation:
    """그래프 생성 테스트 클래스"""

    @pytest.mark.unit
    @patch('src.graph.StateGraph')
    def test_create_chat_graph_structure(self, mock_state_graph):
        """채팅 그래프 구조 생성 테스트"""
        # Mock 설정
        mock_graph_instance = Mock()
        mock_state_graph.return_value = mock_graph_instance
        mock_graph_instance.compile.return_value = Mock()
        
        # 그래프 생성
        graph = create_chat_graph()
        
        # StateGraph 호출 확인
        mock_state_graph.assert_called_once()
        
        # 노드 추가 확인 (4개 노드)
        assert mock_graph_instance.add_node.call_count == 4
        
        # 노드 이름 확인
        added_nodes = [call[0][0] for call in mock_graph_instance.add_node.call_args_list]
        expected_nodes = [
            "questioner_think",
            "questioner_ask", 
            "answerer_listen",
            "answerer_respond"
        ]
        assert all(node in added_nodes for node in expected_nodes)

    @pytest.mark.unit
    @patch('src.graph.StateGraph')
    def test_create_chat_graph_edges(self, mock_state_graph):
        """채팅 그래프 엣지 설정 테스트"""
        # Mock 설정
        mock_graph_instance = Mock()
        mock_state_graph.return_value = mock_graph_instance
        mock_graph_instance.compile.return_value = Mock()
        
        # 그래프 생성
        create_chat_graph()
        
        # 시작점 설정 확인
        mock_graph_instance.set_entry_point.assert_called_once_with("questioner_think")
        
        # 조건부 엣지 설정 확인
        mock_graph_instance.add_conditional_edges.assert_called_once()
        
        # 컴파일 확인
        mock_graph_instance.compile.assert_called_once()

    @pytest.mark.integration
    def test_create_chat_graph_integration(self):
        """그래프 생성 통합 테스트"""
        # 실제 그래프 생성 (Mock 없이)
        try:
            graph = create_chat_graph()
            # 그래프가 성공적으로 생성되었는지 확인
            assert graph is not None
            # 그래프 객체가 필요한 메서드를 가지고 있는지 확인
            assert hasattr(graph, 'astream')
        except ImportError:
            # LangGraph 라이브러리가 설치되지 않은 경우 스킵
            pytest.skip("LangGraph not installed")
        except Exception as e:
            pytest.fail(f"Graph creation failed: {e}")

    @pytest.mark.unit
    def test_print_graph_info(self, capsys):
        """그래프 정보 출력 테스트"""
        print_graph_info()
        
        captured = capsys.readouterr()
        output = captured.out
        
        # 출력 내용 확인
        assert "채팅 그래프 구조" in output
        assert "questioner_think" in output
        assert "questioner_ask" in output
        assert "answerer_listen" in output
        assert "answerer_respond" in output
        assert "→" in output  # 화살표 포함


class TestGraphWorkflow:
    """그래프 워크플로우 테스트 클래스"""

    @pytest.mark.unit
    def test_complete_conversation_flow(self):
        """완전한 대화 플로우 테스트"""
        # 초기 상태
        state = {
            "messages": [],
            "turn_count": 0,
            "current_agent": "questioner",
            "current_phase": "think",
            "prepared_content": "",
            "thinking_process": "",
            "is_finished": False
        }
        
        # 예상되는 플로우 순서
        expected_flow = [
            ("questioner", "think", "questioner_think"),
            ("questioner", "ask", "questioner_ask"),
            ("answerer", "listen", "answerer_listen"),
            ("answerer", "respond", "answerer_respond"),
            ("questioner", "think", "questioner_think"),  # 다음 턴
        ]
        
        for agent, phase, expected_node in expected_flow[:4]:  # 첫 번째 턴만 테스트
            state["current_agent"] = agent
            state["current_phase"] = phase
            
            next_node = route_next_node(state)
            assert next_node == expected_node
            
            # 다음 상태로 시뮬레이션
            if expected_node == "questioner_ask":
                state["current_agent"] = "answerer"
                state["current_phase"] = "listen"
            elif expected_node == "answerer_respond":
                state["current_agent"] = "questioner"
                state["current_phase"] = "think"
                state["turn_count"] += 1

    @pytest.mark.unit
    def test_route_with_various_turn_counts(self):
        """다양한 턴 수에서의 라우팅 테스트"""
        base_state = {
            "messages": [],
            "current_agent": "questioner",
            "current_phase": "think",
            "prepared_content": "",
            "thinking_process": "",
            "is_finished": False
        }
        
        # 다양한 턴 수 테스트
        for turn_count in [0, 1, 5, 9, 10, 15]:
            state = base_state.copy()
            state["turn_count"] = turn_count
            
            if turn_count >= 10:
                state["is_finished"] = True
                state["current_agent"] = "finished"
                expected = "END"
            else:
                expected = "questioner_think"
                
            next_node = route_next_node(state)
            assert next_node == expected, f"Failed for turn_count={turn_count}"

    @pytest.mark.unit 
    def test_state_transitions(self):
        """상태 전환 테스트"""
        # 모든 가능한 상태 전환 조합
        transitions = [
            # (current_agent, current_phase) -> expected_next_node
            ("questioner", "think", "questioner_think"),
            ("questioner", "ask", "questioner_ask"),
            ("answerer", "listen", "answerer_listen"),
            ("answerer", "respond", "answerer_respond"),
            ("finished", "end", "END"),
            ("finished", "any", "END"),
        ]
        
        base_state = {
            "messages": [],
            "turn_count": 0,
            "prepared_content": "",
            "thinking_process": "",
            "is_finished": False
        }
        
        for agent, phase, expected in transitions:
            state = base_state.copy()
            state["current_agent"] = agent
            state["current_phase"] = phase
            
            if agent == "finished":
                state["is_finished"] = True
                
            next_node = route_next_node(state)
            assert next_node == expected, f"Failed for {agent}.{phase} -> {expected}"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])