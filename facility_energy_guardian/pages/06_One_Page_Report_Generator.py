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
    
    /* Report Preview Container */
    .report-preview-container {{
        background: #ffffff;
        color: #09090b;
        border: 2px solid #e4e4e7;
        border-radius: 12px;
        padding: 2.5rem;
        font-size: 0.85rem;
        box-shadow: 0 4px 12px rgba(0,0,0,0.05);
        max-width: 900px;
        margin: 0 auto;
    }}
    
    .report-title {{
        font-size: 1.5rem;
        font-weight: 800;
        text-align: center;
        color: #09090b;
        margin-bottom: 0.5rem;
    }}
    .report-meta {{
        font-size: 0.8rem;
        text-align: right;
        color: #71717a;
        margin-bottom: 1.5rem;
        border-bottom: 2px solid #09090b;
        padding-bottom: 0.5rem;
    }}
    
    .report-section {{
        margin-bottom: 1.25rem;
    }}
    .report-section-title {{
        font-size: 1.05rem;
        font-weight: 700;
        color: #2563eb;
        border-bottom: 1px solid #e4e4e7;
        padding-bottom: 0.25rem;
        margin-bottom: 0.6rem;
    }}
    
    .report-grid {{
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 1.5rem;
        margin-bottom: 1rem;
    }}
    
    /* Table for Preview */
    .r-table {{
        width: 100%;
        border-collapse: collapse;
        margin-top: 0.5rem;
        font-size: 0.8rem;
    }}
    .r-table th {{
        background: #f4f4f5;
        font-weight: 700;
        border: 1px solid #e4e4e7;
        padding: 0.4rem;
        text-align: center;
    }}
    .r-table td {{
        border: 1px solid #e4e4e7;
        padding: 0.4rem;
        text-align: center;
    }}
