import os
import sqlite3
import pandas as pd

DB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
DB_PATH = os.path.join(DB_DIR, "facility_energy.db")

def get_connection():
    os.makedirs(DB_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    
    # 1. Site Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS Site (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            site_name TEXT NOT NULL,
            site_type TEXT,
            address TEXT,
            manager_name TEXT,
            manager_phone TEXT,
            report_target TEXT
        )
    """)
    
    # 2. Building Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS Building (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            site_id INTEGER,
            building_name TEXT NOT NULL,
            use_type TEXT,
            floor_area REAL,
            roof_area REAL,
            parking_area REAL,
            annual_energy_cost_share REAL,
            solar_potential_score REAL,
            facility_burden_score REAL,
            data_readiness_score REAL,
            FOREIGN KEY (site_id) REFERENCES Site(id) ON DELETE CASCADE
        )
    """)
    
    # 3. EnergyBill Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS EnergyBill (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            site_id INTEGER,
            month TEXT NOT NULL,
            usage_kwh REAL,
            demand_kw REAL,
            amount_krw REAL,
            FOREIGN KEY (site_id) REFERENCES Site(id) ON DELETE CASCADE
        )
    """)
    
    # 4. SolarScenario Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS SolarScenario (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            site_id INTEGER,
            scenario_name TEXT,
            available_area REAL,
            effective_area_ratio REAL,
            area_per_kw REAL,
            daily_generation_hours REAL,
            expected_capacity_kw REAL,
            annual_generation_kwh REAL,
            expected_annual_benefit REAL,
            facility_burden_note TEXT,
            FOREIGN KEY (site_id) REFERENCES Site(id) ON DELETE CASCADE
        )
    """)
    
    # 5. RiskVerification
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS RiskVerification (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            site_id INTEGER,
            risk_type TEXT,
            risk_level TEXT,
            baseline_method TEXT,
            verification_cycle TEXT,
            verification_note TEXT,
            FOREIGN KEY (site_id) REFERENCES Site(id) ON DELETE CASCADE
        )
    """)
    
    # 6. Report
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS Report (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            site_id INTEGER,
            report_type TEXT,
            created_at TEXT,
            file_path TEXT,
            FOREIGN KEY (site_id) REFERENCES Site(id) ON DELETE CASCADE
        )
    """)
    
    conn.commit()
    conn.close()

def delete_site_data(site_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM Site WHERE id = ?", (site_id,))
    conn.commit()
    conn.close()

def load_sample_data():
    """미래캠퍼스 샘플 데이터를 데이터베이스에 적재합니다. 기 존재 시 갱신합니다."""
    init_db()
    conn = get_connection()
    cursor = conn.cursor()
    
    # 기존 미래캠퍼스 삭제 후 재등록
    cursor.execute("SELECT id FROM Site WHERE site_name = '미래캠퍼스'")
    row = cursor.fetchone()
    if row:
        delete_site_data(row['id'])
        
    # Site 추가
    cursor.execute("""
        INSERT INTO Site (site_name, site_type, address, manager_name, manager_phone, report_target)
        VALUES ('미래캠퍼스', '학교', '서울특별시 관악구 대학동 1', '김철수', '010-1234-5678', '이사회/교육청')
    """)
    site_id = cursor.lastrowid
    
    # Building 5개 추가
    buildings = [
        ('본관', '교육연구시설', 12000, 1500, 2000, 35.0, 80.0, 30.0, 90.0),
        ('공학관', '교육연구시설', 15000, 2000, 1000, 40.0, 90.0, 40.0, 85.0),
        ('보건의료학관', '교육연구시설', 8000, 1000, 500, 15.0, 75.0, 50.0, 70.0),
        ('체육관', '문화체육시설', 5000, 800, 800, 8.0, 85.0, 20.0, 60.0),
        ('주차장', '기타', 4000, 0, 3000, 2.0, 95.0, 10.0, 50.0)
    ]
    for b in buildings:
        cursor.execute("""
            INSERT INTO Building (site_id, building_name, use_type, floor_area, roof_area, parking_area, 
                                  annual_energy_cost_share, solar_potential_score, facility_burden_score, data_readiness_score)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (site_id, b[0], b[1], b[2], b[3], b[4], b[5], b[6], b[7], b[8]))
        
    # 12개월 전기요금 데이터 추가 (2025-05 ~ 2026-04)
    bills = [
        ('2025-05', 185000, 420, 21275000),
        ('2025-06', 210000, 480, 24150000),
        ('2025-07', 285000, 580, 34200000), # 여름 피크
        ('2025-08', 310000, 620, 37200000), # 여름 피크
        ('2025-09', 220000, 490, 25300000),
        ('2025-10', 170000, 410, 19550000),
        ('2025-11', 190000, 430, 21850000),
        ('2025-12', 260000, 550, 31200000), # 겨울 피크
        ('2026-01', 290000, 590, 34800000), # 겨울 피크
        ('2026-02', 240000, 520, 28800000),
        ('2026-03', 180000, 415, 20700000),
        ('2026-04', 165000, 390, 18975000)
    ]
    for b in bills:
        cursor.execute("""
            INSERT INTO EnergyBill (site_id, month, usage_kwh, demand_kw, amount_krw)
            VALUES (?, ?, ?, ?, ?)
        """, (site_id, b[0], b[1], b[2], b[3]))
        
    # 태양광 시나리오 추가
    cursor.execute("""
        INSERT INTO SolarScenario (site_id, scenario_name, available_area, effective_area_ratio, area_per_kw, 
                                   daily_generation_hours, expected_capacity_kw, annual_generation_kwh, 
                                   expected_annual_benefit, facility_burden_note)
        VALUES (?, '기본 태양광 검토', 5000.0, 0.7, 7.0, 3.5, 500.0, 638750.0, 108587500.0, '슬래브 지붕 하중 보강 검토 필요, 체육관 지붕 방수 공사 병행 권장')
    """, (site_id,))
    
    # 리스크 검증 추가
    risks = [
        ('실제 절감액 미달', '높음', 'Power Planner 데이터 기반', '월간', 'ESCO 및 에너지 진단 전문 업체의 보증 계약 조건 확인 필요'),
        ('절감량 검증 불명확', '보통', 'Power Planner 데이터 기반', '월간', '한전 I-Smart 연동 데이터 확보 및 제3자 검증 절차 수립 필요'),
        ('유지보수 책임 불명확', '보통', '설비별 계측기 기반', '분기', '계약서 내 하자보수 범위(O&M) 명시 필요')
    ]
    for r in risks:
        cursor.execute("""
            INSERT INTO RiskVerification (site_id, risk_type, risk_level, baseline_method, verification_cycle, verification_note)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (site_id, r[0], r[1], r[2], r[3], r[4]))
        
    conn.commit()
    conn.close()
    return site_id

# 데이터베이스 자동 초기화
init_db()
