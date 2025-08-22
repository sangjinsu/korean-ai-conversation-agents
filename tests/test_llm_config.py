"""LLM 설정 모듈 테스트

src.llm_config 모듈의 LLM 설정 관련 함수들을 테스트합니다.
"""

import pytest
import os
from unittest.mock import patch, Mock
from src.llm_config import (
    LLMConfig,
    get_llm_config,
    create_default_llm,
    create_creative_llm,
    create_consistent_llm
)


class TestLLMConfig:
    """LLMConfig 클래스 테스트"""

    @pytest.mark.unit
    def test_llm_config_creation_with_defaults(self, mock_env_vars):
        """기본값으로 LLMConfig 생성 테스트"""
        config = LLMConfig()
        
        assert config.api_key == "test-api-key"
        assert config.model == "gpt-3.5-turbo"
        assert config.temperature == 0.7
        assert config.debug is False

    @pytest.mark.unit
    def test_llm_config_creation_with_custom_values(self, monkeypatch):
        """커스텀 값으로 LLMConfig 생성 테스트"""
        monkeypatch.setenv("OPENAI_API_KEY", "custom-key")
        monkeypatch.setenv("LLM_MODEL", "gpt-4")
        monkeypatch.setenv("LLM_TEMPERATURE", "0.5")
        monkeypatch.setenv("DEBUG", "true")
        
        config = LLMConfig()
        
        assert config.api_key == "custom-key"
        assert config.model == "gpt-4"
        assert config.temperature == 0.5
        assert config.debug is True

    @pytest.mark.unit
    def test_llm_config_missing_api_key(self, monkeypatch):
        """API 키가 없을 때 예외 발생 테스트"""
        monkeypatch.delenv("OPENAI_API_KEY", raising=False)
        
        with pytest.raises(ValueError, match="OpenAI API 키가 설정되지 않았습니다"):
            LLMConfig()

    @pytest.mark.unit
    def test_llm_config_invalid_temperature(self, monkeypatch):
        """잘못된 temperature 값 테스트"""
        monkeypatch.setenv("OPENAI_API_KEY", "test-key")
        monkeypatch.setenv("LLM_TEMPERATURE", "invalid")
        
        # 잘못된 값이 주어져도 기본값으로 fallback
        config = LLMConfig()
        assert config.temperature == 0.7

    @pytest.mark.unit
    def test_llm_config_singleton_pattern(self, mock_env_vars):
        """싱글톤 패턴 테스트"""
        config1 = get_llm_config()
        config2 = get_llm_config()
        
        assert config1 is config2  # 같은 인스턴스
        assert id(config1) == id(config2)

    @pytest.mark.unit
    @patch('src.llm_config.ChatOpenAI')
    def test_create_default_llm(self, mock_chat_openai, mock_env_vars):
        """기본 LLM 생성 테스트"""
        mock_llm = Mock()
        mock_chat_openai.return_value = mock_llm
        
        llm = create_default_llm()
        
        mock_chat_openai.assert_called_once_with(
            api_key="test-api-key",
            model="gpt-3.5-turbo",
            temperature=0.7
        )
        assert llm == mock_llm

    @pytest.mark.unit
    @patch('src.llm_config.ChatOpenAI')
    def test_create_creative_llm(self, mock_chat_openai, mock_env_vars):
        """창의적 LLM 생성 테스트"""
        mock_llm = Mock()
        mock_chat_openai.return_value = mock_llm
        
        llm = create_creative_llm()
        
        # 창의적 LLM은 temperature가 1.0이어야 함
        mock_chat_openai.assert_called_once_with(
            api_key="test-api-key",
            model="gpt-3.5-turbo",
            temperature=1.0
        )
        assert llm == mock_llm

    @pytest.mark.unit
    @patch('src.llm_config.ChatOpenAI')
    def test_create_consistent_llm(self, mock_chat_openai, mock_env_vars):
        """일관된 LLM 생성 테스트"""
        mock_llm = Mock()
        mock_chat_openai.return_value = mock_llm
        
        llm = create_consistent_llm()
        
        # 일관된 LLM은 temperature가 0.1이어야 함
        mock_chat_openai.assert_called_once_with(
            api_key="test-api-key",
            model="gpt-3.5-turbo",
            temperature=0.1
        )
        assert llm == mock_llm

    @pytest.mark.unit
    def test_llm_config_str_representation(self, mock_env_vars):
        """LLMConfig 문자열 표현 테스트"""
        config = LLMConfig()
        str_repr = str(config)
        
        assert "LLMConfig" in str_repr
        assert "gpt-3.5-turbo" in str_repr
        assert "0.7" in str_repr
        # API 키는 보안상 노출되지 않아야 함
        assert "test-api-key" not in str_repr

    @pytest.mark.unit
    def test_config_caching(self, mock_env_vars):
        """설정 캐싱 동작 테스트"""
        # 첫 번째 호출
        config1 = get_llm_config()
        
        # 환경변수 변경
        os.environ["LLM_MODEL"] = "gpt-4"
        
        # 두 번째 호출 (캐시된 값 반환)
        config2 = get_llm_config()
        
        # 캐시 때문에 여전히 같은 설정
        assert config1 is config2
        assert config2.model == "gpt-3.5-turbo"  # 변경되지 않음

    @pytest.mark.unit
    def test_boolean_env_var_parsing(self, monkeypatch):
        """불린 환경변수 파싱 테스트"""
        monkeypatch.setenv("OPENAI_API_KEY", "test-key")
        
        # 다양한 true 값들
        for true_val in ["true", "True", "TRUE", "1", "yes", "Yes"]:
            monkeypatch.setenv("DEBUG", true_val)
            config = LLMConfig()
            assert config.debug is True, f"Failed for: {true_val}"
        
        # 다양한 false 값들
        for false_val in ["false", "False", "FALSE", "0", "no", "No", ""]:
            monkeypatch.setenv("DEBUG", false_val)
            config = LLMConfig()
            assert config.debug is False, f"Failed for: {false_val}"

    @pytest.mark.integration
    @patch('src.llm_config.ChatOpenAI')
    def test_llm_factory_functions_integration(self, mock_chat_openai, mock_env_vars):
        """LLM 팩토리 함수들 통합 테스트"""
        mock_llm = Mock()
        mock_chat_openai.return_value = mock_llm
        
        # 모든 팩토리 함수 호출
        default_llm = create_default_llm()
        creative_llm = create_creative_llm()
        consistent_llm = create_consistent_llm()
        
        # 모든 함수가 LLM 객체 반환
        assert default_llm == mock_llm
        assert creative_llm == mock_llm
        assert consistent_llm == mock_llm
        
        # ChatOpenAI가 3번 호출됨 (각기 다른 temperature로)
        assert mock_chat_openai.call_count == 3
        
        # 호출된 temperature 값들 확인
        call_args = [call[1]["temperature"] for call in mock_chat_openai.call_args_list]
        assert 0.7 in call_args  # default
        assert 1.0 in call_args  # creative
        assert 0.1 in call_args  # consistent


if __name__ == "__main__":
    pytest.main([__file__, "-v"])