import pandas as pd
from database import get_connection

def get_buildings(site_id):
    """지정된 사업장의 건물 목록을 가져옵니다."""
    conn = get_connection()
    query = "SELECT * FROM Building WHERE site_id = ?"
    df = pd.read_sql_query(query, conn, params=(site_id,))
    conn.close()
    return df

def calculate_priority_scores(df_buildings):
    """건물 우선순위 점수를 계산합니다."""
    if df_buildings.empty:
        return df_buildings
        
    df = df_buildings.copy()
    
    # 각 점수 계산 (40 / 25 / 20 / 15 가중치)
    df['energy_score'] = df['annual_energy_cost_share'] * 0.4
    df['solar_score'] = df['solar_potential_score'] * 0.25
    df['burden_reverse_score'] = (100.0 - df['facility_burden_score']) * 0.2
    df['data_score'] = df['data_readiness_score'] * 0.15
    
    df['total_score'] = df['energy_score'] + df['solar_score'] + df['burden_reverse_score'] + df['data_score']
    
    # 반올림
    df['total_score'] = df['total_score'].round(2)
    
    # 정렬 및 순위
    df = df.sort_values(by='total_score', ascending=False).reset_index(drop=True)
    df['rank'] = df.index + 1
    
    return df

def get_building_recommendation(df_buildings_scored):
    """우선순위 분석 결과에 따른 추천 문구를 생성합니다."""
    if df_buildings_scored.empty:
        return "등록된 건물 데이터가 없습니다. 건물을 먼저 추가해주세요."
        
    top_3 = df_buildings_scored.head(3)
    recommendations = []
    
    for idx, row in top_3.iterrows():
        b_name = row['building_name']
        score = row['total_score']
        share = row['annual_energy_cost_share']
        solar = row['solar_potential_score']
        burden = row['facility_burden_score']
        
        # 건물의 주요 특징 분석하여 조언 생성
        reasons = []
        if share >= 30:
            reasons.append(f"전기요금 비중이 {share}%로 매우 높아 에너지 절감 시 파급효과가 가장 큽니다")
        if solar >= 80:
            reasons.append("옥상 및 가용 면적 대비 태양광 발전 잠재력이 우수합니다")
        if burden <= 30:
            reasons.append("시공 및 운영 시 시설 부담(민원, 안전 위험 등)이 적어 신속한 추진이 가능합니다")
            
        reason_text = " 및 ".join(reasons) if reasons else "전반적인 비용 대비 효과와 실행 가능성이 우수합니다"
        
        recommendations.append(f"**{row['rank']}순위: {b_name}** (총점 {score}점) - {reason_text}.")
        
    intro = f"우선순위 분석 결과, 개선이 가장 시급하고 실행 가능성이 높은 건물은 {', '.join(top_3['building_name'].tolist())} 순입니다.\n\n"
    return intro + "\n".join(recommendations)

def rank_building_priority(site_id):
    """종합 실행 API: DB 조회 -> 계산 -> 추천문구 생성"""
    df = get_buildings(site_id)
    df_scored = calculate_priority_scores(df)
    rec_text = get_building_recommendation(df_scored)
    return df_scored, rec_text
