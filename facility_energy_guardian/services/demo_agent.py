import time
import os
import database
import services.energy_analysis as ea
import services.priority_analyzer as pa
import services.solar_calculator as sc
import services.risk_verification as rv
import services.report_generator as rg

class DemoAgent:
    def __init__(self):
        self.steps = [
            {
                "step": 1,
                "name": "샘플 데이터 로드 (load_sample_data)",
                "agent_msg": "한전 청구서 기반 12개월 전기요금 데이터를 불러왔습니다.",
                "action": self._step_load_data
            },
            {
                "step": 2,
                "name": "전기요금 현황 분석 (analyze_energy_bill)",
                "agent_msg": "연간 전기요금과 최대수요전력 발생월을 분석했습니다.",
                "action": self._step_analyze_bill
            },
            {
                "step": 3,
                "name": "절감 시나리오 도출 (calculate_saving_scenarios)",
                "agent_msg": "절감률 5%, 10%, 15%, 20% 시나리오를 계산했습니다.",
                "action": self._step_calc_scenarios
            },
            {
                "step": 4,
                "name": "건물 개선 우선순위 평가 (rank_building_priority)",
                "agent_msg": "개선 우선순위가 높은 건물 TOP 3를 선정했습니다.",
                "action": self._step_rank_buildings
            },
            {
                "step": 5,
                "name": "태양광 도입 검토 (calculate_solar_scenario)",
                "agent_msg": "태양광 설치 가능 면적을 기준으로 예상 설치용량을 계산했습니다.",
                "action": self._step_calc_solar
            },
            {
                "step": 6,
                "name": "절감 리스크 및 검증 방식 점검 (check_risk_and_verification)",
                "agent_msg": "실제 절감액 미달 가능성과 절감량 검증 방식을 점검했습니다.",
                "action": self._step_check_risk
            },
            {
                "step": 7,
                "name": "1페이지 보고서 자동 생성 (generate_one_page_report)",
                "agent_msg": "이사회/교육청 보고용 1페이지 요약서(Word, Excel)를 생성했습니다.",
                "action": self._step_generate_report
            }
        ]

    def _step_load_data(self, context):
        site_id = database.load_sample_data()
        context["site_id"] = site_id
        
        # 로드된 데이터 정보 조회
        conn = database.get_connection()
        site_name = conn.execute("SELECT site_name FROM Site WHERE id = ?", (site_id,)).fetchone()[0]
        building_count = conn.execute("SELECT COUNT(*) FROM Building WHERE site_id = ?", (site_id,)).fetchone()[0]
        bill_count = conn.execute("SELECT COUNT(*) FROM EnergyBill WHERE site_id = ?", (site_id,)).fetchone()[0]
        conn.close()
        
        return {
            "status": "success",
            "log": f"사업장 '{site_name}' 정보 등록 완료. 건물 {building_count}개 및 전기요금 이력 {bill_count}개월분 적재 완료.",
            "data": {
                "site_name": site_name,
                "building_count": building_count,
                "bill_count": bill_count
            }
        }

    def _step_analyze_bill(self, context):
        site_id = context.get("site_id")
        summary = ea.analyze_energy_bill(site_id)
        
        log_msg = (
            f"연간 총 사용량: {summary['total_usage']:,.0f} kWh, "
            f"연간 총 요금: {summary['total_amount']:,.0f} 원, "
            f"요금 피크월: {summary['max_amount_month']} ({summary['max_amount']:,.0f} 원), "
            f"부하 피크월: {summary['max_demand_month']} ({summary['max_demand']:,.1f} kW)"
        )
        return {
            "status": "success",
            "log": log_msg,
            "data": summary
        }

    def _step_calc_scenarios(self, context):
        site_id = context.get("site_id")
        scenarios = ea.calculate_saving_scenarios(site_id)
        
        log_msg = ", ".join([f"{s['rate_percent']}% 절감 시 연 {s['annual_saving']/10000:,.0f}만원" for s in scenarios])
        return {
            "status": "success",
            "log": f"목표 구간별 절감액 산출 완료: {log_msg}",
            "data": scenarios
        }

    def _step_rank_buildings(self, context):
        site_id = context.get("site_id")
        df_scored, rec_text = pa.rank_building_priority(site_id)
        
        top_3 = df_scored.head(3)['building_name'].tolist()
        log_msg = f"우선순위 분석 완료. TOP 3 건물: {', '.join(top_3)}"
        return {
            "status": "success",
            "log": log_msg,
            "data": {
                "table": df_scored[['rank', 'building_name', 'use_type', 'total_score']],
                "recommendation": rec_text
            }
        }

    def _step_calc_solar(self, context):
        site_id = context.get("site_id")
        solar_info = sc.get_solar_scenario(site_id)
        
        log_msg = (
            f"가용면적 {solar_info['available_area']:,}㎡ 기준, "
            f"예상 설치용량: {solar_info['expected_capacity_kw']:,.1f} kW, "
            f"연간 발전량: {solar_info['annual_generation_kwh']:,.0f} kWh, "
            f"연간 예상 수익: {solar_info['expected_annual_benefit']/10000:,.0f} 만원"
        )
        return {
            "status": "success",
            "log": log_msg,
            "data": solar_info
        }

    def _step_check_risk(self, context):
        site_id = context.get("site_id")
        risk_summary = rv.generate_risk_summary(site_id)
        
        # 간단 요약 로그
        risks = rv.get_risk_verifications(site_id)
        high_risk_count = len(risks[risks['risk_level'] == '높음'])
        log_msg = f"리스크 수준 점검 완료. '높음' 등급 항목 {high_risk_count}개 발견. 관리 대책 매핑 완료."
        
        return {
            "status": "success",
            "log": log_msg,
            "data": {
                "summary": risk_summary,
                "table": risks[['risk_type', 'risk_level', 'baseline_method', 'verification_cycle']]
            }
        }

    def _step_generate_report(self, context):
        site_id = context.get("site_id")
        
        # 보고서 저장 디렉토리 설정 (artifacts 디렉토리 또는 임시 디렉토리)
        # Streamlit 앱 실행 시 다운로드를 제공하기 위해 로컬 경로에 저장
        report_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "reports")
        os.makedirs(report_dir, exist_ok=True)
        
        docx_path = os.path.join(report_dir, f"Energy_Guardian_Report_{site_id}.docx")
        xlsx_path = os.path.join(report_dir, f"Energy_Guardian_Report_{site_id}.xlsx")
        
        rg.generate_docx_report(site_id, docx_path)
        rg.generate_xlsx_report(site_id, xlsx_path)
        
        context["docx_path"] = docx_path
        context["xlsx_path"] = xlsx_path
        
        log_msg = f"Word 파일({os.path.basename(docx_path)}) 및 Excel 파일({os.path.basename(xlsx_path)}) 저장 완료."
        return {
            "status": "success",
            "log": log_msg,
            "data": {
                "docx_path": docx_path,
                "xlsx_path": xlsx_path
            }
        }
