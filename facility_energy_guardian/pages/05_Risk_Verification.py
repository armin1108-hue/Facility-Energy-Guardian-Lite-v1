import streamlit as st
import pandas as pd
import database
import services.risk_verification as rv

# 1. Page Config
st.set_page_config(
    page_title="Risk & Verification | Facility Energy Guardian",
    page_icon="⚠️",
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
    .data-table-container {{
        background: {card_color};
        border: 1px solid {border_color};
        border-radius: 12px;
        overflow: hidden;
        margin-bottom: 1.5rem;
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
        color: {text_muted};
        font-weight: 600;
        font-size: 0.75rem;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        background: {bg_subtle};
        border-bottom: 1px solid {border_color};
    }}
    .data-table td {{
        padding: 0.8rem 1rem;
        color: {text_color};
        border-bottom: 1px solid {border_color};
    }}
    .data-table tr:last-child td {{
        border-bottom: none;
    }}
</style>
"""
st.markdown(css_code, unsafe_allow_html=True)

# 3. Header
st.title("⚠️ Risk & Verification")
st.markdown("에너지 효율화 계약 진행 전, 예상 절감 미달 리스크를 예방하고 투명한 성과 검증(M&V)을 설계하기 위한 자가 진단 및 검증 방식 설정 도구입니다.")

# 전역 선택된 사업장 ID
site_id = st.session_state.get("selected_site_id")

if not site_id:
    st.warning("선택된 사업장이 없습니다. 상단 또는 사이드바에서 사업장을 먼저 생성/선택해 주세요.")
else:
    conn = database.get_connection()
    site = conn.execute("SELECT * FROM Site WHERE id = ?", (site_id,)).fetchone()
    conn.close()
    
    st.subheader(f"🏢 대상 사업장: {site['site_name']} ({site['site_type']})")
    
    # 5대 핵심 리스크 정의
    risk_types = [
        "실제 절감액 미달 리스크",
        "절감량 검증 불명확 리스크",
        "유지보수 책임 불명확 리스크",
        "시설 실제 부담 과소평가 리스크",
        "장기계약 및 해지 분쟁 리스크"
    ]
    
    # 성과 검증 방식 및 주기 옵션
    baseline_methods = [
        "Power Planner 데이터 기반",
        "전년 동월 대비 방식",
        "최근 12개월 평균 대비 방식",
        "설비별 계측기 기반 방식"
    ]
    verification_cycles = ["월간", "분기", "연간"]
    
    # 기존 데이터 불러오기
    existing_risks = rv.get_risk_verifications(site_id)
    existing_dict = {row['risk_type']: row for idx, row in existing_risks.iterrows()}
    
    st.markdown("---")
    st.write("##### 📋 핵심 리스크 체크리스트 및 대응 설계")
    
    # 폼 생성
    with st.form("risk_check_form"):
        risks_to_save = []
        
        # 5개 리스크별 입력 폼 루프
        for r_type in risk_types:
            r_data = existing_dict.get(r_type, {})
            
            st.markdown(f"**🔹 {r_type}**")
            
            c_r1, c_r2, c_r3, c_r4 = st.columns([1.5, 3.5, 3, 2])
            with c_r1:
                level = st.selectbox(
                    "위험도 수준", 
                    ["낮음", "보통", "높음"], 
                    index=["낮음", "보통", "높음"].index(r_data.get("risk_level", "보통")),
                    key=f"level_{r_type}"
                )
            with c_r2:
                method = st.selectbox(
                    "검증(M&V) 방식", 
                    baseline_methods, 
                    index=baseline_methods.index(r_data.get("baseline_method", "Power Planner 데이터 기반")),
                    key=f"method_{r_type}"
                )
            with c_r3:
                note = st.text_input(
                    "보완 조치 및 비고", 
                    value=r_data.get("verification_note", ""),
                    placeholder="예: 계약서 내 보증금 분할 지급 규정 설정",
                    key=f"note_{r_type}"
                )
            with c_r4:
                cycle = st.selectbox(
                    "검증 주기", 
                    verification_cycles, 
                    index=verification_cycles.index(r_data.get("verification_cycle", "월간")),
                    key=f"cycle_{r_type}"
                )
            
            risks_to_save.append({
                "risk_type": r_type,
                "risk_level": level,
                "baseline_method": method,
                "verification_cycle": cycle,
                "verification_note": note
            })
            
        save_btn = st.form_submit_button("💾 리스크 진단 결과 저장")
        
        if save_btn:
            rv.save_risk_verifications(site_id, risks_to_save)
            st.success("🎉 리스크 진단 및 보완 사항이 성공적으로 데이터베이스에 저장되었습니다.")
            st.rerun()
            
    # --- 저장된 진단 결과 보고서 요약 뷰 ---
    st.markdown("---")
    st.write("##### 📝 보고서 수록용 리스크 요약")
    
    summary_text = rv.generate_risk_summary(site_id)
    st.code(summary_text, language="markdown")
