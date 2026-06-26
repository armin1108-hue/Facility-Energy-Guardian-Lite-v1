import streamlit as st
import time
import os
import pandas as pd
from services.demo_agent import DemoAgent

# 1. Page Config
st.set_page_config(
    page_title="Service Agent Demo | Facility Energy Guardian",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 2. Theme & CSS Styling
IS_DARK = st.session_state.get("theme", "light") == "dark"
bg_color = "#09090b" if IS_DARK else "#ffffff"
bg_subtle = "#0c0c0f" if IS_DARK else "#f9fafb"
card_color = "#0c0c0f" if IS_DARK else "#ffffff"
border_color = "#1e1e24" if IS_DARK else "#e4e4e7"
text_color = "#fafafa" if IS_DARK else "#09090b"
text_muted = "#71717a"
text_dim = "#52525b" if IS_DARK else "#a1a1aa"

css_code = f"""
<style>
    html, body, [data-testid="stAppViewContainer"], [data-testid="stApp"], .main, .block-container, section[data-testid="stMain"] {{
        background-color: {bg_color} !important;
        color: {text_color} !important;
        font-family: 'DM Sans', -apple-system, sans-serif !important;
    }}
    .block-container {{
        padding: 2rem 2.5rem 3rem !important;
        max-width: 1360px !important;
    }}
    [data-testid="stSidebar"] {{
        background-color: {bg_subtle} !important;
        border-right: 1px solid {border_color} !important;
    }}
    
    /* Agent Message Bubble styling */
    .agent-bubble {{
        background: {bg_subtle};
        border-left: 4px solid #2563eb;
        padding: 1rem 1.25rem;
        border-radius: 4px 12px 12px 4px;
        margin-bottom: 1.2rem;
    }}
    .agent-header {{
        font-weight: 700;
        color: #2563eb;
        font-size: 0.85rem;
        margin-bottom: 0.3rem;
        text-transform: uppercase;
        display: flex;
        align-items: center;
        gap: 6px;
    }}
    .agent-text {{
        font-size: 0.9rem;
        color: {text_color};
        line-height: 1.45;
    }}
    
    /* Log Box */
    .log-box {{
        background: #18181b;
        color: #22c55e;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.78rem;
        padding: 1rem;
        border-radius: 8px;
        height: 250px;
        overflow-y: auto;
        border: 1px solid #27272a;
        margin-bottom: 1.5rem;
    }}
</style>
"""
st.markdown(css_code, unsafe_allow_html=True)

# 3. Header
st.title("🤖 Service Agent Demo Mode")
st.markdown("교육장 시연을 위해 샘플 데이터를 기반으로 전기요금 분석, 개선 우선순위, 태양광 시뮬레이션, 리스크 점검 및 1페이지 보고서 생성까지의 전체 프로세스를 자동으로 수행합니다.")

# 4. State Management
if "demo_running" not in st.session_state:
    st.session_state.demo_running = False
if "demo_logs" not in st.session_state:
    st.session_state.demo_logs = []
if "demo_step_results" not in st.session_state:
    st.session_state.demo_step_results = {}
if "demo_current_step" not in st.session_state:
    st.session_state.demo_current_step = 0
if "demo_completed" not in st.session_state:
    st.session_state.demo_completed = False

# 시연 인스턴스
agent = DemoAgent()

# 5. UI Elements
col_left, col_right = st.columns([5, 5])

with col_left:
    st.subheader("⚙️ 시연 제어 및 모니터링")
    
    # "자동 시연 시작" 버튼
    btn_label = "🎬 자동 시연 시작" if not st.session_state.demo_running else "⏳ 시연 진행 중..."
    start_btn = st.button(btn_label, disabled=st.session_state.demo_running, use_container_width=True)
    
    # 프로그레스 바
    progress_val = st.session_state.demo_current_step / len(agent.steps)
    progress_bar = st.progress(progress_val)
    
    # 에이전트 브리핑 말풍선
    st.markdown("##### 💬 Agent Briefing")
    briefing_container = st.empty()
    
    if st.session_state.demo_current_step > 0:
        current_step_info = agent.steps[st.session_state.demo_current_step - 1]
        briefing_container.markdown(f"""
        <div class="agent-bubble">
            <div class="agent-header">🤖 ENERGY GUARD SERVICE AGENT</div>
            <div class="agent-text">"{current_step_info['agent_msg']}"</div>
        </div>
        """, unsafe_allow_html=True)
    else:
        briefing_container.markdown(f"""
        <div class="agent-bubble">
            <div class="agent-header">🤖 ENERGY GUARD SERVICE AGENT</div>
            <div class="agent-text">"시작 버튼을 누르면 미래캠퍼스 샘플 데이터를 기반으로 지능형 진단 업무가 자동으로 개시됩니다."</div>
        </div>
        """, unsafe_allow_html=True)

    # 실행 로그 창
    st.markdown("##### 📜 Execution Logs")
    log_container = st.empty()
    
    def update_logs():
        log_html = "<div class='log-box'>"
        for l in st.session_state.demo_logs:
            log_html += f"&gt; {l}<br/>"
        log_html += "</div>"
        log_container.markdown(log_html, unsafe_allow_html=True)
        
    update_logs()

with col_right:
    st.subheader("📊 실시간 분석 결과물")
    results_container = st.empty()

    # 완료 시 다운로드 버튼 표시 구역
    download_container = st.empty()
    
    # 마지막 상태 렌더링
    if st.session_state.demo_completed:
        # 다운로드 버튼 노출
        docx_path = st.session_state.demo_step_results.get(7, {}).get("docx_path")
        xlsx_path = st.session_state.demo_step_results.get(7, {}).get("xlsx_path")
        
        if docx_path and os.path.exists(docx_path):
            with open(docx_path, "rb") as file:
                download_container.download_button(
                    label="📥 이사회 보고용 10페이지 종합 Word 보고서 다운로드",
                    data=file,
                    file_name="미래캠퍼스_에너지정밀종합진단보고서_10P.docx",
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    key="demo_down_docx"
                )
        
        # 우측 결과 패널에 종합 결과 표시
        step4_data = st.session_state.demo_step_results.get(4, {})
        step2_data = st.session_state.demo_step_results.get(2, {})
        
        if "table" in step4_data:
            results_container.markdown("##### 🏆 최종 분석 완성 요약")
            results_container.markdown(f"""
            - **진단 사업장:** 미래캠퍼스
            - **연간 총 전기요금:** {step2_data.get('total_amount', 0)/1000000:,.1f} 백만원
            - **우선순위 1순위 건물:** {step4_data['table'].iloc[0]['building_name'] if not step4_data['table'].empty else '-'}
            """)
            results_container.dataframe(step4_data['table'], use_container_width=True)
            results_container.info(step4_data['recommendation'])

# --- 시연 동작 로직 ---
if start_btn:
    st.session_state.demo_running = True
    st.session_state.demo_completed = False
    st.session_state.demo_logs = ["시연 에이전트 인스턴스 초기화 중..."]
    st.session_state.demo_step_results = {}
    st.session_state.demo_current_step = 0
    update_logs()
    
    context = {}
    
    # 7단계 루프
    for i, step_info in enumerate(agent.steps):
        step_num = step_info["step"]
        st.session_state.demo_current_step = step_num
        progress_bar.progress(step_num / len(agent.steps))
        
        # 에이전트 말풍선 변경
        briefing_container.markdown(f"""
        <div class="agent-bubble">
            <div class="agent-header">🤖 ENERGY GUARD SERVICE AGENT</div>
            <div class="agent-text">"{step_info['agent_msg']}"</div>
        </div>
        """, unsafe_allow_html=True)
        
        # 로그 추가
        st.session_state.demo_logs.append(f"[{step_num}/7] {step_info['name']} 시작...")
        update_logs()
        
        time.sleep(1.0) # 시연을 보는 사용자를 위해 적절한 딜레이 부여
        
        # 액션 실행
        res = step_info["action"](context)
        
        # 결과 저장
        st.session_state.demo_step_results[step_num] = res["data"]
        st.session_state.demo_logs.append(f"└ 성공: {res['log']}")
        update_logs()
        
        # 우측 판넬에 각 단계 결과물 실시간 노출
        if step_num == 1:
            results_container.markdown("##### 📂 수신 데이터 명세")
            results_container.markdown(f"""
            - **대상:** {res['data']['site_name']}
            - **건물 스펙 수:** {res['data']['building_count']}개동
            - **과거 요금 이력:** {res['data']['bill_count']}개월분
            """)
        elif step_num == 2:
            results_container.markdown("##### 🔌 전기요금 기본 통계 분석")
            results_container.markdown(f"""
            - **연간 사용량:** {res['data']['total_usage']:,.0f} kWh
            - **연간 요금:** {res['data']['total_amount']:,.0f} 원
            - **피크 요금월:** {res['data']['max_amount_month']} ({res['data']['max_amount']:,.0f} 원)
            """)
        elif step_num == 3:
            results_container.markdown("##### 💡 목표 절감률 시나리오 산출")
            df_scenarios = pd.DataFrame(res['data'])
            results_container.dataframe(df_scenarios, use_container_width=True)
        elif step_num == 4:
            results_container.markdown("##### 🏢 건물별 종합 순위 도출")
            results_container.dataframe(res['data']['table'], use_container_width=True)
            results_container.info(res['data']['recommendation'])
        elif step_num == 5:
            results_container.markdown("##### ☀️ 태양광 발전 시뮬레이션")
            results_container.markdown(f"""
            - **가용 유효면적:** {res['data']['available_area'] * res['data']['effective_area_ratio']:,.0f} ㎡
            - **설치 예상 용량:** {res['data']['expected_capacity_kw']:,.1f} kW
            - **연간 예상 발전량:** {res['data']['annual_generation_kwh']:,.0f} kWh
            - **연간 기대 혜택:** {res['data']['expected_annual_benefit']:,.0f} 원
            """)
        elif step_num == 6:
            results_container.markdown("##### ⚠️ 성과 검증 및 위험 예방 진단")
            results_container.dataframe(res['data']['table'], use_container_width=True)
            results_container.code(res['data']['summary'], language="markdown")
        elif step_num == 7:
            results_container.markdown("##### 📝 의결 보고서 최종 산출")
            results_container.success("이사회/교육청 보고용 10페이지 정밀 종합 워드 보고서 및 엑셀 데이터 파일 생성에 성공하였습니다.")
            
        time.sleep(1.0)
        
    st.session_state.demo_running = False
    st.session_state.demo_completed = True
    st.session_state.demo_logs.append("=== 서비스 에이전트 자동화 시연 완료 ===")
    update_logs()
    
    # 전역 세션 사업장 ID를 데모로 로드된 사업장 ID로 갱신하여 대시보드 연동
    if "site_id" in context:
        st.session_state.selected_site_id = context["site_id"]
        
    st.rerun()
