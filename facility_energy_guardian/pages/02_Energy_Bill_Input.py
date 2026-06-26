import streamlit as st
import pandas as pd
import plotly.express as px
import database
import services.energy_analysis as ea

# 1. Page Config
st.set_page_config(
    page_title="Energy Bill Input | Facility Energy Guardian",
    page_icon="🔌",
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
    
    /* Table styling */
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

# Plotly 기본 스타일 설정
PLOT_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="DM Sans, sans-serif", color="#71717a" if not IS_DARK else "#a1a1aa", size=11),
    margin=dict(l=40, r=20, t=20, b=30),
    xaxis=dict(
        gridcolor="rgba(0,0,0,0.05)" if not IS_DARK else "rgba(255,255,255,0.05)",
        tickfont=dict(size=10, color="#71717a"),
    ),
    yaxis=dict(
        gridcolor="rgba(0,0,0,0.05)" if not IS_DARK else "rgba(255,255,255,0.05)",
        tickfont=dict(size=10, color="#71717a"),
    ),
)

# 3. Header
st.title("🔌 Energy Bill Input")
st.markdown("전기요금 청구 데이터(최근 12개월)를 수기 입력하거나 엑셀 파일로 일괄 업로드하여 분석을 진행합니다.")

# 전역 선택된 사업장 ID
site_id = st.session_state.get("selected_site_id")

if not site_id:
    st.warning("선택된 사업장이 없습니다. 상단 또는 사이드바에서 사업장을 먼저 생성/선택해 주세요.")
