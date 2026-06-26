import streamlit as st
import pandas as pd
import plotly.express as px
import database
import services.priority_analyzer as pa

# 1. Page Config
st.set_page_config(
    page_title="Building Priority Analyzer | Facility Energy Guardian",
    page_icon="🏢",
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
st.title("🏢 Building Priority Analyzer")
st.markdown("건물별 면적, 에너지 비용 기여도, 태양광 가능성 및 관리 용이성을 평가하여 가장 우선적으로 개선해야 할 대상 건물을 도출합니다.")

# 전역 선택된 사업장 ID
site_id = st.session_state.get("selected_site_id")

if not site_id:
    st.warning("선택된 사업장이 없습니다. 상단 또는 사이드바에서 사업장을 먼저 생성/선택해 주세요.")
else:
    conn = database.get_connection()
    site = conn.execute("SELECT * FROM Site WHERE id = ?", (site_id,)).fetchone()
    conn.close()
    
    st.subheader(f"🏢 대상 사업장: {site['site_name']} ({site['site_type']})")
    
    # 탭 구성: 신규 건물 개별 등록, 일괄 편집 및 목록
    tab_list, tab_add = st.tabs(["📋 건물 목록 및 우선순위 분석", "➕ 신규 건물 추가"])
    
    # 건물 정보 저장 처리 함수
    def save_buildings_to_db(df_buildings):
        conn = database.get_connection()
        cursor = conn.cursor()
        # 해당 사업장의 건물 정보 전체 삭제 후 갱신
        cursor.execute("DELETE FROM Building WHERE site_id = ?", (site_id,))
        for idx, row in df_buildings.iterrows():
            cursor.execute("""
                INSERT INTO Building (site_id, building_name, use_type, floor_area, roof_area, parking_area, 
                                      annual_energy_cost_share, solar_potential_score, facility_burden_score, data_readiness_score)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (site_id, str(row['building_name']), str(row['use_type']), 
                  float(row['floor_area']), float(row['roof_area']), float(row['parking_area']),
                  float(row['annual_energy_cost_share']), float(row['solar_potential_score']), 
                  float(row['facility_burden_score']), float(row['data_readiness_score'])))
        conn.commit()
        conn.close()
        st.success("🎉 건물 목록 및 점수가 성공적으로 업데이트되었습니다!")
        st.rerun()

    # --- 건물 목록 및 우선순위 분석 탭 ---
    with tab_list:
        st.write("아래 표에서 건물의 상세 스펙 및 점수(0~100)를 수정하거나 행을 선택하여 삭제할 수 있습니다.")
        
        # 기존 데이터 조회
        existing_df = pa.get_buildings(site_id)
        
        if existing_df.empty:
            st.info("현재 등록된 건물이 없습니다. 우측 탭에서 건물을 추가하거나 아래에서 행을 추가해 주세요.")
            existing_df = pd.DataFrame(columns=[
                "building_name", "use_type", "floor_area", "roof_area", "parking_area", 
                "annual_energy_cost_share", "solar_potential_score", "facility_burden_score", "data_readiness_score"
            ])
        else:
            # UI용 데이터프레임 정리
            existing_df = existing_df[[
                'building_name', 'use_type', 'floor_area', 'roof_area', 'parking_area', 
                'annual_energy_cost_share', 'solar_potential_score', 'facility_burden_score', 'data_readiness_score'
            ]]
            
        # Data Editor 호출
        edited_df = st.data_editor(
            existing_df, 
            num_rows="dynamic",
            use_container_width=True,
            column_config={
                "building_name": st.column_config.TextColumn("건물명", required=True),
                "use_type": st.column_config.SelectboxColumn("용도", options=["교육연구시설", "문화체육시설", "공동주택", "공장", "창고", "사무소", "기타"], required=True),
                "floor_area": st.column_config.NumberColumn("연면적 (㎡)", min_value=0.0, default=0.0),
                "roof_area": st.column_config.NumberColumn("지붕면적 (㎡)", min_value=0.0, default=0.0),
                "parking_area": st.column_config.NumberColumn("주차장면적 (㎡)", min_value=0.0, default=0.0),
                "annual_energy_cost_share": st.column_config.NumberColumn("전기비중 (%)", min_value=0.0, max_value=100.0, default=0.0, help="전체 요금 중 해당 건물의 요금 비율"),
                "solar_potential_score": st.column_config.NumberColumn("태양광 잠재성", min_value=0.0, max_value=100.0, default=50.0, help="태양광 설치 용이성 및 방위 조건 (0~100)"),
                "facility_burden_score": st.column_config.NumberColumn("시설 부담도", min_value=0.0, max_value=100.0, default=50.0, help="구조 보강 비용, 민원 가능성 등 (높을수록 불리, 0~100)"),
                "data_readiness_score": st.column_config.NumberColumn("자료 확보 수준", min_value=0.0, max_value=100.0, default=50.0, help="도면 보유 상태 및 계측기 연동 수준 (0~100)"),
            },
            key="building_data_editor"
        )
        
        if st.button("💾 건물 정보 및 우선순위 갱신", key="btn_save_buildings"):
            save_buildings_to_db(edited_df)

    # --- 신규 건물 추가 탭 ---
    with tab_add:
        st.write("단일 건물을 개별적으로 추가할 수 있는 입력 폼입니다.")
        
        with st.form("add_building_form"):
            b_name = st.text_input("건물명", placeholder="예: 미래도서관")
            b_type = st.selectbox("건물 용도", ["교육연구시설", "문화체육시설", "의료시설", "공장", "창고/물류", "상업시설", "기타"])
            
            c_area1, c_area2, c_area3 = st.columns(3)
            with c_area1:
                f_area = st.number_input("연면적 (㎡)", min_value=0.0, value=1000.0, step=100.0)
            with c_area2:
                r_area = st.number_input("옥상 지붕 면적 (㎡)", min_value=0.0, value=200.0, step=50.0)
            with c_area3:
                p_area = st.number_input("주차장 면적 (㎡)", min_value=0.0, value=0.0, step=50.0)
                
            st.markdown("**💡 평가 지표 입력 (0 ~ 100점)**")
            c_score1, c_score2, c_score3, c_score4 = st.columns(4)
            with c_score1:
                cost_share = st.number_input("연간 전기요금 비중 (%)", min_value=0.0, max_value=100.0, value=10.0, step=1.0)
            with c_score2:
                solar_score = st.slider("태양광 잠재력 점수", 0, 100, 50, help="그늘 여부, 방위, 구조 양호성")
            with c_score3:
                burden_score = st.slider("시설 설치 부담도", 0, 100, 30, help="구조안전진단 필요성, 주민 민원 가능성 등 (높을수록 불리)")
            with c_score4:
                readiness_score = st.slider("도면/자료 확보 수준", 0, 100, 70, help="건축 도면 및 과거 전기 사용량 데이터의 신뢰도")
                
            submit_btn = st.form_submit_button("➕ 건물 추가 등록")
            
            if submit_btn:
                if not b_name:
                    st.error("건물명을 입력해주세요.")
                else:
                    # DB 적재
                    conn = database.get_connection()
                    cursor = conn.cursor()
                    cursor.execute("""
                        INSERT INTO Building (site_id, building_name, use_type, floor_area, roof_area, parking_area, 
                                              annual_energy_cost_share, solar_potential_score, facility_burden_score, data_readiness_score)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (site_id, b_name, b_type, f_area, r_area, p_area, cost_share, solar_score, burden_score, readiness_score))
                    conn.commit()
                    conn.close()
                    st.success(f"🎉 '{b_name}' 건물이 추가 등록되었습니다.")
                    st.rerun()

    # --- 우선순위 계산 및 추천 결과 ---
    st.markdown("---")
    st.subheader("⚡ 종합 개선 우선순위 평가 결과")
    
    # 랭킹 점수 계산 실행
    df_scored, rec_text = pa.rank_building_priority(site_id)
    
    if not df_scored.empty:
        # 우선순위 표 출력
        rows_html = ""
        for idx, row in df_scored.iterrows():
            badge_class = "badge-green" if idx == 0 else ("badge-blue" if idx < 3 else "badge-amber")
            rows_html += f"""
            <tr>
                <td style="text-align: center;"><span class="badge {badge_class}">제 {row['rank']}순위</span></td>
                <td style="font-weight: 600;">{row['building_name']}</td>
                <td>{row['use_type']}</td>
                <td>{row['annual_energy_cost_share']}% (점: {row['energy_score']:.1f})</td>
                <td>{row['solar_potential_score']:.0f} (점: {row['solar_score']:.1f})</td>
                <td>{row['facility_burden_score']:.0f} (점: {row['burden_reverse_score']:.1f})</td>
                <td>{row['data_readiness_score']:.0f} (점: {row['data_score']:.1f})</td>
                <td style="font-weight: 700; color: #2563eb; font-size: 0.9rem;">{row['total_score']:.2f} 점</td>
            </tr>
            """
            
        st.markdown(f"""
        <div class="data-table-container">
            <table class="data-table">
                <thead>
                    <tr>
                        <th style="text-align: center; width: 10%;">순위</th>
                        <th>건물명</th>
                        <th>용도</th>
                        <th>전기비중 (40%)</th>
                        <th>태양광 가능성 (25%)</th>
                        <th>시설 부담 역점수 (20%)</th>
                        <th>자료확보 수준 (15%)</th>
                        <th>총 평가점수</th>
                    </tr>
                </thead>
                <tbody>
                    {rows_html}
                </tbody>
            </table>
        </div>
        """, unsafe_allow_html=True)
        
        # 추천 권고사항
        st.markdown("##### 📝 의사결정 추천 및 가이드")
        st.info(rec_text)
        
        # Plotly 차트로 가시성 제공
        st.markdown("##### 📊 종합 점수 순위 차트")
        fig_score = px.bar(
            df_scored,
            x='total_score',
            y='building_name',
            orientation='h',
            labels={'total_score': '평가 총점', 'building_name': '건물명'},
            color='total_score',
            color_continuous_scale=px.colors.sequential.Blues,
            text_auto='.1f'
        )
        fig_score.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="DM Sans, sans-serif", color="#71717a" if not IS_DARK else "#a1a1aa", size=11),
            margin=dict(l=80, r=20, t=10, b=20),
            yaxis=dict(autorange="reversed")
        )
        st.plotly_chart(fig_score, use_container_width=True, config={"displayModeBar": False})
        
    else:
        st.info("건물 데이터가 없습니다. 먼저 건물을 추가해 주세요.")
