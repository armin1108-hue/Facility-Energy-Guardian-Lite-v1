import streamlit as st
import os
import database

# 1. Page Configuration (이 호출이 반드시 가장 먼저 수행되어야 함)
st.set_page_config(
    page_title="Facility Energy Guardian Lite",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# 2. Database 및 기본 샘플 데이터 초기화
database.init_db()
if "db_initialized" not in st.session_state:
    # 기본적으로 미래캠퍼스 샘플 데이터를 로드하여 사용자 편의를 도모함
    site_id = database.load_sample_data()
    st.session_state.selected_site_id = site_id
    st.session_state.db_initialized = True

# 3. Theme Toggle Pattern
if "theme" not in st.session_state:
    st.session_state.theme = "light"

def toggle_theme():
    st.session_state.theme = "dark" if st.session_state.theme == "light" else "light"

IS_DARK = st.session_state.theme == "dark"

# 4. Premium CSS Design System 주입
# Dark/Light 모드 대응 가능한 CSS 변수 정의
bg_color = "#09090b" if IS_DARK else "#ffffff"
bg_subtle = "#0c0c0f" if IS_DARK else "#f9fafb"
card_color = "#0c0c0f" if IS_DARK else "#ffffff"
card_hover = "#131316" if IS_DARK else "#f4f4f5"
border_color = "#1e1e24" if IS_DARK else "#e4e4e7"
border_subtle = "#16161a" if IS_DARK else "#f0f0f2"
text_color = "#fafafa" if IS_DARK else "#09090b"
text_muted = "#71717a"
text_dim = "#52525b" if IS_DARK else "#a1a1aa"
shadow_style = "none" if IS_DARK else "0 1px 3px rgba(0,0,0,0.04), 0 1px 2px rgba(0,0,0,0.03)"

green_color = "#22c55e" if IS_DARK else "#16a34a"
green_bg = "rgba(34,197,94,0.12)" if IS_DARK else "rgba(22,163,74,0.08)"
red_color = "#ef4444" if IS_DARK else "#dc2626"
red_bg = "rgba(239,68,68,0.12)" if IS_DARK else "rgba(220,38,38,0.08)"
amber_color = "#f59e0b" if IS_DARK else "#d97706"
amber_bg = "rgba(245,158,11,0.12)" if IS_DARK else "rgba(217,119,6,0.08)"

css_code = f"""
<style>
    :root {{
        --bg: {bg_color};
        --bg-subtle: {bg_subtle};
        --card: {card_color};
        --card-hover: {card_hover};
        --border: {border_color};
        --border-subtle: {border_subtle};
        --text: {text_color};
        --text-muted: {text_muted};
        --text-dim: {text_dim};
        --accent: #2563eb;
        --accent-muted: #1d4ed8;
        --green: {green_color};
        --green-muted: {green_bg};
        --red: {red_color};
        --red-muted: {red_bg};
        --amber: {amber_color};
        --amber-muted: {amber_bg};
        --shadow: {shadow_style};
        --radius: 12px;
    }}
    
    /* Global App Styling */
    html, body, [data-testid="stAppViewContainer"], [data-testid="stApp"], .main, .block-container, section[data-testid="stMain"] {{
        background-color: var(--bg) !important;
        color: var(--text) !important;
        font-family: 'DM Sans', -apple-system, sans-serif !important;
    }}
    .block-container {{
        padding: 2rem 2.5rem 3rem !important;
        max-width: 1360px !important;
    }}
    
    /* Sidebar styling */
    [data-testid="stSidebar"] {{
        background-color: var(--bg-subtle) !important;
        border-right: 1px solid var(--border) !important;
    }}
    
    /* Typography */
    h1, h2, h3, h4, h5, h6 {{
        color: var(--text) !important;
        font-weight: 700 !important;
        letter-spacing: -0.02em !important;
    }}
    
    /* Metric Card (KPI) */
    .metric-card {{
        background: var(--card);
        border: 1px solid var(--border);
        border-radius: var(--radius);
        padding: 1.25rem 1.4rem;
        box-shadow: var(--shadow);
        transition: transform 0.2s ease, border-color 0.2s ease;
        margin-bottom: 1rem;
    }}
    .metric-card:hover {{
        border-color: var(--accent);
        transform: translateY(-2px);
    }}
    .metric-label {{
        font-size: 0.78rem;
        color: var(--text-muted);
        font-weight: 500;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }}
    .metric-value {{
        font-size: 1.85rem;
        font-weight: 700;
        color: var(--text);
        letter-spacing: -0.03em;
        margin-top: 0.2rem;
    }}
    .metric-delta {{
        font-size: 0.75rem;
        font-weight: 500;
        margin-top: 0.4rem;
        padding: 2px 8px;
        border-radius: 6px;
        display: inline-flex;
        align-items: center;
        gap: 3px;
    }}
    .delta-up {{ color: var(--green); background: var(--green-muted); }}
    .delta-down {{ color: var(--red); background: var(--red-muted); }}
    .delta-warn {{ color: var(--amber); background: var(--amber-muted); }}
    
    /* Chart Container */
    .chart-wrap {{
        background: var(--card);
        border: 1px solid var(--border);
        border-radius: var(--radius);
        padding: 1.5rem 1.5rem 1rem;
        box-shadow: var(--shadow);
        margin-bottom: 1.5rem;
    }}
    .chart-title {{
        font-size: 0.95rem;
        font-weight: 600;
        color: var(--text);
        margin-bottom: 0.1rem;
    }}
    .chart-subtitle {{
        font-size: 0.75rem;
        color: var(--text-dim);
        margin-bottom: 1.2rem;
    }}
    
    /* Data Table (HTML) */
    .data-table-container {{
        background: var(--card);
        border: 1px solid var(--border);
        border-radius: var(--radius);
        overflow: hidden;
        margin-bottom: 1.5rem;
        box-shadow: var(--shadow);
    }}
    .data-table {{
        width: 100%;
        border-collapse: separate;
        border-spacing: 0;
        font-size: 0.825rem;
    }}
    .data-table th {{
        text-align: left;
        padding: 0.8rem 1rem;
        color: var(--text-muted);
        font-weight: 600;
        font-size: 0.75rem;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        background: var(--bg-subtle);
        border-bottom: 1px solid var(--border);
    }}
    .data-table td {{
        padding: 0.8rem 1rem;
        color: var(--text);
        border-bottom: 1px solid var(--border-subtle);
        vertical-align: middle;
    }}
    .data-table tr:last-child td {{
        border-bottom: none;
    }}
    .data-table tr:hover td {{
        background: var(--card-hover);
    }}
    
    /* Status Badges */
    .badge {{
        display: inline-block;
        padding: 3px 9px;
        border-radius: 6px;
        font-size: 0.72rem;
        font-weight: 600;
        text-align: center;
    }}
    .badge-green {{ color: var(--green); background: var(--green-muted); }}
    .badge-red {{ color: var(--red); background: var(--red-muted); }}
    .badge-amber {{ color: var(--amber); background: var(--amber-muted); }}
    .badge-blue {{ color: var(--accent); background: rgba(37,99,235,0.1); }}
    
    /* Brand Header */
    .brand-container {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        border-bottom: 1px solid var(--border);
        padding-bottom: 1rem;
        margin-bottom: 1.5rem;
    }}
    .brand-logo-title {{
        display: flex;
        align-items: center;
        gap: 10px;
    }}
    .brand-name {{
        font-size: 1.35rem;
        font-weight: 800;
        color: var(--text);
        letter-spacing: -0.03em;
    }}
    .brand-tag {{
        background: var(--accent);
        color: white;
        font-size: 0.65rem;
        font-weight: 700;
        padding: 2px 6px;
        border-radius: 4px;
        text-transform: uppercase;
        margin-left: 5px;
    }}
    
    /* Grid Gap styling */
    [data-testid="stHorizontalBlock"] {{ gap: 1.25rem !important; }}
</style>
"""
st.markdown(css_code, unsafe_allow_html=True)

# 5. Header Area
head_left, head_right = st.columns([8, 2])
with head_left:
    st.markdown("""
    <div class="brand-container">
        <div class="brand-logo-title">
            <span style="font-size: 1.85rem;">🛡️</span>
            <div>
                <span class="brand-name">Facility Energy Guardian</span>
                <span class="brand-tag">Lite MVP</span>
                <div style="font-size: 0.75rem; color: var(--text-muted); margin-top: 1px;">
                    시설 에너지 요금 정밀 진단 및 의사결정 보고 체계
                </div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)
with head_right:
    theme_label = "☀️ Light Mode" if IS_DARK else "🌙 Dark Mode"
    st.button(theme_label, on_click=toggle_theme, use_container_width=True)

# 6. Welcome Body Content
st.markdown("""
### ⚡ 환영합니다! Facility Energy Guardian Lite v1

본 플랫폼은 학교, 공장, 병원, 물류센터 등 다양한 시설의 **전기요금 데이터**와 **건물 인프라 특성**을 기반으로, 
비용 절감 가능성과 신재생에너지(태양광) 도입 타당성을 도출하고, 이사회/교육청 보고를 위한 1페이지 요약 문서를 자동으로 생성합니다.

---
#### 📋 핵심 기능 둘러보기
왼쪽 사이드바 메뉴를 통해 단계별 분석을 직접 수행하실 수 있습니다:

1. **📊 Dashboard**: 등록된 시설의 전체 전기요금 통계 및 리스크 요약 현황을 모니터링합니다.
2. **🔌 Energy Bill Input**: 최근 12개월간의 전기요금 데이터를 수기 입력하거나 엑셀 템플릿 파일로 일괄 업로드합니다.
3. **🏢 Building Priority Analyzer**: 시설 내 건물별 연면적, 전기비중, 시설부담도 등을 종합하여 개선 우선순위 TOP 3를 산출합니다.
4. **☀️ Solar Scenario**: 가용 옥상/주차장 면적 대비 태양광 발전 용량 및 경제적 가치를 즉시 예측합니다.
5. **⚠️ Risk & Verification**: 실제 절감 미달 리스크를 검증하고, 계약 전 필수 점검 사항과 최적의 성과검증(M&V) 주기를 수립합니다.
6. **📝 One Page Report Generator**: 분석 결과를 요약하여 보고서 화면을 미리보고, **Word(DOCX)** 및 **Excel(XLSX)** 파일로 다운로드합니다.
7. **🤖 Service Agent Demo**: 샘플 데이터를 바탕으로 전체 분석 흐름을 자동으로 실행하며 단계별 결과를 확인하는 **교육 시연용 에이전트 데모**입니다.

---
""")

# 가이드용 시연 팁 카드
st.info("""
💡 **시연 팁**: 교육장이나 대표 보고 시 5분 내 빠른 시연이 필요하다면, 
사이드바의 **[07 Service Agent Demo]** 메뉴로 이동하여 **'자동 시연 시작'** 버튼을 클릭하세요. 
모든 데이터가 자동으로 흐르며 최종 분석 보고서까지 완성되는 가상 에이전트 시뮬레이션이 제공됩니다.
""")

# 7. Sidebar 사업장 전역 선택 관리
st.sidebar.markdown("### 🏢 전역 사업장 선택")
conn = database.get_connection()
sites = conn.execute("SELECT id, site_name, site_type FROM Site").fetchall()
conn.close()

if sites:
    site_options = {s['id']: f"{s['site_name']} ({s['site_type']})" for s in sites}
    
    # 세션 상태 초기값 연동
    if "selected_site_id" not in st.session_state:
        st.session_state.selected_site_id = list(site_options.keys())[0]
        
    selected_site_idx = list(site_options.keys()).index(st.session_state.selected_site_id) if st.session_state.selected_site_id in site_options else 0
    
    selected_id = st.sidebar.selectbox(
        "대상 사업장", 
        options=list(site_options.keys()), 
        format_func=lambda x: site_options[x],
        index=selected_site_idx,
        key="global_site_select"
    )
    st.session_state.selected_site_id = selected_id
else:
    st.sidebar.warning("등록된 사업장이 없습니다. 에이전트 데모를 실행하거나 신규 사업장을 등록해 주세요.")

st.sidebar.markdown("---")
st.sidebar.markdown(f"🎨 **현재 테마:** `{'Dark' if IS_DARK else 'Light'}`")
st.sidebar.markdown("📅 **시스템 시간:** `2026-06-27`")
