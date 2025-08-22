"""통합 에이전트 노드 모듈

각 에이전트가 질문과 답변을 모두 할 수 있는 유연한 멀티 에이전트 시스템을 구현합니다.
각 에이전트는 대화 맥락을 보고 질문할지 답변할지 스스로 결정합니다.
"""

from langchain_core.messages import SystemMessage, HumanMessage
from ..state import ChatState, add_message, get_conversation_history, should_conversation_end, nature_print
from ..llm_config import create_default_llm, create_creative_llm, create_consistent_llm


def agent_decide_node(state: ChatState) -> ChatState:
    """에이전트가 다음에 질문할지 답변할지 결정하는 노드
    
    대화의 맥락과 흐름을 AI가 분석하여 다음 행동을 결정합니다.
    
    Args:
        state: 현재 채팅 상태
        
    Returns:
        ChatState: 업데이트된 채팅 상태 (next_action 설정됨)
    """
    current_agent = state["current_agent"]
    nature_print(f"[{current_agent} - 결정] 다음 행동을 결정하는 중...")
    
    # 대화 히스토리 가져오기
    conversation_history = get_conversation_history(state, limit=6)
    
    # 첫 대화인 경우 질문으로 시작 (안정성 보장)
    if not state["messages"]:
        nature_print(f"  → 첫 대화이므로 질문으로 시작")
        updated_state = state.copy()
        updated_state.update({
            "next_action": "question",
            "current_phase": "question",
            "thinking_process": "첫 대화 - 질문으로 시작"
        })
        return updated_state
    
    # 질문-답변 순서 강제 (마지막 메시지 기반으로 결정)
    if state["messages"]:
        last_message = state["messages"][-1]
        last_action_type = last_message.get("action_type", "unknown")
        
        nature_print(f"  → 마지막 행동: {last_action_type}")
        
        # 질문 후에는 반드시 답변
        if last_action_type == "question":
            forced_action = "answer"
            nature_print(f"  → 질문 후 답변 강제: {forced_action}")
            updated_state = state.copy()
            updated_state.update({
                "next_action": forced_action,
                "current_phase": forced_action,
                "thinking_process": f"질문 후 답변 강제: {forced_action}"
            })
            return updated_state
        
        # 답변 후에는 상황에 따라 질문 또는 종료
        elif last_action_type == "answer":
            # 대화가 충분히 진행되었으면 가끔 종료 고려
            if state["turn_count"] >= 8:
                # 70% 확률로 질문 계속, 30% 확률로 종료 고려
                import random
                if random.random() < 0.3:
                    nature_print(f"  → 답변 후 종료 고려 (턴 {state['turn_count']})")
                    # AI가 종료할지 결정하도록 넘김
                    pass  # AI 결정 로직으로 진행
                else:
                    forced_action = "question"
                    
                    # 다음 질문자 결정 (현재 에이전트 vs 다른 에이전트)
                    current_agent = state["current_agent"]
                    other_agent = "Tim" if current_agent == "Odin" else "Odin"
                    
                    # 8턴 이후: 50% 확률로 다른 에이전트가 질문, 50% 확률로 현재 에이전트가 계속
                    if random.random() < 0.5:
                        next_questioner = other_agent
                        nature_print(f"  → 답변 후 질문 강제: {forced_action} (다른 에이전트: {next_questioner})")
                    else:
                        next_questioner = current_agent
                        nature_print(f"  → 답변 후 질문 강제: {forced_action} (같은 에이전트: {next_questioner})")
                    
                    updated_state = state.copy()
                    updated_state.update({
                        "next_action": forced_action,
                        "current_phase": forced_action,
                        "current_agent": next_questioner,  # 다음 질문자로 에이전트 설정
                        "thinking_process": f"답변 후 질문 강제: {forced_action} by {next_questioner}"
                    })
                    return updated_state
            else:
                # 초기 단계에서는 항상 질문으로 이어짐
                forced_action = "question"
                
                # 다음 질문자 결정 (현재 에이전트 vs 다른 에이전트)
                current_agent = state["current_agent"]
                other_agent = "Tim" if current_agent == "Odin" else "Odin"
                
                # 60% 확률로 다른 에이전트가 질문, 40% 확률로 현재 에이전트가 계속
                import random
                if random.random() < 0.6:
                    next_questioner = other_agent
                    nature_print(f"  → 답변 후 질문 강제: {forced_action} (다른 에이전트: {next_questioner})")
                else:
                    next_questioner = current_agent
                    nature_print(f"  → 답변 후 질문 강제: {forced_action} (같은 에이전트: {next_questioner})")
                
                updated_state = state.copy()
                updated_state.update({
                    "next_action": forced_action,
                    "current_phase": forced_action,
                    "current_agent": next_questioner,  # 다음 질문자로 에이전트 설정
                    "thinking_process": f"답변 후 질문 강제: {forced_action} by {next_questioner}"
                })
                return updated_state
    
    # AI를 사용하여 다음 행동 결정
    topic_context = f"\\n\\n대화 주제: {state['topic']}" if state.get('topic') else ""
    
    system_prompt = f"""당신은 자연스러운 대화 흐름을 분석하는 AI입니다.
현재 대화 상황을 보고 대화를 계속할지 종료할지 결정하세요.

현재 상황:
- 이미 질문-답변 순서는 강제로 제어되고 있습니다
- 당신은 대화를 "continue" 또는 "end" 중에서만 결정하면 됩니다
- 대화가 충분히 진행되었고 자연스럽게 마무리할 시점이면 → "end"
- 아직 더 대화할 여지가 있다면 → "continue"
- 대화 주제가 있다면 그 주제와 관련된 방향으로 진행{topic_context}

응답 형식: "continue" 또는 "end" 중 하나만 출력하세요."""

    user_prompt = f"""현재 대화 기록:
{conversation_history}

위 대화 흐름을 보고 대화를 계속할지 종료할지 결정해주세요.
- 대화가 자연스럽게 마무리될 시점이면 "end"
- 아직 더 대화할 여지가 있다면 "continue"""

    try:
        llm = create_default_llm()
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt)
        ]
        
        response = llm.invoke(messages)
        decision = response.content.strip().lower()
        
        # 결정 결과 처리
        if decision == "end":
            updated_state = state.copy()
            updated_state.update({
                "next_action": None,
                "current_phase": "end",
                "is_finished": True,
                "thinking_process": f"AI 결정: 대화 종료"
            })
            nature_print(f"  → AI 결정: 대화 종료")
            return updated_state
        elif decision == "continue":
            # continue인 경우 다음 행동 결정 (질문-답변 패턴 유지)
            if state["messages"]:
                last_message = state["messages"][-1]
                last_action_type = last_message.get("action_type", "unknown")
                next_action = "answer" if last_action_type == "question" else "question"
            else:
                next_action = "question"  # 첫 시작은 질문
            
            # 다음 행동이 질문인 경우, 누가 질문할지 결정
            if next_action == "question":
                current_agent = state["current_agent"]
                other_agent = "Tim" if current_agent == "Odin" else "Odin"
                
                # AI가 continue 결정한 경우: 55% 확률로 다른 에이전트가 질문
                import random
                if random.random() < 0.55:
                    next_questioner = other_agent
                    nature_print(f"  → AI 결정: 대화 계속 → {next_action} (다른 에이전트: {next_questioner})")
                else:
                    next_questioner = current_agent
                    nature_print(f"  → AI 결정: 대화 계속 → {next_action} (같은 에이전트: {next_questioner})")
                
                updated_state = state.copy()
                updated_state.update({
                    "next_action": next_action,
                    "current_phase": next_action,
                    "current_agent": next_questioner,  # 다음 질문자로 에이전트 설정
                    "thinking_process": f"AI 결정: 대화 계속 → {next_action} by {next_questioner}"
                })
                return updated_state
            else:
                # 답변인 경우는 현재 에이전트 유지
                updated_state = state.copy()
                updated_state.update({
                    "next_action": next_action,
                    "current_phase": next_action,
                    "thinking_process": f"AI 결정: 대화 계속 → {next_action}"
                })
                nature_print(f"  → AI 결정: 대화 계속 → {next_action}")
                return updated_state
        else:
            # 잘못된 응답인 경우 기본값 사용 (대화 계속)
            nature_print(f"  ⚠️ 잘못된 AI 응답: {decision}, 대화 계속으로 처리")
            if state["messages"]:
                last_message = state["messages"][-1]
                last_action_type = last_message.get("action_type", "unknown")
                next_action = "answer" if last_action_type == "question" else "question"
            else:
                next_action = "question"
            
            # 다음 행동이 질문인 경우, 누가 질문할지 결정
            if next_action == "question":
                current_agent = state["current_agent"]
                other_agent = "Tim" if current_agent == "Odin" else "Odin"
                
                # 잘못된 응답 처리: 50% 확률로 다른 에이전트가 질문
                import random
                if random.random() < 0.5:
                    next_questioner = other_agent
                    nature_print(f"  → 잘못된 응답 처리 → {next_action} (다른 에이전트: {next_questioner})")
                else:
                    next_questioner = current_agent
                    nature_print(f"  → 잘못된 응답 처리 → {next_action} (같은 에이전트: {next_questioner})")
                
                updated_state = state.copy()
                updated_state.update({
                    "next_action": next_action,
                    "current_phase": next_action,
                    "current_agent": next_questioner,  # 다음 질문자로 에이전트 설정
                    "thinking_process": f"잘못된 응답 처리 → {next_action} by {next_questioner}"
                })
                return updated_state
            else:
                # 답변인 경우는 현재 에이전트 유지
                updated_state = state.copy()
                updated_state.update({
                    "next_action": next_action,
                    "current_phase": next_action,
                    "thinking_process": f"잘못된 응답 처리 → {next_action}"
                })
                return updated_state
            
    except Exception as e:
        nature_print(f"  ⚠️ AI 호출 실패: {e}")
        # 폴백: 대화가 충분히 진행되었으면 종료, 아니면 계속
        if state["turn_count"] >= 10:
            updated_state = state.copy()
            updated_state.update({
                "next_action": None,
                "current_phase": "end",
                "is_finished": True,
                "thinking_process": "AI 호출 실패로 인한 안전 종료"
            })
            nature_print(f"  → 안전 종료")
            return updated_state
        else:
            # 질문-답변 패턴 유지
            if state["messages"]:
                last_message = state["messages"][-1]
                last_action_type = last_message.get("action_type", "unknown")
                fallback_action = "answer" if last_action_type == "question" else "question"
            else:
                fallback_action = "question"
            
            # 다음 행동이 질문인 경우, 누가 질문할지 결정
            if fallback_action == "question":
                current_agent = state["current_agent"]
                other_agent = "Tim" if current_agent == "Odin" else "Odin"
                
                # 폴백 처리: 50% 확률로 다른 에이전트가 질문
                import random
                if random.random() < 0.5:
                    next_questioner = other_agent
                    nature_print(f"  → 폴백 결정: {fallback_action} (다른 에이전트: {next_questioner})")
                else:
                    next_questioner = current_agent  
                    nature_print(f"  → 폴백 결정: {fallback_action} (같은 에이전트: {next_questioner})")
                
                updated_state = state.copy()
                updated_state.update({
                    "next_action": fallback_action,
                    "current_phase": fallback_action,
                    "current_agent": next_questioner,  # 다음 질문자로 에이전트 설정
                    "thinking_process": f"폴백 결정: {fallback_action} by {next_questioner}"
                })
                return updated_state
            else:
                # 답변인 경우는 현재 에이전트 유지
                updated_state = state.copy()
                updated_state.update({
                    "next_action": fallback_action,
                    "current_phase": fallback_action,
                    "thinking_process": f"폴백 결정: {fallback_action}"
                })
                nature_print(f"  → 폴백 결정: {fallback_action}")
                return updated_state