else:
    conn = database.get_connection()
    site = conn.execute("SELECT * FROM Site WHERE id = ?", (site_id,)).fetchone()
    conn.close()
    
    st.subheader(f"🏢 대상 사업장: {site['site_name']} ({site['site_type']})")
    
    # 탭 구성: 엑셀 파일 일괄 업로드, 직접 수기 수정
    tab_upload, tab_manual = st.tabs(["📊 엑셀 파일 업로드", "✏️ 직접 수기 편집(데이터 에디터)"])
    
    # DB 저장 처리 함수
    def save_bills_to_db(df_bills):
        conn = database.get_connection()
        cursor = conn.cursor()
        # 해당 사업장의 요금 정보 전체 삭제 후 갱신
        cursor.execute("DELETE FROM EnergyBill WHERE site_id = ?", (site_id,))
        for idx, row in df_bills.iterrows():
            cursor.execute("""
                INSERT INTO EnergyBill (site_id, month, usage_kwh, demand_kw, amount_krw)
                VALUES (?, ?, ?, ?, ?)
            """, (site_id, str(row['month']), float(row['usage_kwh']), float(row['demand_kw']), float(row['amount_krw'])))
        conn.commit()
        conn.close()
        st.success("🎉 전기요금 데이터가 성공적으로 저장 및 업데이트되었습니다!")
        st.rerun()

    # --- 엑셀 업로드 탭 ---
    with tab_upload:
        st.write("청구서 엑셀 양식을 다운로드하여 요금을 입력한 후 업로드해 주세요.")
        
        # 샘플 엑셀 다운로드 링크 제공
        sample_path = "facility_energy_guardian/sample_energy_bill.xlsx"
        if os.path.exists(sample_path):
            with open(sample_path, "rb") as file:
                btn = st.download_button(
                    label="📥 샘플 엑셀 양식 다운로드",
                    data=file,
                    file_name="sample_energy_bill.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )
        else:
            st.error("샘플 파일을 찾을 수 없습니다. 경로를 확인해주세요.")
            
        st.markdown("---")
        
        # 파일 업로더
        uploaded_file = st.file_uploader("전기요금 엑셀 파일 업로드 (.xlsx)", type=["xlsx"])
        if uploaded_file is not None:
            try:
                df_upload = pd.read_excel(uploaded_file)
                # 컬럼 검증
                required_cols = ['month', 'usage_kwh', 'demand_kw', 'amount_krw']
                if not all(col in df_upload.columns for col in required_cols):
                    st.error(f"엑셀 파일 형식이 올바르지 않습니다. 필수 열: {', '.join(required_cols)}")
                else:
                    # 데이터 미리보기
                    st.write("⚙️ 업로드할 데이터 미리보기:")
                    st.dataframe(df_upload)
                    if st.button("💾 데이터베이스에 저장하기", key="btn_save_excel"):
                        save_bills_to_db(df_upload)
            except Exception as e:
                st.error(f"파일을 읽는 중 에러가 발생했습니다: {e}")

    # --- 수기 편집 탭 ---
    with tab_manual:
        st.write("아래 테이블에서 값을 직접 입력하거나 수정할 수 있습니다. 수정한 후 반드시 '변경 내용 저장' 버튼을 눌러주세요.")
        
        # 기존 데이터 조회
        existing_df = ea.get_energy_bills(site_id)
        
        # 기존 데이터가 없다면 기본 틀(12개월) 생성
        if existing_df.empty:
            months = [f"2025-{i:02d}" for i in range(5, 13)] + [f"2026-{i:02d}" for i in range(1, 5)]
            existing_df = pd.DataFrame({
                "month": months,
                "usage_kwh": [0.0] * 12,
                "demand_kw": [0.0] * 12,
                "amount_krw": [0.0] * 12
            })
        else:
            # UI용 데이터프레임 정리
            existing_df = existing_df[['month', 'usage_kwh', 'demand_kw', 'amount_krw']]
            
        # Data Editor 호출
        edited_df = st.data_editor(
            existing_df, 
            num_rows="dynamic",
            use_container_width=True,
            column_config={
                "month": st.column_config.TextColumn("연월 (YYYY-MM)", width="medium", required=True),
                "usage_kwh": st.column_config.NumberColumn("사용량 (kWh)", width="medium", required=True, min_value=0.0),
                "demand_kw": st.column_config.NumberColumn("최대수요전력 (kW)", width="medium", required=True, min_value=0.0),
                "amount_krw": st.column_config.NumberColumn("청구금액 (원)", width="medium", required=True, min_value=0.0),
            },
            key="bill_data_editor"
        )
        
        if st.button("💾 변경 내용 저장", key="btn_save_manual"):
            save_bills_to_db(edited_df)

    # --- 분석 결과 요약 화면 ---
    st.markdown("---")
    st.subheader("📊 입력 데이터 기반 요약 분석")
    
    summary = ea.analyze_energy_bill(site_id)
    
    if summary['total_amount'] > 0:
        # 통계 지표 카드
        sc1, sc2, sc3 = st.columns(3)
        with sc1:
            st.metric("연간 총 사용량", f"{summary['total_usage']:,.0f} kWh")
        with sc2:
            st.metric("연간 총 전기요금", f"{summary['total_amount']:,.0f} 원")
        with sc3:
            st.metric("월평균 전기요금", f"{summary['avg_amount']:,.0f} 원")
            
        sc4, sc5 = st.columns(2)
        with sc4:
            st.metric("최대 요금 발생월", f"{summary['max_amount_month']}", f"{summary['max_amount']:,.0f} 원")
        with sc5:
            st.metric("최대 수요전력 발생월", f"{summary['max_demand_month']}", f"{summary['max_demand']:,.1f} kW")
            
        # 시각화 그래프
        c_chart1, c_chart2 = st.columns(2)
        bills_df = ea.get_energy_bills(site_id)
        
        with c_chart1:
            st.markdown("##### 월별 전기요금 추이 (원)")
            fig_amt = px.line(bills_df, x='month', y='amount_krw', markers=True, color_discrete_sequence=['#2563eb'])
            fig_amt.update_layout(PLOT_LAYOUT)
            st.plotly_chart(fig_amt, use_container_width=True, config={"displayModeBar": False})
            
        with c_chart2:
            st.markdown("##### 월별 사용량 추이 (kWh)")
            fig_use = px.bar(bills_df, x='month', y='usage_kwh', color_discrete_sequence=['#22c55e'])
            fig_use.update_layout(PLOT_LAYOUT)
            st.plotly_chart(fig_use, use_container_width=True, config={"displayModeBar": False})
            
        # --- 절감 시나리오 ---
        st.markdown("---")
        st.subheader("💡 목표 절감률 시나리오")
        scenarios = ea.calculate_saving_scenarios(site_id)
        
        # HTML 테이블 렌더링
        rows_html = ""
        for s in scenarios:
            rows_html += f"""
            <tr>
                <td style="font-weight: 600;">{s['rate_percent']}% 절감</td>
                <td>{s['monthly_saving']:,.0f} 원</td>
                <td>{s['annual_saving']:,.0f} 원</td>
                <td style="font-weight: 600; color: #16a34a;">{s['five_year_saving']:,.0f} 원</td>
            </tr>
            """
            
        st.markdown(f"""
        <div class="data-table-container">
            <table class="data-table">
                <thead>
                    <tr>
                        <th>구분</th>
                        <th>월평균 예상 절감액</th>
                        <th>연간 예상 절감액</th>
                        <th>5개년 누적 절감액</th>
                    </tr>
                </thead>
                <tbody>
                    {rows_html}
                </tbody>
            </table>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.info("현재 저장된 요금 데이터가 없습니다. 위의 편집기나 엑셀 업로드를 통해 12개월 데이터를 채워주세요.")
