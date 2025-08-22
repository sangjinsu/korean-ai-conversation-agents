"""언어 모델 설정 모듈

LangChain ChatOpenAI 설정과 환경변수 관리를 담당합니다.
"""

import os
from typing import Optional
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

# 환경변수 로드
load_dotenv()


class LLMConfig:
    """언어 모델 설정을 관리하는 클래스"""
    
    def __init__(
        self,
        model: str = "gpt-3.5-turbo",
        temperature: float = 0.7,
        api_key: Optional[str] = None,
    ):
        """LLM 설정을 초기화합니다.
        
        Args:
            model: 사용할 OpenAI 모델 이름
            temperature: 창의성 조절 값 (0.0-2.0)
            api_key: OpenAI API 키 (지정하지 않으면 환경변수에서 가져옴)
        """
        self.model = os.getenv("LLM_MODEL", model)
        self.temperature = float(os.getenv("LLM_TEMPERATURE", str(temperature)))
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        
        if not self.api_key:
            raise ValueError(
                "OpenAI API 키가 설정되지 않았습니다. "
                "환경변수 OPENAI_API_KEY를 설정하거나 api_key 매개변수를 전달해주세요."
            )
    
    def create_llm(self, custom_temperature: Optional[float] = None) -> ChatOpenAI:
        """ChatOpenAI 인스턴스를 생성합니다.
        
        Args:
            custom_temperature: 커스텀 온도 설정 (지정하지 않으면 기본값 사용)
        
        Returns:
            ChatOpenAI: LangChain ChatOpenAI 인스턴스
        """
        temperature = custom_temperature if custom_temperature is not None else self.temperature
        
        return ChatOpenAI(
            model=self.model,
            temperature=temperature,
            api_key=self.api_key,
            max_retries=3,  # 재시도 횟수
            timeout=30,     # 타임아웃 (초)
        )
    
    def create_creative_llm(self) -> ChatOpenAI:
        """창의성이 높은 LLM 인스턴스를 생성합니다 (temperature=0.8).
        
        Returns:
            ChatOpenAI: 창의적 응답에 적합한 ChatOpenAI 인스턴스
        """
        return self.create_llm(custom_temperature=0.8)
    
    def create_consistent_llm(self) -> ChatOpenAI:
        """일관성이 높은 LLM 인스턴스를 생성합니다 (temperature=0.3).
        
        Returns:
            ChatOpenAI: 일관된 응답에 적합한 ChatOpenAI 인스턴스
        """
        return self.create_llm(custom_temperature=0.3)


# 전역 LLM 설정 인스턴스
_global_llm_config = None


def get_llm_config() -> LLMConfig:
    """전역 LLM 설정 인스턴스를 반환합니다.
    
    싱글톤 패턴으로 구현되어 동일한 설정을 전체 앱에서 공유합니다.
    
    Returns:
        LLMConfig: 전역 LLM 설정 인스턴스
    """
    global _global_llm_config
    
    if _global_llm_config is None:
        _global_llm_config = LLMConfig()
    
    return _global_llm_config


def set_llm_config(config: LLMConfig) -> None:
    """전역 LLM 설정을 변경합니다.
    
    Args:
        config: 새로운 LLM 설정 인스턴스
    """
    global _global_llm_config
    _global_llm_config = config


# 편의 함수들
def create_default_llm() -> ChatOpenAI:
    """기본 LLM 인스턴스를 생성합니다.
    
    Returns:
        ChatOpenAI: 기본 설정의 ChatOpenAI 인스턴스
    """
    return get_llm_config().create_llm()


def create_creative_llm() -> ChatOpenAI:
    """창의적 LLM 인스턴스를 생성합니다.
    
    Returns:
        ChatOpenAI: 창의적 설정의 ChatOpenAI 인스턴스
    """
    return get_llm_config().create_creative_llm()


def create_consistent_llm() -> ChatOpenAI:
    """일관된 LLM 인스턴스를 생성합니다.
    
    Returns:
        ChatOpenAI: 일관된 설정의 ChatOpenAI 인스턴스
    """
    return get_llm_config().create_consistent_llm()