def agent_question_node(state: ChatState) -> ChatState:
    """에이전트가 질문을 생성하고 발화하는 노드
    
    Args:
        state: 현재 채팅 상태
        
    Returns:
        ChatState: 업데이트된 채팅 상태 (질문이 메시지로 추가됨)
    """
    current_agent = state["current_agent"]
    nature_print(f"[{current_agent} - 질문] 질문을 생성하는 중...")
    
    # 대화 히스토리 가져오기
    conversation_history = get_conversation_history(state, limit=4)
    
    # 첫 번째 질문인 경우 주제에 따라 인사 구성
    if not state["messages"]:
        topic = state.get("topic")
        if topic:
            question = f"안녕하세요! {topic}에 대해 이야기해보면 좋을 것 같아요. 어떻게 생각하시나요?"
        else:
            question = "안녕하세요! 오늘 어떻게 지내고 계신가요?"
        
        nature_print(f"  → 첫 질문 생성: {question}")
    else:
        # AI를 사용하여 질문 생성
        topic = state.get("topic")
        topic_instruction = f"\\n- 대화 주제는 '{topic}'입니다. 이 주제와 관련된 질문을 우선시하세요" if topic else ""
        
        system_prompt = f"""당신은 호기심 많고 친근한 대화 상대입니다.
이전 대화 내용을 고려하여 자연스럽고 흥미로운 질문을 만드세요.

지침:
- 이전 대화 내용을 고려하여 연관성 있는 질문을 만드세요{topic_instruction}
- 너무 개인적이거나 민감한 질문은 피하세요
- 상대방이 쉽게 답할 수 있는 질문을 선택하세요
- 질문만 생성하고, 다른 설명은 하지 마세요
- 한 번에 하나의 질문만 만드세요
- 절대로 이모지를 사용하지 마세요 (😀, 😂, ❤️, 😊 등)
- 감정 표현은 말로 나타내세요 (예: 기분 좋아요, 즐거운, 행복한)"""

        topic_context = f"\\n\\n대화 주제: {topic} (이 주제와 관련된 질문을 우선적으로 고려해주세요)" if topic else ""
        
        user_prompt = f"""이전 대화:
{conversation_history}{topic_context}

위 대화를 바탕으로 자연스럽게 이어갈 수 있는 질문을 생각해주세요."""

        try:
            llm = create_creative_llm()
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=user_prompt)
            ]
            
            response = llm.invoke(messages)
            question = response.content.strip()
            nature_print(f"  → AI 생성 질문: {question}")
            
        except Exception as e:
            nature_print(f"  ⚠️ AI 호출 실패: {e}")
            # 폴백 질문
            fallback_questions = [
                "그것에 대해 더 자세히 말씀해주실 수 있나요?",
                "어떤 생각이 드시나요?",
                "그 경험은 어떠셨나요?",
                "다른 의견은 어떠세요?"
            ]
            question = fallback_questions[state["turn_count"] % len(fallback_questions)]
            nature_print(f"  → 폴백 질문 사용: {question}")

    # 메시지 생성 및 상태 업데이트
    new_message = add_message(
        state=state,
        speaker=current_agent,  # 현재 에이전트 이름 (Odin 또는 Tim)
        content=question,
        turn=state["turn_count"] + 1,
        action_type="question"  # 질문 행동
    )
    
    # 다음 에이전트로 전환 (Odin ↔ Tim)
    next_agent = "Tim" if current_agent == "Odin" else "Odin"
    
    updated_state = state.copy()
    updated_state.update({
        "messages": state["messages"] + [new_message],
        "turn_count": state["turn_count"] + 1,
        "current_agent": next_agent,
        "current_phase": "decide",
        "last_action": "question",
        "next_action": None,
        "prepared_content": "",
        "thinking_process": ""
    })
    
    nature_print(f"[{current_agent}] {question}")
    nature_print()
    
    return updated_state


