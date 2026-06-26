import pandas as pd
from database import get_connection

def get_risk_verifications(site_id):
    """지정된 사업장의 리스크 정보를 가져옵니다."""
    conn = get_connection()
    query = "SELECT * FROM RiskVerification WHERE site_id = ?"
    df = pd.read_sql_query(query, conn, params=(site_id,))
    conn.close()
    return df

def save_risk_verifications(site_id, risks_list):
    """리스크 목록을 저장합니다. (risks_list는 dict들의 list: [{risk_type, risk_level, baseline_method, verification_cycle, verification_note}, ...])"""
    conn = get_connection()
    cursor = conn.cursor()
    
    # 기존 리스크 정보 삭제 후 새로 기입
    cursor.execute("DELETE FROM RiskVerification WHERE site_id = ?", (site_id,))
    
    for r in risks_list:
        cursor.execute("""
            INSERT INTO RiskVerification (site_id, risk_type, risk_level, baseline_method, verification_cycle, verification_note)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (site_id, r['risk_type'], r['risk_level'], r['baseline_method'], r['verification_cycle'], r['verification_note']))
        
    conn.commit()
    conn.close()

def generate_risk_summary(site_id):
    """보고서용 리스크 및 보완 필요사항 요약을 자동 생성합니다."""
    df = get_risk_verifications(site_id)
    if df.empty:
        return "진단된 리스크 정보가 없습니다. 리스크 체크를 먼저 수행해주세요."
        
    high_risks = df[df['risk_level'] == '높음']
    normal_risks = df[df['risk_level'] == '보통']
    
    summary = []
    
    if not high_risks.empty:
        summary.append("[핵심 위험 요소 (리스크: 높음)]")
        for idx, row in high_risks.iterrows():
            summary.append(f"- **{row['risk_type']}**: {row['verification_note']} (검증방식: {row['baseline_method']}, 주기: {row['verification_cycle']})")
            
    if not normal_risks.empty:
        if summary:
            summary.append("")
        summary.append("[관리 필요 요소 (리스크: 보통)]")
        for idx, row in normal_risks.iterrows():
            summary.append(f"- **{row['risk_type']}**: {row['verification_note']}")
            
    if not summary:
        return "안정적인 사업장: 현재 '높음' 또는 '보통' 수준의 리스크는 감지되지 않았습니다. 기본 검증 계획에 따라 절감량을 추적합니다."
        
    return "\n".join(summary)
