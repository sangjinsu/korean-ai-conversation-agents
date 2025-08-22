"""채팅 시뮬레이션을 위한 상태 관리 모듈"""

from typing import List, Dict, Any, Optional
from typing_extensions import TypedDict
import random


# Nature 모드 전역 플래그 (중간 과정 출력 제어용)
_nature_mode = False


def set_nature_mode(enabled: bool) -> None:
    """Nature 모드 설정
    
    Args:
        enabled: Nature 모드 활성화 여부
    """
    global _nature_mode
    _nature_mode = enabled


def is_nature_mode() -> bool:
    """Nature 모드 상태 확인
    
    Returns:
        bool: Nature 모드 활성화 여부
    """
    return _nature_mode


def nature_print(*args, **kwargs) -> None:
    """Nature 모드가 아닐 때만 출력하는 print 함수
    
    Args:
        *args: print 함수의 위치 인수들
        **kwargs: print 함수의 키워드 인수들
    """
    if not _nature_mode:
        print(*args, **kwargs)


class ChatState(TypedDict):
    """LangGraph에서 사용할 채팅 상태 클래스
    
    모든 에이전트 노드가 공유하는 상태 정보를 관리합니다.
    LangGraph의 StateGraph에서 사용하기 위해 TypedDict를 상속받습니다.
    """
    
    # 대화 기록 저장소
    messages: List[Dict[str, Any]]
    
    # 현재 턴 정보
    turn_count: int
    
    # 현재 활성 에이전트 ("agent1" 또는 "agent2")
    current_agent: str
    
    # 현재 에이전트의 처리 단계 ("decide", "question", "answer")
    current_phase: str
    
    # 마지막에 수행한 행동 ("question" 또는 "answer" 또는 None)
    last_action: Optional[str]
    
    # 다음에 수행할 행동 (decide 노드에서 결정됨)
    next_action: Optional[str]
    
    # AI가 준비한 질문/답변 내용 (노드 간 전달용)
    prepared_content: str
    
    # AI의 사고 과정 (디버깅 및 로깅용)
    thinking_process: str
    
    # 대화 종료 여부
    is_finished: bool
    
    # 대화 주제 (사용자가 지정한 주제, 선택사항)
    topic: Optional[str]


def create_initial_state(topic: Optional[str] = None) -> ChatState:
    """초기 채팅 상태를 생성합니다.
    
    Args:
        topic: 대화 주제 (선택사항)
    
    Returns:
        ChatState: 초기화된 채팅 상태 객체
    """
    # 대화 시작 에이전트를 랜덤으로 선택
    starting_agent = random.choice(["Odin", "Tim"])
    
    return ChatState(
        messages=[],
        turn_count=0,
        current_agent=starting_agent,  # 랜덤으로 선택된 시작 에이전트
        current_phase="decide",
        last_action=None,
        next_action=None,
        prepared_content="",
        thinking_process="",
        is_finished=False,
        topic=topic,
    )


def add_message(state: ChatState, speaker: str, content: str, turn: int, action_type: str = "unknown") -> Dict[str, Any]:
    """메시지를 채팅 기록에 추가합니다.
    
    Args:
        state: 현재 채팅 상태
        speaker: 메시지를 보낸 에이전트 ("Odin" 또는 "Tim")
        content: 메시지 내용
        turn: 현재 턴 번호
        action_type: 행동 유형 ("question" 또는 "answer")
        
    Returns:
        Dict[str, Any]: 추가할 메시지 딕셔너리
    """
    return {
        "speaker": speaker,
        "content": content,
        "turn": turn,
        "action_type": action_type,  # 질문/답변 구분용
        "timestamp": None,  # 필요시 추가 가능
    }


def get_conversation_history(state: ChatState, limit: int = 5) -> str:
    """최근 대화 기록을 문자열로 반환합니다.
    
    Args:
        state: 현재 채팅 상태
        limit: 최근 몇 개의 메시지를 가져올지 (기본값: 5)
        
    Returns:
        str: 포맷된 대화 기록 문자열
    """
    if not state["messages"]:
        return "(대화 없음)"
    
    recent_messages = state["messages"][-limit:]
    history_lines = []
    
    for msg in recent_messages:
        speaker_name = "질문자" if msg["speaker"] == "questioner" else "답변자"
        history_lines.append(f"{speaker_name}: {msg['content']}")
    
    return "\n".join(history_lines)


def should_conversation_end(state: ChatState, max_turns: int = 10) -> bool:
    """대화를 종료할지 판단합니다.
    
    Args:
        state: 현재 채팅 상태
        max_turns: 최대 턴 수 (기본값: 10)
        
    Returns:
        bool: 대화 종료 여부
    """
    return state["turn_count"] >= max_turns or state["is_finished"]
