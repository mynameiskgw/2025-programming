"""
벽지 및 가구 색상 추천 웹사이트
Streamlit 기반 색상 추천 앱
"""

import streamlit as st
from typing import Tuple, Optional
import openai
import re
import os

# 페이지 설정
st.set_page_config(
    page_title="색상 추천",
    page_icon="🎨",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 세션 상태 초기화
def load_preconfigured_api_key() -> Optional[str]:
    """사전에 설정된 OpenAI API 키를 불러옵니다."""
    if '_preconfigured_api_key' in st.session_state:
        return st.session_state['_preconfigured_api_key']
    
    api_key: Optional[str] = None
    
    if "OPENAI_API_KEY" in st.secrets:
        api_key = st.secrets["OPENAI_API_KEY"]
    elif "OPENAI_API_KEY" in os.environ:
        api_key = os.environ["OPENAI_API_KEY"]
    
    st.session_state['_preconfigured_api_key'] = api_key
    return api_key


if 'current_page' not in st.session_state:
    st.session_state.current_page = 'main'
if 'recommended_colors' not in st.session_state:
    st.session_state.recommended_colors = []
if 'api_key' not in st.session_state:
    st.session_state.api_key = load_preconfigured_api_key()


def hex_to_rgb(hex_color: str) -> Tuple[int, int, int]:
    """HEX 색상 코드를 RGB 튜플로 변환"""
    hex_color = hex_color.lstrip('#')
    return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))


def rgb_to_hex(r: int, g: int, b: int) -> str:
    """RGB 값을 HEX 색상 코드로 변환"""
    return f"#{r:02x}{g:02x}{b:02x}".upper()


def validate_hex_color(hex_color: str) -> bool:
    """HEX 색상 코드 유효성 검사"""
    pattern = r'^#([A-Fa-f0-9]{6}|[A-Fa-f0-9]{3})$'
    return bool(re.match(pattern, hex_color))


def render_colored_recommendations(recommendation_text: str) -> None:
    """추천 텍스트 내 HEX 코드 옆에 색상 미리보기 박스를 함께 렌더링"""
    color_pattern = re.compile(r'#([A-Fa-f0-9]{3}|[A-Fa-f0-9]{6})')
    styled_lines = []

    for raw_line in recommendation_text.strip().splitlines():
        line = raw_line.strip()
        match = color_pattern.search(line)

        if match:
            hex_code = match.group(0)
            normalized = hex_code.upper()

            if len(normalized) == 4:
                normalized = '#' + ''.join(ch * 2 for ch in normalized[1:])

            swatch = (
                f'<span style="display:inline-block; width:14px; height:14px; border-radius:3px; '
                f'border:1px solid #ccc; margin-right:8px; vertical-align:middle; '
                f'background-color:{normalized};"></span>'
            )
            styled_lines.append(f'{swatch}<span>{line}</span>')
        else:
            styled_lines.append(f'<span>{line}</span>')

    st.markdown('<br>'.join(styled_lines), unsafe_allow_html=True)


def show_main_page():
    """메인 페이지 - 기능 선택"""
    st.title("🎨 색상 추천")
    st.markdown("---")
    
    st.subheader("원하는 기능을 선택하세요")
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("🌈 분위기별 색상 추천", use_container_width=True, type="primary"):
            st.session_state.current_page = 'color_recommendation'
            st.rerun()
        
        if st.button("🔄 색상 번호 변환", use_container_width=True):
            st.session_state.current_page = 'color_converter'
            st.rerun()
        
        if st.button("📋 색상표 보기", use_container_width=True):
            st.session_state.current_page = 'color_palette'
            st.rerun()
    
    with col2:
        st.info("🎯 원하는 기능을 선택하세요.")
    
    st.markdown("---")
    st.info("💡 **사용 방법**: 위 버튼을 클릭하여 원하는 기능을 선택하세요.")