</style>
"""
st.markdown(css_code, unsafe_allow_html=True)

# 3. Header
st.title("📝 One Page Report Generator")
st.markdown("수집된 청구 데이터, 에너지 개선 우선순위, 태양광 검토 시나리오 및 위험 요인을 바탕으로 이사회/교육청 의결 보고용 1페이지 요약 리포트를 다운로드합니다.")

# 전역 선택된 사업장 ID
site_id = st.session_state.get("selected_site_id")

if not site_id:
    st.warning("선택된 사업장이 없습니다. 상단 또는 사이드바에서 사업장을 먼저 생성/선택해 주세요.")
else:
    # 1. DB에서 사업장 정보 조회
    conn = database.get_connection()
    site = conn.execute("SELECT * FROM Site WHERE id = ?", (site_id,)).fetchone()
    conn.close()
    
    st.subheader(f"🏢 대상 사업장: {site['site_name']} ({site['site_type']})")
    
    # 2. 관련 데이터 조회
    energy_summary = ea.analyze_energy_bill(site_id)
    scenarios = ea.calculate_saving_scenarios(site_id)
    buildings_scored, rec_text = pa.rank_building_priority(site_id)
    solar_info = sc.get_solar_scenario(site_id)
    risks = rv.get_risk_verifications(site_id)
    
    # 데이터 유무에 따른 가이드
    if energy_summary['total_amount'] == 0 or buildings_scored.empty:
        st.warning("⚠️ 현재 전기요금 데이터 혹은 건물 데이터가 충분하지 않습니다. 대시보드나 각 입력 페이지에서 기초 정보를 기입해 주세요.")
    
    # 3. 보고서 생성 폴더 준비
    report_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "reports")
    os.makedirs(report_dir, exist_ok=True)
    
    docx_filename = f"Energy_Guardian_Report_{site_id}.docx"
    xlsx_filename = f"Energy_Guardian_Report_{site_id}.xlsx"
    
    docx_path = os.path.join(report_dir, docx_filename)
    xlsx_path = os.path.join(report_dir, xlsx_filename)
    
    # 4. 파일 생성 트리거 버튼
    st.markdown("##### 📁 산출물 다운로드 파일 빌드")
    c_btn1, c_btn2 = st.columns(2)
    with c_btn1:
        if st.button("🚀 Word / Excel 보고서 즉시 빌드 및 생성", use_container_width=True):
            with st.spinner("전문가용 요약 보고서를 렌더링 중입니다..."):
                rg.generate_docx_report(site_id, docx_path)
                rg.generate_xlsx_report(site_id, xlsx_path)
                st.success("🎉 보고서 빌드 완료! 아래 다운로드 링크가 활성화되었습니다.")
                
    # 다운로드 제공
    c_down1, c_down2 = st.columns(2)
    with c_down1:
        if os.path.exists(docx_path):
            with open(docx_path, "rb") as file:
                st.download_button(
                    label="📥 1페이지 Word 요약서 다운로드 (DOCX)",
                    data=file,
                    file_name=f"{site['site_name']}_에너지관리요약서.docx",
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    use_container_width=True
                )
        else:
            st.button("📥 (빌드 전) Word 다운로드 대기 중", disabled=True, use_container_width=True)
            
    with c_down2:
        if os.path.exists(xlsx_path):
            with open(xlsx_path, "rb") as file:
                st.download_button(
                    label="📥 종합 진단 데이터 엑셀 다운로드 (XLSX)",
                    data=file,
                    file_name=f"{site['site_name']}_에너지종합진단.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True
                )
        else:
            st.button("📥 (빌드 전) Excel 다운로드 대기 중", disabled=True, use_container_width=True)

    # 5. 화면 미리보기 제공
    st.markdown("---")
    st.write("##### 📄 이사회 및 의사결정권자 대면 보고서 미리보기 (A4 레이아웃 기준)")
    
    # 10% 절감 시나리오 데이터 확보
    saving_10 = next((s for s in scenarios if s['rate_percent'] == 10), {"monthly_saving": 0, "annual_saving": 0, "five_year_saving": 0})
    
    # 옥상/태양광 정보
    solar_cap = solar_info['expected_capacity_kw'] if solar_info else 0
    solar_gen = solar_info['annual_generation_kwh'] if solar_info else 0
    solar_benefit = solar_info['expected_annual_benefit'] if solar_info else 0
    solar_note = solar_info['facility_burden_note'] if solar_info else "등록된 태양광 계획이 없습니다."
    
    # 리스크 체크 리스트 요약 구성
    risk_html = ""
    if not risks.empty:
        for idx, r_row in risks.iterrows():
            risk_html += f"• <b>{r_row['risk_type']}</b> ({r_row['risk_level']}): {r_row['verification_note']} (검증: {r_row['baseline_method']})<br/>"
    else:
        risk_html = "등록된 리스크 자가 진단 내역이 없습니다."
        
    # HTML 보고서 프레임워크 렌더링
    st.markdown(f"""
    <div class="report-preview-container">
        <div class="report-title">에너지 비용 분석 및 관리 요약서</div>
        <div class="report-meta">
            보고대상: {site['report_target']}  |  시설명: {site['site_name']}  |  진단일자: {datetime.date.today().strftime('%Y년 %m월 %d일')}
        </div>
        
        <div class="report-section">
            <div class="report-section-title">1. 대상 시설 및 전기요금 개요</div>
            <table style="width: 100%; border-collapse: collapse; font-size: 0.8rem;">
                <tr>
                    <td style="width: 20%; font-weight: bold; background: #f4f4f5; border: 1px solid #e4e4e7; padding: 0.4rem;">시설유형/주소</td>
                    <td style="border: 1px solid #e4e4e7; padding: 0.4rem; text-align: left;">{site['site_type']} / {site['address']}</td>
                    <td style="width: 20%; font-weight: bold; background: #f4f4f5; border: 1px solid #e4e4e7; padding: 0.4rem;">연간 전기요금</td>
                    <td style="border: 1px solid #e4e4e7; padding: 0.4rem; text-align: left;">{energy_summary['total_amount']:,.0f} 원 ({energy_summary['total_usage']:,.0f} kWh)</td>
                </tr>
                <tr>
                    <td style="font-weight: bold; background: #f4f4f5; border: 1px solid #e4e4e7; padding: 0.4rem;">관리책임자</td>
                    <td style="border: 1px solid #e4e4e7; padding: 0.4rem; text-align: left;">{site['manager_name']} ({site['manager_phone']})</td>
                    <td style="font-weight: bold; background: #f4f4f5; border: 1px solid #e4e4e7; padding: 0.4rem;">수요 피크 발생월</td>
                    <td style="border: 1px solid #e4e4e7; padding: 0.4rem; text-align: left;">{energy_summary['max_demand_month']} ({energy_summary['max_demand']:,.1f} kW)</td>
                </tr>
            </table>
        </div>
        
        <div class="report-section">
            <div class="report-section-title">2. 에너지 비용 절감 목표 시나리오 (10% 절감 표준안)</div>
            <table class="r-table">
                <thead>
                    <tr>
                        <th>절감률 구간</th>
                        <th>월평균 예상 절감액</th>
                        <th>연간 예상 절감액</th>
                        <th>5개년 누적 절감액</th>
                    </tr>
                </thead>
                <tbody>
                    <tr>
                        <td>5% 절감</td>
                        <td>{next((s['monthly_saving'] for s in scenarios if s['rate_percent'] == 5), 0):,.0f} 원</td>
                        <td>{next((s['annual_saving'] for s in scenarios if s['rate_percent'] == 5), 0):,.0f} 원</td>
                        <td style="font-weight: bold;">{next((s['five_year_saving'] for s in scenarios if s['rate_percent'] == 5), 0):,.0f} 원</td>
                    </tr>
                    <tr style="background: #eff6ff; font-weight: bold; color: #1e3a8a;">
                        <td>10% 절감 (표준)</td>
                        <td>{saving_10['monthly_saving']:,.0f} 원</td>
                        <td>{saving_10['annual_saving']:,.0f} 원</td>
                        <td>{saving_10['five_year_saving']:,.0f} 원</td>
                    </tr>
                    <tr>
                        <td>20% 절감</td>
                        <td>{next((s['monthly_saving'] for s in scenarios if s['rate_percent'] == 20), 0):,.0f} 원</td>
                        <td>{next((s['annual_saving'] for s in scenarios if s['rate_percent'] == 20), 0):,.0f} 원</td>
                        <td style="font-weight: bold;">{next((s['five_year_saving'] for s in scenarios if s['rate_percent'] == 20), 0):,.0f} 원</td>
                    </tr>
                </tbody>
            </table>
        </div>
        
        <div class="report-section">
            <div class="report-section-title">3. 건물 에너지 개선 우선순위 TOP 3</div>
            <div style="font-size: 0.8rem; line-height: 1.4; color: #374151;">
                {rec_text}
            </div>
        </div>
        
        <div class="report-section">
            <div class="report-section-title">4. 신재생에너지(태양광) 도입 시나리오 및 시설 실제 부담</div>
            <div style="display: grid; grid-template-columns: 1fr 1.5fr; gap: 1rem; font-size: 0.8rem;">
                <div>
                    <b>• 예상 설치 용량:</b> {solar_cap:,.1f} kW<br/>
                    <b>• 연간 발전량:</b> {solar_gen:,.0f} kWh<br/>
                    <b>• 연간 수익:</b> {solar_benefit:,.0f} 원
                </div>
                <div style="background: #fdf2f8; border: 1px solid #fbcfe8; border-radius: 6px; padding: 0.5rem; color: #9d174d;">
                    <b>💡 시설 특이사항 및 부담:</b><br/>
                    {solar_note}
                </div>
            </div>
        </div>
        
        <div class="report-section">
            <div class="report-section-title">5. 성과 검증 방안 및 리스크 대책</div>
            <div style="font-size: 0.8rem; line-height: 1.4; color: #374151;">
                {risk_html}
            </div>
        </div>
        
        <div style="border-top: 1px solid #09090b; padding-top: 0.5rem; text-align: center; font-size: 0.75rem; color: #71717a; margin-top: 2rem;">
            🛡️ Facility Energy Guardian - KERI AI Public Sector Training
        </div>
    </div>
    """, unsafe_allow_html=True)
