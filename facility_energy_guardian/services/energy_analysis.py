import pandas as pd
from database import get_connection

def get_energy_bills(site_id):
    """지정된 사업장의 12개월 요금 데이터를 가져옵니다."""
    conn = get_connection()
    query = "SELECT * FROM EnergyBill WHERE site_id = ? ORDER BY month ASC"
    df = pd.read_sql_query(query, conn, params=(site_id,))
    conn.close()
    return df

def analyze_energy_bill(site_id):
    """요금 분석 기본 통계를 계산합니다."""
    df = get_energy_bills(site_id)
    if df.empty:
        return {
            "total_usage": 0.0,
            "total_amount": 0.0,
            "avg_amount": 0.0,
            "max_amount_month": "-",
            "max_amount": 0.0,
            "max_demand_month": "-",
            "max_demand": 0.0
        }
    
    total_usage = df['usage_kwh'].sum()
    total_amount = df['amount_krw'].sum()
    avg_amount = df['amount_krw'].mean()
    
    max_amount_row = df.loc[df['amount_krw'].idxmax()]
    max_amount_month = max_amount_row['month']
    max_amount = max_amount_row['amount_krw']
    
    max_demand_row = df.loc[df['demand_kw'].idxmax()]
    max_demand_month = max_demand_row['month']
    max_demand = max_demand_row['demand_kw']
    
    return {
        "total_usage": total_usage,
        "total_amount": total_amount,
        "avg_amount": avg_amount,
        "max_amount_month": max_amount_month,
        "max_amount": max_amount,
        "max_demand_month": max_demand_month,
        "max_demand": max_demand
    }

def calculate_saving_scenarios(site_id):
    """5%, 10%, 15%, 20% 절감 시나리오를 계산합니다."""
    summary = analyze_energy_bill(site_id)
    total_amount = summary['total_amount']
    
    rates = [0.05, 0.10, 0.15, 0.20]
    scenarios = []
    
    for r in rates:
        annual_saving = total_amount * r
        monthly_saving = annual_saving / 12.0
        five_year_saving = annual_saving * 5.0
        
        scenarios.append({
            "rate_percent": int(r * 100),
            "annual_saving": annual_saving,
            "monthly_saving": monthly_saving,
            "five_year_saving": five_year_saving
        })
        
    return scenarios