def show_color_recommendation():
    """분위기별 색상 추천 페이지"""
    st.title("🌈 분위기별 색상 추천")
    
    # 뒤로가기 버튼
    if st.button("← 처음으로"):
        st.session_state.current_page = 'main'
        st.session_state.recommended_colors = []
        st.rerun()
    
    st.markdown("---")
    
    # 분위기 키워드 선택
    mood_keywords = [
        "모던", "미니멀", "빈티지", "로맨틱", "자연스러운", "따뜻한",
        "시원한", "럭셔리", "캐주얼", "클래식", "산뜻한", "우아한",
        "활기찬", "차분한", "세련된", "컨템포러리"
    ]
    
    st.subheader("원하는 분위기를 선택하세요 (복수 선택 가능)")
    selected_moods = st.multiselect(
        "분위기 키워드",
        mood_keywords,
        default=[],
        label_visibility="collapsed"
    )
    
    # OpenAI API 키 설정
    preconfigured_api_key = load_preconfigured_api_key()
    current_api_key = st.session_state.get('api_key')
    
    if preconfigured_api_key and not current_api_key:
        st.session_state.api_key = preconfigured_api_key
        current_api_key = preconfigured_api_key
    
    if current_api_key:
        st.success("OpenAI API 키가 사전에 설정되었습니다. 추가 입력 없이 사용할 수 있습니다.")
        override_key = st.checkbox("다른 API 키 사용하기")
        if override_key:
            new_api_key = st.text_input(
                "새로운 OpenAI API 키를 입력하세요",
                type="password",
                help="사전 설정된 키를 변경하려면 새로운 키를 입력하세요."
            ).strip()
            if new_api_key:
                st.session_state.api_key = new_api_key
                current_api_key = new_api_key
    else:
        new_api_key = st.text_input(
            "OpenAI API 키를 입력하세요",
            type="password",
            help="ChatGPT API를 사용하기 위한 API 키가 필요합니다."
        ).strip()
        if new_api_key:
            st.session_state.api_key = new_api_key
            current_api_key = new_api_key
    
    col1, col2 = st.columns([3, 1])
    
    with col1:
        if st.button("🎨 색상 추천 받기", type="primary", use_container_width=True):
            if not selected_moods:
                st.warning("분위기를 최소 1개 이상 선택해주세요.")
            elif not current_api_key:
                st.warning("OpenAI API 키를 입력해주세요.")
            else:
                with st.spinner("색상을 추천받는 중..."):
                    try:
                        openai.api_key = current_api_key
                        client = openai.OpenAI(api_key=current_api_key)
                        
                        prompt = f"""
다음 분위기에 맞는 벽지 및 가구 색상 조합을 추천해주세요.
선택된 분위기: {', '.join(selected_moods)}

각 색상 조합에 대해:
1. 색상 이름
2. HEX 색상 코드 (예: #FF5733)
3. 사용 추천 위치 (벽지/가구/액세서리 등)

형식:
- 색상 1: [이름] (#HEX코드) - [위치]
- 색상 2: [이름] (#HEX코드) - [위치]
...

5-7개의 색상 조합을 추천해주세요.
"""
                        
                        response = client.chat.completions.create(
                            model="gpt-3.5-turbo",
                            messages=[
                                {"role": "system", "content": "당신은 인테리어 색상 전문가입니다."},
                                {"role": "user", "content": prompt}
                            ],
                            temperature=0.7,
                            max_tokens=500
                        )
                        
                        result = response.choices[0].message.content
                        st.session_state.recommended_colors = result
                        
                    except Exception as e:
                        st.error(f"API 호출 중 오류가 발생했습니다: {str(e)}")
    
    with col2:
        if st.button("🔄 다시 추천", use_container_width=True):
            if st.session_state.recommended_colors:
                st.session_state.recommended_colors = []
                st.rerun()
    
    # 추천 결과 표시
    if st.session_state.recommended_colors:
        st.markdown("---")
        st.subheader("✨ 추천된 색상 조합")
        
        render_colored_recommendations(st.session_state.recommended_colors)
        
        # HEX 코드 추출 및 색상 표시
        hex_pattern = r'#([A-Fa-f0-9]{6}|[A-Fa-f0-9]{3})'
        hex_codes = re.findall(hex_pattern, st.session_state.recommended_colors)
        
        if hex_codes:
            st.markdown("### 🎨 색상 미리보기")
            cols = st.columns(min(len(hex_codes), 7))
            
            for idx, hex_code in enumerate(hex_codes[:7]):
                with cols[idx]:
                    # 3자리 HEX를 6자리로 변환
                    if len(hex_code) == 3:
                        hex_code = ''.join([c*2 for c in hex_code])
                    full_hex = f"#{hex_code}"
                    
                    # 색상 박스 표시
                    st.markdown(
                        f'<div style="width:100%; height:100px; background-color:{full_hex}; border-radius:10px; border:2px solid #ddd;"></div>',
                        unsafe_allow_html=True
                    )
                    st.caption(f"**{full_hex}**")
        
        st.markdown("---")
