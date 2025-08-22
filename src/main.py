"""멀티 에이전트 채팅 시뮬레이션 메인 실행 파일

LangGraph를 사용한 질문자-답변자 에이전트 간의 대화 시뮬레이션을 실행합니다.
"""

import asyncio
import sys
import argparse
from pathlib import Path
from dotenv import load_dotenv

# 환경변수 로드
load_dotenv()

# 프로젝트 루트 디렉토리를 Python 경로에 추가
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.state import create_initial_state, set_nature_mode
from src.graph import create_chat_graph, print_graph_info
from src.llm_config import get_llm_config


def parse_arguments():
    """명령줄 인수를 파싱합니다."""
    parser = argparse.ArgumentParser(
        description="멀티 에이전트 채팅 시뮬레이션",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
실행 모드:
  기본 모드: 전체 정보와 함께 상세한 시뮬레이션 실행
  nature 모드: 정제된 대화 내용만 간결하게 출력

예시:
  python -m src.main                        # 기본 모드
  python -m src.main nature                 # nature 모드
  python -m src.main --topic "여행"         # 여행 주제로 기본 모드
  python -m src.main nature --topic "음식"  # 음식 주제로 nature 모드
        """
    )
    
    parser.add_argument(
        "mode",
        nargs="?",
        default="default",
        choices=["default", "nature"],
        help="실행 모드 선택 (기본값: default)"
    )
    
    parser.add_argument(
        "--topic",
        type=str,
        help="대화 주제 지정 (예: 여행, 음식, 취미, 영화 등)"
    )
    
    return parser.parse_args()


def print_nature_conversation(state):
    """nature 모드용 시각적으로 향상된 간결한 대화 출력"""
    if not state or not state.get("messages"):
        return
    
    # 대화 시작 표시
    print("🌟 자연스러운 대화 시작\n")
        
    for msg in state["messages"]:
        # action_type에 따라 이모지 결정 (질문=🤔, 답변=💭)
        action_type = msg.get("action_type", "unknown")
        speaker = msg["speaker"]
        
        if action_type == "question":
            print(f"🤔 {speaker}: {msg['content']}")
        elif action_type == "answer":
            print(f"💭 {speaker}: {msg['content']}")
        else:
            # 기존 호환성을 위한 fallback
            if msg["speaker"] == "Odin":
                print(f"🤔 Odin: {msg['content']}")
            elif msg["speaker"] == "Tim":
                print(f"💭 Tim: {msg['content']}")
            elif msg["speaker"] == "questioner":
                print(f"🤔 질문자: {msg['content']}")
            else:
                print(f"💭 답변자: {msg['content']}")
        print()  # 메시지 간 간격
    
    # 대화 완료 표시
    print("✨ 대화 완료")


async def run_nature_simulation(topic=None):
    """nature 모드 채팅 시뮬레이션 실행"""
    try:
        # Nature 모드 활성화 (중간 과정 출력 제거)
        set_nature_mode(True)
        
        # 최소한의 설정 확인 (에러 방지용)
        llm_config = get_llm_config()
        
        # 채팅 그래프 생성
        graph = create_chat_graph()
        initial_state = create_initial_state(topic)
        
        # 대화 시작 표시
        print("🌟 자연스러운 대화 시작\n")
        
        # 그래프 실행 - 실시간 대화 출력
        final_state = None
        last_message_count = 0
        
        # recursion_limit 설정을 위한 config
        config = {"recursion_limit": 50}
        
        async for state in graph.astream(initial_state, config=config):
            if state:
                current_state = None
                if isinstance(state, dict):
                    for node_name, node_state in state.items():
                        if node_name != "__end__" and isinstance(node_state, dict):
                            current_state = node_state
                            final_state = node_state
                else:
                    current_state = state
                    final_state = state
                
                # 새로운 메시지가 추가되었으면 실시간 출력
                if current_state and current_state.get("messages"):
                    messages = current_state["messages"]
                    new_messages = messages[last_message_count:]
                    
                    for msg in new_messages:
                        # action_type에 따라 이모지 결정 (질문=🤔, 답변=💭)
                        action_type = msg.get("action_type", "unknown")
                        speaker = msg["speaker"]
                        
                        if action_type == "question":
                            print(f"🤔 {speaker}: {msg['content']}")
                        elif action_type == "answer":
                            print(f"💭 {speaker}: {msg['content']}")
                        else:
                            # 기존 호환성을 위한 fallback
                            if msg["speaker"] == "Odin":
                                print(f"🤔 Odin: {msg['content']}")
                            elif msg["speaker"] == "Tim":
                                print(f"💭 Tim: {msg['content']}")
                            elif msg["speaker"] == "questioner":
                                print(f"🤔 질문자: {msg['content']}")
                            else:
                                print(f"💭 답변자: {msg['content']}")
                        print()  # 메시지 간 간격
                    
                    last_message_count = len(messages)
        
        # 대화 완료 표시
        print("✨ 대화 완료")
            
    except KeyboardInterrupt:
        print("\n⚠️ 대화가 중단되었습니다.")
        sys.exit(0)
    except Exception as e:
        print(f"❌ 오류: {e}")
        sys.exit(1)


def print_welcome_message():
    """환영 메시지를 출력합니다."""
    print("=" * 60)
    print("🤖 멀티 에이전트 채팅 시뮬레이션에 오신 것을 환영합니다!")
    print("=" * 60)
    print()
    print("이 프로그램은 LangGraph와 LangChain을 사용하여")
    print("두 AI 에이전트 간의 자연스러운 대화를 시뮬레이션합니다.")
    print()
    print("📝 에이전트 소개:")
    print("  - 질문자 (Questioner): 호기심 많고 친근한 질문을 합니다")
    print("  - 답변자 (Answerer): 친절하고 도움이 되는 답변을 제공합니다")
    print()
    print("-" * 60)
    print()


def print_conversation_summary(state):
    """대화 요약을 출력합니다."""
    print("\n" + "=" * 60)
    print("📊 대화 요약")
    print("=" * 60)
    print(f"총 턴 수: {state['turn_count']}")
    print(f"총 메시지 수: {len(state['messages'])}")
    print()
    
    print("💬 전체 대화 내용:")
    print("-" * 40)
    for msg in state["messages"]:
        speaker_name = msg["speaker"]
        if speaker_name == "questioner":
            speaker_name = "질문자"
        elif speaker_name == "answerer":
            speaker_name = "답변자"
        # Odin, Tim은 그대로 표시
        print(f"[턴 {msg['turn']}] {speaker_name}: {msg['content']}")
    print("-" * 40)


async def run_chat_simulation(topic=None):
    """채팅 시뮬레이션을 실행합니다."""
    try:
        # 기본 모드 활성화 (중간 과정 출력 표시)
        set_nature_mode(False)
        
        # LLM 설정 확인
        print("🔧 환경 설정 확인 중...")
        llm_config = get_llm_config()
        print(f"  ✅ LLM 모델: {llm_config.model}")
        print(f"  ✅ Temperature: {llm_config.temperature}")
        if topic:
            print(f"  ✅ 대화 주제: {topic}")
        print()
        
        # 그래프 정보 출력
        print_graph_info()
        
        # 채팅 그래프 생성
        graph = create_chat_graph()
        
        # 초기 상태 생성
        print("🚀 대화 시뮬레이션을 시작합니다...")
        print("=" * 60)
        print()
        
        initial_state = create_initial_state(topic)
        
        # 그래프 실행
        final_state = None
        # recursion_limit 설정을 위한 config
        config = {"recursion_limit": 50}
        
        async for state in graph.astream(initial_state, config=config):
            # 중간 상태를 저장 (마지막 상태가 최종 상태)
            if state:
                # state가 딕셔너리인 경우 처리
                if isinstance(state, dict):
                    # 각 노드의 출력을 확인
                    for node_name, node_state in state.items():
                        if node_name != "__end__" and isinstance(node_state, dict):
                            final_state = node_state
                else:
                    final_state = state
        
        # 대화 요약 출력
        if final_state:
            print_conversation_summary(final_state)
        else:
            print("\n⚠️ 대화가 정상적으로 완료되지 않았습니다.")
        
        print("\n✨ 시뮬레이션이 성공적으로 완료되었습니다!")
        
    except KeyboardInterrupt:
        print("\n\n⚠️ 사용자에 의해 중단되었습니다.")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ 오류가 발생했습니다: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


def main():
    """메인 함수"""
    # 명령줄 인수 파싱
    args = parse_arguments()
    
    # 모드에 따른 실행
    if args.mode == "nature":
        # nature 모드: 간결한 출력
        try:
            asyncio.run(run_nature_simulation(args.topic))
        except RuntimeError as e:
            if "asyncio.run() cannot be called from a running event loop" in str(e):
                loop = asyncio.get_event_loop()
                loop.run_until_complete(run_nature_simulation(args.topic))
            else:
                raise
    else:
        # 기본 모드: 전체 정보 출력
        print_welcome_message()
        
        try:
            asyncio.run(run_chat_simulation(args.topic))
        except RuntimeError as e:
            if "asyncio.run() cannot be called from a running event loop" in str(e):
                loop = asyncio.get_event_loop()
                loop.run_until_complete(run_chat_simulation(args.topic))
            else:
                raise


if __name__ == "__main__":
    main()
