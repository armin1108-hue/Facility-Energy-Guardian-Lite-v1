import streamlit as st
import pandas as pd
import plotly.express as px
import database
import services.energy_analysis as ea
import services.priority_analyzer as pa
import services.risk_verification as rv

# 1. Page Config
st.set_page_config(
    page_title="Dashboard | Facility Energy Guardian",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 2. Theme & CSS Styling
IS_DARK = st.session_state.get("theme", "light") == "dark"
bg_color = "#09090b" if IS_DARK else "#ffffff"
bg_subtle = "#0c0c0f" if IS_DARK else "#f9fafb"
card_color = "#0c0c0f" if IS_DARK else "#ffffff"
card_hover = "#131316" if IS_DARK else "#f4f4f5"
border_color = "#1e1e24" if IS_DARK else "#e4e4e7"
border_subtle = "#16161a" if IS_DARK else "#f0f0f2"
text_color = "#fafafa" if IS_DARK else "#09090b"
text_muted = "#71717a"
text_dim = "#52525b" if IS_DARK else "#a1a1aa"

green_color = "#22c55e" if IS_DARK else "#16a34a"
green_bg = "rgba(34,197,94,0.12)" if IS_DARK else "rgba(22,163,74,0.08)"
red_color = "#ef4444" if IS_DARK else "#dc2626"
red_bg = "rgba(239,68,68,0.12)" if IS_DARK else "rgba(220,38,38,0.08)"
amber_color = "#f59e0b" if IS_DARK else "#d97706"
amber_bg = "rgba(245,158,11,0.12)" if IS_DARK else "rgba(217,119,6,0.08)"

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
    .metric-card {{
        background: {card_color};
        border: 1px solid {border_color};
        border-radius: 12px;
        padding: 1.25rem 1.4rem;
        box-shadow: none;
        transition: transform 0.2s ease, border-color 0.2s ease;
        margin-bottom: 1rem;
    }}
    .metric-card:hover {{
        border-color: #2563eb;
        transform: translateY(-2px);
    }}
    .metric-label {{
        font-size: 0.78rem;
        color: {text_muted};
        font-weight: 500;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }}
    .metric-value {{
        font-size: 1.85rem;
        font-weight: 700;
        color: {text_color};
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
    .delta-up {{ color: {green_color}; background: {green_bg}; }}
    .delta-down {{ color: {red_color}; background: {red_bg}; }}
    .delta-warn {{ color: {amber_color}; background: {amber_bg}; }}
    
    .chart-wrap {{
        background: {card_color};
        border: 1px solid {border_color};
        border-radius: 12px;
        padding: 1.5rem 1.5rem 1rem;
        margin-bottom: 1.5rem;
    }}
    .chart-title {{
        font-size: 0.95rem;
        font-weight: 600;
        color: {text_color};
        margin-bottom: 0.1rem;
    }}
    .chart-subtitle {{
        font-size: 0.75rem;
        color: {text_dim};
        margin-bottom: 1.2rem;
    }}
</style>
"""
st.markdown(css_code, unsafe_allow_html=True)

# Plotly 기본 스타일 설정
PLOT_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="DM Sans, sans-serif", color="#71717a" if not IS_DARK else "#a1a1aa", size=11),
    margin=dict(l=40, r=20, t=20, b=30),
    xaxis=dict(
        gridcolor="rgba(0,0,0,0.05)" if not IS_DARK else "rgba(255,255,255,0.05)",
        zerolinecolor="rgba(0,0,0,0.05)" if not IS_DARK else "rgba(255,255,255,0.05)",
        tickfont=dict(size=10, color="#71717a"),
    ),
    yaxis=dict(
        gridcolor="rgba(0,0,0,0.05)" if not IS_DARK else "rgba(255,255,255,0.05)",
        zerolinecolor="rgba(0,0,0,0.05)" if not IS_DARK else "rgba(255,255,255,0.05)",
        tickfont=dict(size=10, color="#71717a"),
    ),
)

def metric_card(label, value, delta=None, delta_type="up"):
    cls = f"delta-{delta_type}"
    arrow = "↑" if delta_type == "up" else ("↓" if delta_type == "down" else "⚠️")
    delta_html = f'<div class="metric-delta {cls}">{arrow} {delta}</div>' if delta else ""
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-label">{label}</div>
        <div class="metric-value">{value}</div>
        {delta_html}
    </div>
    """, unsafe_allow_html=True)

# 3. Header
st.title("📊 Energy Dashboard")
st.markdown("현재 활성화된 사업장의 에너지 비용 분석 결과 및 요약 지표를 확인합니다.")

# 전역 사업장 상태 확인
site_id = st.session_state.get("selected_site_id")

if not site_id:
    st.warning("선택되거나 등록된 사업장이 없습니다. 사이드바 또는 메인 화면에서 사업장을 추가 혹은 선택해주세요.")
else:
    # DB 조회
    conn = database.get_connection()
    site = conn.execute("SELECT * FROM Site WHERE id = ?", (site_id,)).fetchone()
    site_count = conn.execute("SELECT COUNT(*) FROM Site").fetchone()[0]
    conn.close()
    
    if site:
        st.markdown(f"### 📍 현재 진단 대상: **{site['site_name']}** ({site['site_type']})")
        
        # 데이터 계산
        energy_summary = ea.analyze_energy_bill(site_id)
        scenarios = ea.calculate_saving_scenarios(site_id)
        buildings_scored, _ = pa.rank_building_priority(site_id)
        risks = rv.get_risk_verifications(site_id)
        
        # 10% 절감액
        saving_10 = next((s for s in scenarios if s['rate_percent'] == 10), {"annual_saving": 0.0, "five_year_saving": 0.0})
        
        # TOP 3 건물
        top_3_names = buildings_scored.head(3)['building_name'].tolist() if not buildings_scored.empty else ["데이터 없음"]
        top_3_str = ", ".join(top_3_names)
        
        # 리스크 카운트
        high_risk_count = len(risks[risks['risk_level'] == '높음']) if not risks.empty else 0
        
        # 보고서 상태 (데이터가 모두 적재되어 있는지 확인)
        has_bills = energy_summary['total_amount'] > 0
        has_buildings = not buildings_scored.empty
        ready_status = "생성 가능" if (has_bills and has_buildings) else "데이터 보완 필요"
        
        # --- KPI Cards Row ---
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            metric_card(
                "연간 총 전기요금", 
                f"{energy_summary['total_amount'] / 1000000:,.1f} 백만원", 
                delta=f"사용량: {energy_summary['total_usage']:,.0f} kWh", 
                delta_type="up"
            )
        with c2:
            metric_card(
                "예상 연간 절감액 (10% 기준)", 
                f"{saving_10['annual_saving'] / 10000:,.0f} 만원", 
                delta=f"5년 누적: {saving_10['five_year_saving'] / 1000000:,.1f} 백만원", 
                delta_type="down"
            )
        with c3:
            metric_card(
                "개선 우선순위 TOP 3", 
                top_3_names[0] if top_3_names else "-", 
                delta=f"후속: {', '.join(top_3_names[1:]) if len(top_3_names) > 1 else '-'}", 
                delta_type="warn" if top_3_names[0] != "데이터 없음" else "down"
            )
        with c4:
            metric_card(
                "보고서 준비 상태", 
                ready_status, 
                delta=f"고위험 리스크: {high_risk_count}건" if high_risk_count > 0 else "위험성 평가 완료", 
                delta_type="up" if ready_status == "생성 가능" else "down"
            )
            
        # --- Visualizations ---
        st.markdown("---")
        
        chart_col1, chart_col2 = st.columns(2)
        
        with chart_col1:
            st.markdown("""
            <div class="chart-wrap">
                <div class="chart-title">월별 전기요금 및 사용량 추이</div>
                <div class="chart-subtitle">최근 12개월간의 에너지 비용 변동 현황입니다.</div>
            """, unsafe_allow_html=True)
            
            # 요금 데이터 조회
            bills_df = ea.get_energy_bills(site_id)
            if not bills_df.empty:
                fig_bill = px.bar(
                    bills_df, 
                    x='month', 
                    y='amount_krw', 
                    labels={'amount_krw': '전기요금 (원)', 'month': '월'},
                    color_discrete_sequence=['#2563eb']
                )
                fig_bill.update_layout(PLOT_LAYOUT)
                st.plotly_chart(fig_bill, use_container_width=True, config={"displayModeBar": False})
            else:
                st.info("시각화할 전기요금 데이터가 없습니다. 'Energy Bill Input' 메뉴에서 입력해주세요.")
            st.markdown("</div>", unsafe_allow_html=True)
            
        with chart_col2:
            st.markdown("""
            <div class="chart-wrap">
                <div class="chart-title">건물별 에너지 개선 평가 점수</div>
                <div class="chart-subtitle">가중치 기반 건물별 실행 우선순위 평가 결과입니다.</div>
            """, unsafe_allow_html=True)
            
            if not buildings_scored.empty:
                fig_b = px.bar(
                    buildings_scored,
                    x='building_name',
                    y='total_score',
                    labels={'total_score': '종합 평가점수 (100점 만점)', 'building_name': '건물명'},
                    color='total_score',
                    color_continuous_scale=px.colors.sequential.Blues
                )
                fig_b.update_layout(PLOT_LAYOUT)
                st.plotly_chart(fig_b, use_container_width=True, config={"displayModeBar": False})
            else:
                st.info("평가할 건물 데이터가 없습니다. 'Building Priority Analyzer' 메뉴에서 등록해 주세요.")
            st.markdown("</div>", unsafe_allow_html=True)
            
        # --- 리스크 및 보고 대상 정보 하단 배치 ---
        col_bottom1, col_bottom2 = st.columns(2)
        with col_bottom1:
            st.subheader("⚠️ 주요 위험 요인 요약")
            if not risks.empty:
                high_risks = risks[risks['risk_level'] == '높음']
                if not high_risks.empty:
                    for idx, r_row in high_risks.iterrows():
                        st.error(f"🚨 **{r_row['risk_type']}** [위험도: 높음] : {r_row['verification_note']}")
                else:
                    st.success("✅ '높음' 등급의 핵심 위험 요소가 감지되지 않았습니다.")
            else:
                st.info("진단된 리스크가 없습니다. 'Risk & Verification' 메뉴에서 점검해 주세요.")
                
        with col_bottom2:
            st.subheader("🏢 사업장 정보")
            st.markdown(f"""
            - **주소:** {site['address']}
            - **담당 관리자:** {site['manager_name']} ({site['manager_phone']})
            - **보고 기관:** {site['report_target']} (이사회, 교육청 등)
            """)
    else:
        st.error("선택한 사업장의 유효한 레코드가 존재하지 않습니다. 시스템을 확인해 주세요.")