def agent_answer_node(state: ChatState) -> ChatState:
    """에이전트가 답변을 생성하고 발화하는 노드
    
    Args:
        state: 현재 채팅 상태
        
    Returns:
        ChatState: 업데이트된 채팅 상태 (답변이 메시지로 추가됨)
    """
    current_agent = state["current_agent"]
    nature_print(f"[{current_agent} - 답변] 답변을 생성하는 중...")
    
    if not state["messages"]:
        nature_print("  ⚠️ 질문이 없습니다!")
        updated_state = state.copy()
        updated_state.update({
            "prepared_content": "안녕하세요! 무엇을 도와드릴까요?",
            "thinking_process": "질문 없음 - 기본 인사"
        })
        return updated_state
    
    # 마지막 질문 가져오기
    last_message = state["messages"][-1]
    last_question = last_message["content"]
    
    # 대화 맥락 구성
    conversation_context = get_conversation_history(state, limit=3)
    
    nature_print(f"  → 받은 질문: {last_question}")
    
    # AI를 사용하여 답변 생성
    topic = state.get("topic")
    topic_instruction = f"\\n- 대화 주제는 '{topic}'입니다. 이 주제와 관련된 답변을 우선시하세요" if topic else ""
    
    system_prompt = f"""당신은 친절하고 도움이 되는 답변자입니다.
질문을 이해하고 적절한 답변을 제공하는 것이 목표입니다.

특징:
- 친절하고 도움이 되려고 노력합니다
- 개인적인 경험이나 의견을 자연스럽게 포함시킵니다
- 상대방이 더 대화하고 싶어질 만한 답변을 제공합니다
- 너무 길지 않고 적당한 길이로 답변합니다
- 대화를 이어갈 수 있는 열린 톤으로 말합니다

지침:
- 질문의 의도를 파악하고 도움이 되는 답변을 준비하세요{topic_instruction}
- 개인적인 경험이나 의견을 자연스럽게 포함하세요
- 너무 길지 않고 적당한 길이로 답변하세요
- 상대방이 더 대화하고 싶어질 만한 답변을 만드세요
- 대화의 맥락을 고려하여 자연스럽게 연결되는 답변을 하세요
- 절대로 이모지를 사용하지 마세요 (😀, 😂, ❤️, 😊 등)
- 감정 표현은 말로 나타내세요 (예: 기분 좋아요, 즐거운, 행복한)"""

    topic_context = f"\\n\\n대화 주제: {topic} (이 주제와 관련된 답변을 우선적으로 고려해주세요)" if topic else ""
    
    user_prompt = f"""최근 대화:
{conversation_context}{topic_context}

마지막 질문 "{last_question}"에 대한 답변을 생각해주세요.
자연스럽고 친근한 답변을 준비해주세요."""

    try:
        # 창의적인 답변을 위해 높은 temperature 사용
        llm = create_creative_llm()
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt)
        ]
        
        response = llm.invoke(messages)
        answer = response.content.strip()
        nature_print(f"  → AI 생성 답변: {answer}")
        
    except Exception as e:
        nature_print(f"  ⚠️ AI 호출 실패: {e}")
        # 폴백 답변
        fallback_responses = [
            "좋은 질문이네요! 생각해볼게요.",
            "그렇게 생각해보니 흥미로운 주제네요.",
            "정말 재미있는 얘기네요!",
            "그런 게 있었군요. 새로운걸 알게 되었어요."
        ]
        answer = fallback_responses[state["turn_count"] % len(fallback_responses)]
        nature_print(f"  → 폴백 답변 사용: {answer}")

    # 메시지 생성 및 상태 업데이트
    new_message = add_message(
        state=state,
        speaker=current_agent,  # 현재 에이전트 이름 (Odin 또는 Tim)
        content=answer,
        turn=state["turn_count"] + 1,
        action_type="answer"  # 답변 행동
    )
    
    # 대화 종료 여부 확인
    new_turn_count = state["turn_count"] + 1
    is_finished = should_conversation_end(
        {**state, "turn_count": new_turn_count}, 
        max_turns=15
    )
    
    # 답변 후에는 에이전트 전환하지 않음 (누가 다음 질문할지는 decide에서 결정)
    updated_state = state.copy()
    updated_state.update({
        "messages": state["messages"] + [new_message],
        "turn_count": new_turn_count,
        "current_agent": current_agent if not is_finished else "finished",  # 현재 에이전트 유지
        "current_phase": "decide" if not is_finished else "end",
        "last_action": "answer",
        "next_action": None,
        "prepared_content": "",
        "thinking_process": "",
        "is_finished": is_finished
    })
    
    nature_print(f"[{current_agent}] {answer}")
    
    if is_finished:
        nature_print("\\n=== 대화 종료 ===")
        nature_print(f"총 {new_turn_count}턴의 대화를 완성했습니다!")
    else:
        nature_print()
    
    return updated_state