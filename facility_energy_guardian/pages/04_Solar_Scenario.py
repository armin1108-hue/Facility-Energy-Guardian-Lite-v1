import streamlit as st
import database
import services.solar_calculator as sc

# 1. Page Config
st.set_page_config(
    page_title="Solar Scenario | Facility Energy Guardian",
    page_icon="☀️",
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
</style>
"""
st.markdown(css_code, unsafe_allow_html=True)

# 3. Header
st.title("☀️ Solar Scenario")
st.markdown("유휴 옥상 및 부지 면적 정보를 활용하여 태양광 신재생에너지 설비 도입 시 예상되는 설치 용량, 발전량 및 기대 편익을 시뮬레이션합니다.")

# 전역 선택된 사업장 ID
site_id = st.session_state.get("selected_site_id")

if not site_id:
    st.warning("선택된 사업장이 없습니다. 상단 또는 사이드바에서 사업장을 먼저 생성/선택해 주세요.")
else:
    conn = database.get_connection()
    site = conn.execute("SELECT * FROM Site WHERE id = ?", (site_id,)).fetchone()
    conn.close()
    
    st.subheader(f"🏢 대상 사업장: {site['site_name']} ({site['site_type']})")
    
    # 기존 시나리오 불러오기
    existing_scenario = sc.get_solar_scenario(site_id)
    
    # 기본값 정의
    default_name = "기본 태양광 검토"
    default_available_area = 2000.0
    default_effective_ratio = 0.70
    default_area_per_kw = 7.0
    default_daily_hours = 3.5
    default_annual_benefit = 40000000.0
    default_note = "구조 보강 가능성 및 일조권 차해 여부 사전 확인 필요."
    
    if existing_scenario:
        default_name = existing_scenario.get("scenario_name", default_name)
        default_available_area = float(existing_scenario.get("available_area", default_available_area))
        default_effective_ratio = float(existing_scenario.get("effective_area_ratio", default_effective_ratio))
        default_area_per_kw = float(existing_scenario.get("area_per_kw", default_area_per_kw))
        default_daily_hours = float(existing_scenario.get("daily_generation_hours", default_daily_hours))
        default_annual_benefit = float(existing_scenario.get("expected_annual_benefit", default_annual_benefit))
        default_note = existing_scenario.get("facility_burden_note", default_note)
        
    st.markdown("---")
    st.write("##### 🛠️ 태양광 설비 조건 시뮬레이터")
    
    # 폼 생성
    with st.form("solar_simulator_form"):
        sc_name = st.text_input("시나리오 명칭", value=default_name)
        
        col1, col2 = st.columns(2)
        with col1:
            avail_area = st.number_input("가용 총 면적 (㎡)", min_value=0.0, value=default_available_area, step=100.0, help="건물 옥상, 지붕, 지상 주차장 등 태양광 패널 배치 가능한 총 부지 면적")
            eff_ratio = st.slider("유효 면적 비율", min_value=0.0, max_value=1.0, value=default_effective_ratio, step=0.05, help="구조물 간격, 음영 회피 공간 등을 제외하고 실제 패널이 놓이는 가치가 높은 면적 비율")
            area_per_kw = st.number_input("1 kW당 필요 면적 (㎡/kW)", min_value=1.0, value=default_area_per_kw, step=0.5, help="사용하는 태양광 모듈 효율에 따라 1kW 설비 설치에 필요한 바닥 면적(보통 7~10㎡)")
            
        with col2:
            daily_hours = st.number_input("1일 평균 발전 시간 (시간)", min_value=0.0, max_value=24.0, value=default_daily_hours, step=0.1, help="한국 평균 1일 태양광 누적 발전 시간 (약 3.2~3.6시간)")
            annual_benefit = st.number_input("예상 연간 혜택 또는 임대수익 (원/년)", min_value=0.0, value=default_annual_benefit, step=1000000.0, help="한전 전력판매단가(SMP+REC) 또는 ESCO 임대수익 단가를 기준으로 한 연간 기대 매출액")
            burden_note = st.text_area("시설 실제 부담 특이사항", value=default_note, placeholder="예: 체육관 지붕 누수 위험으로 방수 공사 동시 설계 요망, 본관 하중 재점검 요망")
            
        calc_btn = st.form_submit_button("📊 시나리오 분석 및 데이터베이스 저장")
        
        # 실시간 연산 적용
        calcs = sc.calculate_solar_capacity(avail_area, eff_ratio, area_per_kw, daily_hours)
        
        if calc_btn:
            sc.save_solar_scenario(
                site_id=site_id,
                scenario_name=sc_name,
                available_area=avail_area,
                effective_area_ratio=eff_ratio,
                area_per_kw=area_per_kw,
                daily_generation_hours=daily_hours,
                expected_capacity_kw=calcs['expected_capacity_kw'],
                annual_generation_kwh=calcs['annual_generation_kwh'],
                expected_annual_benefit=annual_benefit,
                facility_burden_note=burden_note
            )
            st.success("🎉 태양광 도입 시나리오 계산 결과가 정상적으로 DB에 저장되었습니다.")
            st.rerun()

    # --- 계산된 결과 요약 카드 출력 ---
    st.markdown("---")
    st.write("##### 💡 분석 예측 요약")
    
    col_res1, col_res2, col_res3 = st.columns(3)
    with col_res1:
        st.metric(
            label="예상 설치 용량", 
            value=f"{calcs['expected_capacity_kw']:,.1f} kW", 
            help="가용 유효면적 대비 최종 설치 가능한 전력 설비 정격 용량"
        )
    with col_res2:
        st.metric(
            label="연간 예상 발전량", 
            value=f"{calcs['annual_generation_kwh']:,.0f} kWh", 
            help="1일 발전시간 * 365일 연산 결과로 도출된 연간 누적 생산 에너지"
        )
    with col_res3:
        st.metric(
            label="연간 예상 수익 / 비용절감액", 
            value=f"{annual_benefit:,.0f} 원", 
            help="자가 소비에 따른 한전 요금 절감액 또는 임대 수익 금액"
        )
        
    st.info(f"📋 **시설 담당자 실제 검토 및 특이사항:** \n\n {burden_note}")