def show_color_converter():
    """색상 번호 변환 페이지"""
    st.title("🔄 색상 번호 변환")
    
    if st.button("← 처음으로"):
        st.session_state.current_page = 'main'
        st.rerun()
    
    st.markdown("---")
    
    tab1, tab2 = st.tabs(["색상 번호 → 색상", "색상 → 색상 번호"])
    
    with tab1:
        st.subheader("HEX 색상 번호를 입력하세요")
        hex_input = st.text_input(
            "HEX 코드 (예: #FF5733 또는 FF5733)",
            placeholder="#FF5733"
        )
        
        if hex_input:
            # # 제거 및 대문자 변환
            hex_clean = hex_input.lstrip('#').upper()
            
            if len(hex_clean) == 6 and all(c in '0123456789ABCDEF' for c in hex_clean):
                full_hex = f"#{hex_clean}"
                rgb = hex_to_rgb(full_hex)
                
                col1, col2 = st.columns([1, 2])
                with col1:
                    st.markdown(
                        f'<div style="width:100%; height:200px; background-color:{full_hex}; border-radius:10px; border:2px solid #ddd;"></div>',
                        unsafe_allow_html=True
                    )
                
                with col2:
                    st.success(f"**HEX**: {full_hex}")
                    st.info(f"**RGB**: ({rgb[0]}, {rgb[1]}, {rgb[2]})")
            else:
                st.error("올바른 HEX 색상 코드를 입력해주세요. (예: #FF5733)")
    
    with tab2:
        st.subheader("컬러 휠에서 색상을 선택하세요")
        color_picker = st.color_picker("색상 선택", "#FF5733")
        
        if color_picker:
            rgb = hex_to_rgb(color_picker)
            
            col1, col2 = st.columns([1, 2])
            with col1:
                st.markdown(
                    f'<div style="width:100%; height:200px; background-color:{color_picker}; border-radius:10px; border:2px solid #ddd;"></div>',
                    unsafe_allow_html=True
                )
            
            with col2:
                st.success(f"**HEX**: {color_picker}")
                st.info(f"**RGB**: ({rgb[0]}, {rgb[1]}, {rgb[2]})")
    
    st.markdown("---")
    

def show_color_palette():
    """색상표 페이지"""
    st.title("📋 색상표")
    
    if st.button("← 처음으로"):
        st.session_state.current_page = 'main'
        st.rerun()
    
    st.markdown("---")
    
    # 인기 색상 팔레트
    color_palettes = {
        "따뜻한 톤": ["#FF6B6B", "#FFA07A", "#FFD700", "#FF8C00", "#FF6347"],
        "시원한 톤": ["#4ECDC4", "#45B7D1", "#96CEB4", "#74B9FF", "#6C5CE7"],
        "자연 톤": ["#95A5A6", "#7F8C8D", "#27AE60", "#16A085", "#2ECC71"],
        "중성 톤": ["#ECF0F1", "#BDC3C7", "#95A5A6", "#7F8C8D", "#34495E"],
        "파스텔 톤": ["#FFB6C1", "#FFDAB9", "#E6E6FA", "#B0E0E6", "#F0E68C"],
        "딥 톤": ["#2C3E50", "#34495E", "#1A1A1A", "#4A4A4A", "#6C6C6C"]
    }
    
    for palette_name, colors in color_palettes.items():
        st.subheader(palette_name)
        cols = st.columns(len(colors))
        
        for idx, color in enumerate(colors):
            with cols[idx]:
                st.markdown(
                    f'<div style="width:100%; height:120px; background-color:{color}; border-radius:10px; border:2px solid #ddd;"></div>',
                    unsafe_allow_html=True
                )
                st.caption(f"**{color}**")
                rgb = hex_to_rgb(color)
                st.caption(f"RGB: {rgb[0]}, {rgb[1]}, {rgb[2]}")
        
        st.markdown("<br>", unsafe_allow_html=True)
    
    st.markdown("---")


# 메인 앱 실행
def main():
    """메인 앱 실행 함수"""
    current_page = st.session_state.current_page
    
    if current_page == 'main':
        show_main_page()
    elif current_page == 'color_recommendation':
        show_color_recommendation()
    elif current_page == 'color_converter':
        show_color_converter()
    elif current_page == 'color_palette':
        show_color_palette()
if __name__ == "__main__":
    main()

