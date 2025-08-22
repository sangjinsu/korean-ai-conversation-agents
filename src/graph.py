"""LangGraph StateGraph 구성 모듈

멀티 에이전트 채팅 시뮬레이션을 위한 StateGraph를 생성하고 구성합니다.
각 에이전트가 질문과 답변을 모두 할 수 있는 유연한 시스템을 구현합니다.
"""

from langgraph.graph import StateGraph
from .state import ChatState, nature_print
from .nodes import (
    agent_decide_node,
    agent_question_node,
    agent_answer_node,
)


def route_next_node(state: ChatState) -> str:
    """다음에 실행할 노드를 결정하는 라우팅 함수
    
    현재 상태를 기반으로 다음에 실행할 노드를 결정합니다.
    무한 루프 방지를 위한 안전장치가 포함되어 있습니다.
    
    Args:
        state: 현재 채팅 상태
        
    Returns:
        str: 다음에 실행할 노드의 이름 또는 "__end__"
    """
    # 대화가 종료된 경우
    if state["is_finished"]:
        nature_print("  → 대화 종료로 라우팅")
        return "__end__"
    
    # 안전장치: 턴 수가 너무 많으면 강제 종료
    if state["turn_count"] >= 15:
        nature_print(f"  → 최대 턴 수({state['turn_count']}) 도달, 강제 종료")
        return "__end__"
    
    # 현재 단계에 따른 다음 노드 결정
    current_phase = state["current_phase"]
    next_action = state.get("next_action")
    
    nature_print(f"  → 라우팅: 턴={state['turn_count']}, phase={current_phase}, next_action={next_action}")
    
    if current_phase == "decide":
        return "agent_decide"
    elif current_phase == "question":
        return "agent_question"
    elif current_phase == "answer":
        return "agent_answer"
    elif current_phase == "end":
        return "__end__"
    
    # 예상치 못한 상태인 경우 종료
    nature_print(f"  ⚠️ 예상치 못한 상태: phase={current_phase}, 강제 종료")
    return "__end__"


def create_chat_graph():
    """LangGraph StateGraph를 생성하고 구성합니다.
    
    각 에이전트가 질문과 답변을 모두 할 수 있는 유연한 멀티 에이전트 
    채팅 시뮬레이션을 위한 StateGraph를 생성합니다.
    
    Returns:
        CompiledGraph: 컴파일된 LangGraph StateGraph
    """
    nature_print("📊 새로운 통합 에이전트 그래프를 생성하는 중...")
    
    # StateGraph 생성
    workflow = StateGraph(ChatState)
    
    # 새로운 통합 에이전트 노드들 추가
    workflow.add_node("agent_decide", agent_decide_node)
    workflow.add_node("agent_question", agent_question_node)
    workflow.add_node("agent_answer", agent_answer_node)
    
    nature_print("  ✅ 노드 추가 완료:")
    nature_print("    - agent_decide: 에이전트가 질문할지 답변할지 결정하는 노드")
    nature_print("    - agent_question: 에이전트가 질문을 생성하고 발화하는 노드") 
    nature_print("    - agent_answer: 에이전트가 답변을 생성하고 발화하는 노드")
    
    # 각 노드에서 다음 노드로의 조건부 엣지 추가
    all_nodes = ["agent_decide", "agent_question", "agent_answer"]
    
    for node_name in all_nodes:
        workflow.add_conditional_edges(
            node_name,
            route_next_node,
            {
                "agent_decide": "agent_decide",
                "agent_question": "agent_question", 
                "agent_answer": "agent_answer",
                "__end__": "__end__"
            }
        )
    
    nature_print("  ✅ 조건부 엣지 추가 완료")
    
    # 시작점 설정 (첫 번째 에이전트가 행동을 결정하는 것부터 시작)
    workflow.set_entry_point("agent_decide")
    nature_print("  ✅ 시작점 설정: agent_decide")
    
    # 그래프 컴파일 (recursion_limit 설정)
    try:
        compiled_graph = workflow.compile(
            checkpointer=None,
            interrupt_before=None,
            interrupt_after=None,
            debug=False
        )
        nature_print("  ✅ 그래프 컴파일 완료")
        nature_print()
        return compiled_graph
    except Exception as e:
        nature_print(f"  ❌ 그래프 컴파일 실패: {e}")
        raise


def print_graph_info():
    """그래프 구조 정보를 출력합니다."""
    nature_print("🔄 새로운 통합 에이전트 실행 흐름:")
    nature_print("  1. agent_decide → 대화 맥락 분석하여 질문/답변 결정")
    nature_print("  2. agent_question 또는 agent_answer → 선택된 행동 수행") 
    nature_print("  3. 다른 에이전트로 전환 → agent_decide로 돌아감")
    nature_print("  4. 대화가 자연스럽게 마무리될 때까지 반복")
    nature_print()
    nature_print("📋 통합 에이전트 시스템:")
    nature_print("  🎯 Agent Decision Node:")
    nature_print("    - AI가 대화 맥락을 분석하여 다음 행동 결정")
    nature_print("    - 질문(question), 답변(answer), 종료(end) 중 선택")
    nature_print()
    nature_print("  ❓ Agent Question Node:")
    nature_print("    - 대화 흐름과 주제를 고려한 자연스러운 질문 생성")
    nature_print("    - 다른 에이전트로 전환하여 답변 유도")
    nature_print()
    nature_print("  💬 Agent Answer Node:")
    nature_print("    - 받은 질문에 대한 적절하고 친근한 답변 생성")
    nature_print("    - 대화를 이어갈 수 있는 열린 톤으로 응답")
    nature_print()


# 그래프 생성을 위한 편의 함수
def get_compiled_graph():
    """컴파일된 그래프를 반환합니다.
    
    싱글톤 패턴으로 구현하여 한 번만 생성하고 재사용합니다.
    
    Returns:
        CompiledGraph: 컴파일된 LangGraph StateGraph
    """
    if not hasattr(get_compiled_graph, '_graph'):
        get_compiled_graph._graph = create_chat_graph()
    
    return get_compiled_graph._graph
