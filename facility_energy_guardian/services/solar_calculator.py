import pandas as pd
from database import get_connection

def get_solar_scenario(site_id):
    """지정된 사업장의 태양광 시나리오를 가져옵니다."""
    conn = get_connection()
    query = "SELECT * FROM SolarScenario WHERE site_id = ? ORDER BY id DESC LIMIT 1"
    df = pd.read_sql_query(query, conn, params=(site_id,))
    conn.close()
    if df.empty:
        return None
    return dict(df.iloc[0])

def calculate_solar_capacity(available_area, effective_area_ratio, area_per_kw, daily_generation_hours):
    """태양광 발전 용량 및 연간 발전량을 계산합니다."""
    effective_area = available_area * effective_area_ratio
    expected_capacity_kw = effective_area / area_per_kw
    annual_generation_kwh = expected_capacity_kw * daily_generation_hours * 365
    
    return {
        "effective_area": round(effective_area, 2),
        "expected_capacity_kw": round(expected_capacity_kw, 2),
        "annual_generation_kwh": round(annual_generation_kwh, 2)
    }

def save_solar_scenario(site_id, scenario_name, available_area, effective_area_ratio, area_per_kw, 
                         daily_generation_hours, expected_capacity_kw, annual_generation_kwh, 
                         expected_annual_benefit, facility_burden_note):
    """태양광 시나리오를 DB에 저장합니다."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # 기존 데이터가 있으면 업데이트, 없으면 추가
    cursor.execute("SELECT id FROM SolarScenario WHERE site_id = ?", (site_id,))
    row = cursor.fetchone()
    
    if row:
        cursor.execute("""
            UPDATE SolarScenario
            SET scenario_name = ?, available_area = ?, effective_area_ratio = ?, area_per_kw = ?, 
                daily_generation_hours = ?, expected_capacity_kw = ?, annual_generation_kwh = ?, 
                expected_annual_benefit = ?, facility_burden_note = ?
            WHERE site_id = ?
        """, (scenario_name, available_area, effective_area_ratio, area_per_kw, 
              daily_generation_hours, expected_capacity_kw, annual_generation_kwh, 
              expected_annual_benefit, facility_burden_note, site_id))
    else:
        cursor.execute("""
            INSERT INTO SolarScenario (site_id, scenario_name, available_area, effective_area_ratio, area_per_kw, 
                                       daily_generation_hours, expected_capacity_kw, annual_generation_kwh, 
                                       expected_annual_benefit, facility_burden_note)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (site_id, scenario_name, available_area, effective_area_ratio, area_per_kw, 
              daily_generation_hours, expected_capacity_kw, annual_generation_kwh, 
              expected_annual_benefit, facility_burden_note))
        
    conn.commit()
    conn.close()
