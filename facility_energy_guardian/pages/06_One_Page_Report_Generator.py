import streamlit as st
import os
import datetime
import database
import services.energy_analysis as ea
import services.priority_analyzer as pa
import services.solar_calculator as sc
import services.risk_verification as rv
import services.report_generator as rg

# 1. Page Config
st.set_page_config(
    page_title="Report Generator | Facility Energy Guardian",
    page_icon="📝",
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
    
    /* Document Sheet style for Cover Preview */
    .doc-page-cover {{
        background: #ffffff;
        color: #09090b;
        border: 2px solid #e4e4e7;
        border-radius: 12px;
        padding: 3rem;
        box-shadow: 0 4px 12px rgba(0,0,0,0.05);
        max-width: 700px;
        margin: 0 auto 2rem;
        text-align: center;
    }}
</style>
"""
st.markdown(css_code, unsafe_allow_html=True)

# 3. Header
st.title("📝 10-Page Board Report Generator")
st.markdown("건물시설관리자가 최고의사결정자(이사회, 대표, 교육청 등)에게 보고하기 위한 정밀 10페이지 종합 의사결정용 워드 보고서를 빌드하고 다운로드합니다.")

# 전역 선택된 사업장 ID
site_id = st.session_state.get("selected_site_id")

if not site_id:
    st.warning("선택된 사업장이 없습니다. 상단 또는 사이드바에서 사업장을 먼저 생성/선택해 주세요.")
else:
    conn = database.get_connection()
    site = conn.execute("SELECT * FROM Site WHERE id = ?", (site_id,)).fetchone()
    conn.close()
    
    st.subheader(f"🏢 대상 사업장: {site['site_name']} ({site['site_type']})")
    
    # 데이터 조회
    energy_summary = ea.analyze_energy_bill(site_id)
    scenarios = ea.calculate_saving_scenarios(site_id)
    buildings_scored, rec_text = pa.rank_building_priority(site_id)
    solar_info = sc.get_solar_scenario(site_id)
    risks = rv.get_risk_verifications(site_id)
    
    # 4. 파일 생성 및 저장 폴더 준비
    report_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "reports")
    os.makedirs(report_dir, exist_ok=True)
    
    docx_path = os.path.join(report_dir, f"Energy_Guardian_Report_{site_id}.docx")
    xlsx_path = os.path.join(report_dir, f"Energy_Guardian_Report_{site_id}.xlsx")
    
    st.markdown("##### 📁 산출물 보고서 파일 빌드")
    c_btn1, c_btn2 = st.columns(2)
    with c_btn1:
        if st.button("🚀 10페이지 종합 의사결정 보고서 빌드 개시", use_container_width=True):
            with st.spinner("최고의사결정자를 위한 10페이지 전문가용 종합 진단서를 렌더링하고 있습니다..."):
                rg.generate_docx_report(site_id, docx_path)
                rg.generate_xlsx_report(site_id, xlsx_path)
                st.success("🎉 10페이지 정밀 종합 보고서 파일 빌드에 성공하였습니다!")
                st.rerun()
                
    # 다운로드 제공
    c_down1, c_down2 = st.columns(2)
    with c_down1:
        if os.path.exists(docx_path):
            with open(docx_path, "rb") as file:
                st.download_button(
                    label="📥 최고의사결정자 대면용 10페이지 Word 보고서 다운로드 (DOCX)",
                    data=file,
                    file_name=f"{site['site_name']}_에너지정밀종합진단보고서_10P.docx",
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    use_container_width=True
                )
        else:
            st.button("📥 (빌드 대기 중) Word 보고서", disabled=True, use_container_width=True)
            
    with c_down2:
        if os.path.exists(xlsx_path):
            with open(xlsx_path, "rb") as file:
                st.download_button(
                    label="📥 백업 데이터 엑셀 파일 다운로드 (XLSX)",
                    data=file,
                    file_name=f"{site['site_name']}_에너지진단데이터백업.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True
                )
        else:
            st.button("📥 (빌드 대기 중) 데이터 백업 엑셀", disabled=True, use_container_width=True)

    # 5. 10페이지 종합 미리보기 (목차 및 아웃라인)
    st.markdown("---")
    st.write("##### 📄 10페이지 종합 보고서 아웃라인 & 핵심 데이터 미리보기")
    
    # 표지 임시 렌더링
    st.markdown(f"""
    <div class="doc-page-cover">
        <h1 style="color: #1e3a8a; font-size: 1.85rem; margin-top: 1rem;">에너지 비용 분석 및 효율화 정밀 진단 종합 보고서</h1>
        <p style="color: #6b7280; font-size: 0.9rem; margin-bottom: 3rem;">시설 전력 사용 패턴 분석 및 신재생에너지(태양광) 도입 타당성 검토</p>
        <div style="text-align: left; max-width: 400px; margin: 0 auto; border-top: 1px solid #e4e4e7; padding-top: 1rem; font-size: 0.825rem; color: #374151;">
            • <b>제 출 처 :</b> {site['report_target']}<br/>
            • <b>진단 대상 :</b> {site['site_name']}<br/>
            • <b>제 출 자 :</b> 건물시설관리팀장 {site['manager_name']}<br/>
            • <b>제출 일자 :</b> {datetime.date.today().strftime('%Y년 %m월 %d일')}
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # 각 페이지 탭 아코디언 제공
    st.markdown("##### 🔍 페이지별 수록 내용 요약 확인")
    
    with st.expander("📄 [Page 2] Executive Summary (요약 및 목차)"):
        st.write("최고의사결정자를 위한 한 눈에 보는 요약 내용과 본서의 8개 장 목차가 제공됩니다.")
        st.info(f"• **연간 전기요금**: {energy_summary['total_amount']/1000000:,.1f} 백만원 발생\n"
                f"• **10% 타겟 달성 시**: 연간 약 {next((s['annual_saving'] for s in scenarios if s['rate_percent'] == 10), 0)/10000:,.0f} 만원 절감 (5년 누적 {next((s['five_year_saving'] for s in scenarios if s['rate_percent'] == 10), 0)/1000000:,.1f} 백만원 편익)")
        
    with st.expander("📄 [Page 3] 1장. 시설 개요 및 관리 범위"):
        st.write("사업장의 기초 하드웨어 사양 및 전력 공급망 계통 범위에 대해 정의합니다.")
        st.write(f"- 유형: {site['site_type']}  |  주소: {site['address']}")
        st.write(f"- 총 등록된 개별 건물 수: {len(buildings_scored)}개동")
        
    with st.expander("📄 [Page 4] 2장. 전력 요금 및 사용량 현황 분석"):
        st.write("12개월 전력 청구 데이터와 여름/겨울 피크 원인 등 월별 요금 패턴을 분석합니다.")
        st.write(f"- 연간 누적 사용량: {energy_summary['total_usage']:,.0f} kWh")
        st.write(f"- 최대 피크월: {energy_summary['max_demand_month']} ({energy_summary['max_demand']:,.1f} kW 기록)")
        
    with st.expander("📄 [Page 5] 3장. 에너지 비용 절감 시나리오 및 경제성 평가"):
        st.write("목표 절감률(5%~20%) 구간에 맞춰 ESCO 사업 추진 시 발생하는 5개년 누적 재무 성과표가 수록됩니다.")
        st.dataframe(pd.DataFrame(scenarios), use_container_width=True)
        
    with st.expander("📄 [Page 6] 4장. 건물별 효율 개선 우선순위 스코어링"):
        st.write("가중치 공식(전기비중 40 / 태양광 25 / 시설부담 20 / 자료수준 15)을 적용해 도출된 건물별 종합 평가표입니다.")
        if not buildings_scored.empty:
            st.dataframe(buildings_scored[['rank', 'building_name', 'use_type', 'total_score']], use_container_width=True)
            
    with st.expander("📄 [Page 7] 5장. 우선순위 TOP 3 건물 상세 분석"):
        st.write("종합 스코어가 가장 높은 상위 3개 건물에 대해 기술적인 시공 타당성 및 소견을 보고합니다.")
        st.info(rec_text)
        
    with st.expander("📄 [Page 8] 6장. 신재생에너지(태양광) 도입 타당성 모의"):
        st.write("유휴 옥상 공간 가용면적을 기준으로 한 예상 설치 용량(kW) 및 경제적 가치 요약입니다.")
        if solar_info:
            st.write(f"• **예상 용량**: {solar_info['expected_capacity_kw']:,.1f} kW  |  **연간 발전량**: {solar_info['annual_generation_kwh']:,.0f} kWh")
            st.write(f"• **연간 혜택**: {solar_info['expected_annual_benefit']/10000:,.0f} 만원/년")
            st.warning(f"• **안전 검토 메모**: {solar_info['facility_burden_note']}")
            
    with st.expander("📄 [Page 9] 7장. 에너지 효율화 사업(ESCO) 도입 리스크 진단"):
        st.write("절감액 미달, 성과 측정 시비, O&M 관리 한계 등 5대 리스크와 이에 매핑된 대응 조치입니다.")
        if not risks.empty:
            st.dataframe(risks[['risk_type', 'risk_level', 'verification_note']], use_container_width=True)
            
    with st.expander("📄 [Page 10] 8장. 성과 검증(M&V) 설계 및 후속 로드맵"):
        st.write("사업 이후 전력 요금 비교 검증(M&V) 주기 제안과 향후 결재 단계 마일스톤 일정이 기술됩니다.")
        st.write("- **제안 검증 주기**: 월간/분기 보고 연동")
        st.write("- **마일스톤**: D-Day 보고서 승인 ➡️ D+30 ESCO 입찰 ➡️ D+75 시공 ➡️ D+90 검증 운영 개시")
