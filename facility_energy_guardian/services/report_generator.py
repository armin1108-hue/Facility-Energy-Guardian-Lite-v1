import os
import datetime
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

import pandas as pd
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

from database import get_connection
import services.energy_analysis as ea
import services.priority_analyzer as pa
import services.solar_calculator as sc
import services.risk_verification as rv

# Docx XML 조작 헬퍼 함수
def set_cell_background(cell, hex_color):
    shading_xml = f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>'
    cell._tc.get_or_add_tcPr().append(parse_xml(shading_xml))

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('w:top', top), ('w:bottom', bottom), ('w:left', left), ('w:right', right)]:
        node = OxmlElement(m)
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def set_cell_border(cell, **kwargs):
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = OxmlElement('w:tcBorders')
    for border_name in ['top', 'left', 'bottom', 'right', 'insideH', 'insideV']:
        if border_name in kwargs:
            edge = OxmlElement(f'w:{border_name}')
            for key, val in kwargs[border_name].items():
                edge.set(qn(f'w:{key}'), str(val))
            tcBorders.append(edge)
    tcPr.append(tcBorders)

def add_styled_heading(doc, text, level_color="1E3A8A", size=14, space_before=12, space_after=6):
    """보고서 규격에 맞게 폰트와 간격이 조정된 제목 문단을 추가합니다."""
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    run = p.add_run(text)
    run.font.name = '맑은 고딕'
    run.font.bold = True
    run.font.size = Pt(size)
    run.font.color.rgb = RGBColor.from_string(level_color)
    return p

def add_body_paragraph(doc, text, space_after=6, line_spacing=1.15, italic=False, color="333333"):
    """일반 본문 단락을 추가합니다."""
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = line_spacing
    run = p.add_run(text)
    run.font.name = '맑은 고딕'
    run.font.size = Pt(9.5)
    run.font.italic = italic
    run.font.color.rgb = RGBColor.from_string(color)
    return p

def generate_docx_report(site_id, output_path):
    """건물시설관리자가 최고의사결정자에게 보고하는 10페이지 분량의 종합 진단 보고서를 생성합니다."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM Site WHERE id = ?", (site_id,))
    site = cursor.fetchone()
    conn.close()
    
    if not site:
        return False
    
    # 분석 데이터 조회
    energy_summary = ea.analyze_energy_bill(site_id)
    scenarios = ea.calculate_saving_scenarios(site_id)
    buildings_scored, rec_text = pa.rank_building_priority(site_id)
    solar_info = sc.get_solar_scenario(site_id)
    risks = rv.get_risk_verifications(site_id)
    energy_bills = ea.get_energy_bills(site_id)
    
    doc = Document()
    
    # 기본 페이지 여백 설정 (A4 표준 여백: 1인치 = 2.54cm)
    for section in doc.sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)
        
    border_gray = {"sz": 4, "val": "single", "color": "D1D5DB"}
    
    # ----------------------------------------------------
    # PAGE 1: 표지 (Cover Page)
    # ----------------------------------------------------
    for _ in range(5):
        doc.add_paragraph() # 상단 여백 확보
        
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_after = Pt(12)
    run_title = p_title.add_run("에너지 비용 분석 및 효율화\n정밀 진단 종합 보고서")
    run_title.font.name = '맑은 고딕'
    run_title.font.size = Pt(26)
    run_title.font.bold = True
    run_title.font.color.rgb = RGBColor(30, 58, 138) # Deep Blue
    
    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_after = Pt(150) # 넓은 여백
    run_sub = p_sub.add_run("시설 전력 사용 패턴 분석 및 신재생에너지(태양광) 도입 타당성 검토")
    run_sub.font.name = '맑은 고딕'
    run_sub.font.size = Pt(12)
    run_sub.font.color.rgb = RGBColor(107, 114, 128)
    
    # 표지 하단 정보 표 (2행 2열)
    table_cover = doc.add_table(rows=4, cols=2)
    table_cover.alignment = WD_TABLE_ALIGNMENT.CENTER
    table_cover.autofit = False
    
    cover_data = [
        ("제 출 처", site['report_target']),
        ("진단 대상", site['site_name']),
        ("제 출 자", f"건물시설관리팀장 {site['manager_name']}"),
        ("제출 일자", datetime.date.today().strftime('%Y년 %m월 %d일'))
    ]
    
    for idx, (label, val) in enumerate(cover_data):
        row = table_cover.rows[idx]
        row.cells[0].width = Inches(1.5)
        row.cells[1].width = Inches(3.5)
        
        row.cells[0].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.RIGHT
        row.cells[1].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.LEFT
        
        run_lbl = row.cells[0].paragraphs[0].add_run(f"■ {label} :  ")
        run_lbl.font.bold = True
        run_lbl.font.size = Pt(10)
        
        run_val = row.cells[1].paragraphs[0].add_run(val)
        run_val.font.size = Pt(10)
        
        set_cell_margins(row.cells[0], top=100, bottom=100)
        set_cell_margins(row.cells[1], top=100, bottom=100)
        
    doc.add_page_break()
    
    # ----------------------------------------------------
    # PAGE 2: Executive Summary (목차 및 요약서)
    # ----------------------------------------------------
    add_styled_heading(doc, "Executive Summary (요약 및 목차)", size=18, space_before=10)
    
    add_body_paragraph(doc, "본 보고서는 시설의 지속 가능한 경영과 기후위기 대응을 위한 전력 비용 절감 및 인프라 개선방안을 담은 최고의사결정자 보고용 종합 진단서입니다.", space_after=12)
    
    # 핵심 요약 박스
    summary_box = doc.add_table(rows=1, cols=1)
    summary_box.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = summary_box.rows[0].cells[0]
    cell.width = Inches(6.5)
    set_cell_background(cell, "F9FAF8")
    set_cell_margins(cell, top=200, bottom=200, left=200, right=200)
    set_cell_border(cell, left={"sz": 12, "val": "single", "color": "1E3A8A"}) # 두꺼운 파란 왼쪽 테두리
    
    sb_p = cell.paragraphs[0]
    sb_p.paragraph_format.line_spacing = 1.3
    sb_run = sb_p.add_run(
        "■ 핵심 진단 요약:\n"
        f"1. 대상 시설: {site['site_name']} ({site['site_type']})\n"
        f"2. 연간 전력 요금: 총 {energy_summary['total_amount']/1000000:,.1f} 백만원 발생 (연 사용량 {energy_summary['total_usage']:,.0f} kWh)\n"
        f"3. 10% 표준 절감 목표 수립 시: 연간 약 {next((s['annual_saving'] for s in scenarios if s['rate_percent'] == 10), 0)/10000:,.0f} 만원 비용 감축 및 5개년 누적 {next((s['five_year_saving'] for s in scenarios if s['rate_percent'] == 10), 0)/1000000:,.1f} 백만원 편익 실현 가능.\n"
        f"4. 에너지 개선 1순위 대상: '{buildings_scored.iloc[0]['building_name'] if not buildings_scored.empty else '-'}' 건물 선정 (종합 평가점수 {buildings_scored.iloc[0]['total_score'] if not buildings_scored.empty else 0}점).\n"
        f"5. 태양광 발전 시뮬레이션: 유효면적 대비 {solar_info['expected_capacity_kw'] if solar_info else 0:,.1f} kW 도입 시 연간 약 {solar_info['expected_annual_benefit']/10000 if solar_info else 0:,.0f} 만원의 추가 수익/대체 이익 창출 전망."
    )
    sb_run.font.size = Pt(9)
    sb_run.font.color.rgb = RGBColor(31, 41, 55)
    
    doc.add_paragraph() # 간격
    add_styled_heading(doc, "보고서 목차 구성 안내", size=12, space_before=15)
    
    toc_items = [
        "1장. 시설 개요 및 관리 범위",
        "2장. 전력 요금 및 사용량 현황 분석",
        "3장. 에너지 비용 절감 시나리오 및 경제성 평가",
        "4장. 건물별 효율 개선 우선순위 스코어링",
        "5장. 우선순위 TOP 3 건물 상세 분석",
        "6장. 신재생에너지(태양광) 도입 타당성 모의",
        "7장. 에너지 효율화 사업(ESCO) 도입 리스크 진단",
        "8장. 성과 검증(M&V) 설계 및 후속 로드맵"
    ]
    for idx, item in enumerate(toc_items):
        add_body_paragraph(doc, f"• {item} ------------------------------------------------------------- Page {idx + 3}", space_after=4, color="4B5563")
        
    doc.add_page_break()
    
    # ----------------------------------------------------
    # PAGE 3: 1장. 시설 개요 및 관리 범위
    # ----------------------------------------------------
    add_styled_heading(doc, "1장. 시설 개요 및 관리 범위", size=14)
    
    add_body_paragraph(
        doc, 
        f"본 장에서는 진단 대상인 '{site['site_name']}'의 기본적인 시설 명세 및 관리 범위를 정의합니다. "
        "시설의 용도 및 면적 요소는 전력 소비 규모와 태양광 유효 부지 산정에 있어 가장 기초적인 물리 변수로 작용합니다.", 
        space_after=12
    )
    
    add_styled_heading(doc, "1.1 대상 시설 물리적 정보 명세", size=11, space_before=10)
    
    table_spec = doc.add_table(rows=4, cols=2)
    table_spec.alignment = WD_TABLE_ALIGNMENT.CENTER
    
    spec_data = [
        ("시설명 / 유형", f"{site['site_name']} / {site['site_type']}"),
        ("소재지 주소", site['address']),
        ("시설 관리자", f"{site['manager_name']} (연락처: {site['manager_phone']})"),
        ("최종 보고 대상", site['report_target'])
    ]
    for idx, (label, val) in enumerate(spec_data):
        row = table_spec.rows[idx]
        row.cells[0].text = label
        row.cells[1].text = val
        set_cell_background(row.cells[0], "F3F4F6")
        set_cell_margins(row.cells[0], top=80, bottom=80)
        set_cell_margins(row.cells[1], top=80, bottom=80)
        row.cells[0].paragraphs[0].runs[0].font.bold = True
        set_cell_border(row.cells[0], top=border_gray, bottom=border_gray, left=border_gray, right=border_gray)
        set_cell_border(row.cells[1], top=border_gray, bottom=border_gray, left=border_gray, right=border_gray)
        
    add_body_paragraph(
        doc,
        "\n* 관리 범위 정의: 본 시설은 복수의 교육연구 및 체육 인프라동으로 구성되어 있어, 전력 메인 수전설비로부터 "
        "각 분전반으로 에너지가 다중 배분되는 특성을 가집니다. 따라서 개별 동별로 노후도 및 사용 기여도를 "
        "계량화하여 종합적인 관리망을 구축하는 것이 본 효율화 사업의 궁극적인 지향점입니다.",
        space_after=8,
        italic=True,
        color="6B7280"
    )
    
    doc.add_page_break()
    
    # ----------------------------------------------------
    # PAGE 4: 2장. 전력 요금 및 사용량 현황 분석
    # ----------------------------------------------------
    add_styled_heading(doc, "2장. 전력 요금 및 사용량 현황 분석", size=14)
    
    add_body_paragraph(
        doc, 
        f"최근 12개월간 '{site['site_name']}'에서 발생한 한전 청구서 기반의 전력 사용 패턴을 정밀 진단한 결과입니다. "
        "여름철 및 겨울철 냉난방 부하 가동 시기의 피크 전력 제어가 비용 절감의 임계 경로입니다.",
        space_after=12
    )
    
    # 통계 텍스트
    p_stat = doc.add_paragraph()
    p_stat.paragraph_format.line_spacing = 1.2
    run_stat = p_stat.add_run(
        f"■ 전력 사용 핵심 분석 지표:\n"
        f"• 연간 누적 사용량: {energy_summary['total_usage']:,.0f} kWh\n"
        f"• 연간 누적 요금: {energy_summary['total_amount']:,.0f} 원\n"
        f"• 월평균 요금: {energy_summary['avg_amount']:,.0f} 원\n"
        f"• 최대 청구 요금월: {energy_summary['max_amount_month']} ({energy_summary['max_amount']:,.0f} 원 발생)\n"
        f"• 최대 수요전력 피크월: {energy_summary['max_demand_month']} ({energy_summary['max_demand']:,.1f} kW 기록)"
    )
    run_stat.font.size = Pt(9.5)
    run_stat.font.bold = True
    
    add_styled_heading(doc, "2.1 월별 전력 청구 데이터 요약", size=11, space_before=10)
    
    # 12개월 요약 테이블 작성 (공간 확보를 위해 압축하여 6개월씩 양 옆으로 놓거나 행을 간결하게 구성)
    table_bill = doc.add_table(rows=1, cols=4)
    table_bill.alignment = WD_TABLE_ALIGNMENT.CENTER
    
    b_hdrs = ["연월", "사용량 (kWh)", "최대수요 (kW)", "청구금액 (원)"]
    for idx, text in enumerate(b_hdrs):
        table_bill.rows[0].cells[idx].text = text
        set_cell_background(table_bill.rows[0].cells[idx], "1E3A8A")
        table_bill.rows[0].cells[idx].paragraphs[0].runs[0].font.bold = True
        table_bill.rows[0].cells[idx].paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255)
        table_bill.rows[0].cells[idx].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_border(table_bill.rows[0].cells[idx], top=border_gray, bottom=border_gray, left=border_gray, right=border_gray)
        
    for idx, row_bill in energy_bills.iterrows():
        row_cells = table_bill.add_row().cells
        data_bill = [
            row_bill['month'],
            f"{row_bill['usage_kwh']:,.0f}",
            f"{row_bill['demand_kw']:,.1f}",
            f"{row_bill['amount_krw']:,.0f}"
        ]
        for c_idx, val_b in enumerate(data_bill):
            row_cells[c_idx].text = val_b
            row_cells[c_idx].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER if c_idx == 0 else WD_ALIGN_PARAGRAPH.RIGHT
            set_cell_margins(row_cells[c_idx], top=40, bottom=40)
            set_cell_border(row_cells[c_idx], top=border_gray, bottom=border_gray, left=border_gray, right=border_gray)
            
    doc.add_page_break()
    
    # ----------------------------------------------------
    # PAGE 5: 3장. 에너지 비용 절감 시나리오 및 경제성 평가
    # ----------------------------------------------------
    add_styled_heading(doc, "3장. 에너지 비용 절감 시나리오 및 경제성 평가", size=14)
    
    add_body_paragraph(
        doc, 
        "본 장에서는 수립 가능한 4개 전력 절감 시나리오별 경제적 파급 효과를 모의합니다. "
        "ESCO(에너지절감 전문기업) 계약 추진 시, 표준 목표치로 제안되는 10% 절감 시나리오의 투자 회수 가치가 가장 합리적입니다.",
        space_after=12
    )
    
    # 절감 시나리오 테이블
    table_sc = doc.add_table(rows=1, cols=4)
    table_sc.alignment = WD_TABLE_ALIGNMENT.CENTER
    
    sc_hdrs = ["목표 절감률", "월평균 절감 기대액", "연간 예상 절감액", "5개년 누적 절감액"]
    for idx, text in enumerate(sc_hdrs):
        table_sc.rows[0].cells[idx].text = text
        set_cell_background(table_sc.rows[0].cells[idx], "1E3A8A")
        table_sc.rows[0].cells[idx].paragraphs[0].runs[0].font.bold = True
        table_sc.rows[0].cells[idx].paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255)
        table_sc.rows[0].cells[idx].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_border(table_sc.rows[0].cells[idx], top=border_gray, bottom=border_gray, left=border_gray, right=border_gray)
        
    for sc_item in scenarios:
        row_cells = table_sc.add_row().cells
        data_sc = [
            f"{sc_item['rate_percent']}% 절감",
            f"{sc_item['monthly_saving']:,.0f} 원",
            f"{sc_item['annual_saving']:,.0f} 원",
            f"{sc_item['five_year_saving']:,.0f} 원"
        ]
        for c_idx, val_s in enumerate(data_sc):
            row_cells[c_idx].text = val_s
            row_cells[c_idx].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER if c_idx == 0 else WD_ALIGN_PARAGRAPH.RIGHT
            set_cell_margins(row_cells[c_idx], top=60, bottom=60)
            set_cell_border(row_cells[c_idx], top=border_gray, bottom=border_gray, left=border_gray, right=border_gray)
            
    doc.add_paragraph()
    add_styled_heading(doc, "3.1 재무 의사결정 의견", size=11, space_before=10)
    add_body_paragraph(
        doc,
        "현행 수전 계약 전력과 최대 피크치를 정밀 튜닝하여 10% 절감 달성 시, 5개년 누적으로 "
        f"약 {next((s['five_year_saving'] for s in scenarios if s['rate_percent'] == 10), 0)/1000000:,.1f} 백만원에 달하는 "
        "순 절감 편익이 실현됩니다. 이는 초기 설비 교체 비용을 충분히 회수하고도 남는 규모로 판단됩니다.",
        space_after=8
    )
    
    doc.add_page_break()
    
    # ----------------------------------------------------
    # PAGE 6: 4장. 건물별 효율 개선 우선순위 스코어링
    # ----------------------------------------------------
    add_styled_heading(doc, "4장. 건물별 효율 개선 우선순위 스코어링", size=14)
    
    add_body_paragraph(
        doc, 
        "시설 내부의 건물별로 물리적 구조와 에너지 비용 사용 비중을 융합하여 종합 가중치 평가 모델을 구축하였습니다. "
        "이를 통해 한정된 예산을 우선적으로 투입할 고효율 타겟 건물을 선별합니다.",
        space_after=12
    )
    
    add_styled_heading(doc, "4.1 종합 스코어링 매트릭스 도출 결과", size=11, space_before=10)
    
    table_rank = doc.add_table(rows=1, cols=6)
    table_rank.alignment = WD_TABLE_ALIGNMENT.CENTER
    
    r_hdrs = ["순위", "건물명", "용도", "전기비중(40%)", "태양광잠재(25%)", "종합점수 (100)"]
    for idx, text in enumerate(r_hdrs):
        table_rank.rows[0].cells[idx].text = text
        set_cell_background(table_rank.rows[0].cells[idx], "1E3A8A")
        table_rank.rows[0].cells[idx].paragraphs[0].runs[0].font.bold = True
        table_rank.rows[0].cells[idx].paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255)
        table_rank.rows[0].cells[idx].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_border(table_rank.rows[0].cells[idx], top=border_gray, bottom=border_gray, left=border_gray, right=border_gray)
        
    for idx, row_b in buildings_scored.iterrows():
        row_cells = table_rank.add_row().cells
        data_b = [
            f"제 {idx+1}위",
            row_b['building_name'],
            row_b['use_type'],
            f"{row_b['annual_energy_cost_share']}%",
            f"{row_b['solar_potential_score']:.0f}점",
            f"{row_b['total_score']:.2f}점"
        ]
        for c_idx, val_b in enumerate(data_b):
            row_cells[c_idx].text = val_b
            row_cells[c_idx].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
            set_cell_margins(row_cells[c_idx], top=60, bottom=60)
            set_cell_border(row_cells[c_idx], top=border_gray, bottom=border_gray, left=border_gray, right=border_gray)
            
    doc.add_paragraph()
    add_body_paragraph(
        doc,
        "※ 가중치 공식 해설:\n"
        "• 전기비중(40%): 에너지 지출 기여도가 높을수록 개선 시 회수 효과 극대화.\n"
        "• 태양광잠재력(25%): 옥상 슬래브 면적과 모듈 방위각을 기반으로 한 신재생 적용 가치.\n"
        "• 시설부담 역점수(20%): 하중 안전성 및 민원 발생도 역산 처리 (낮을수록 점수 가산).\n"
        "• 자료준비성(15%): 과거 전력 계측 도면 및 i-Smart 확보 상태.",
        space_after=8,
        italic=True,
        color="4B5563"
    )
    
    doc.add_page_break()
    
    # ----------------------------------------------------
    # PAGE 7: 5장. 우선순위 TOP 3 건물 상세 분석
    # ----------------------------------------------------
    add_styled_heading(doc, "5장. 우선순위 TOP 3 건물 상세 분석", size=14)
    
    add_body_paragraph(
        doc, 
        "앞선 가중치 분석을 기반으로 선별된 3개 주요 개선 대상 동에 대한 건물시설관리 관점의 세부 분석 정보 및 추천 실행안입니다.",
        space_after=12
    )
    
    if not buildings_scored.empty:
        top_3 = buildings_scored.head(3)
        for idx, row in top_3.iterrows():
            add_styled_heading(doc, f"5.{idx+1} [우선순위 제 {idx+1}위] : {row['building_name']}동", size=11, space_before=10)
            
            b_text = (
                f"- 건물 용도: {row['use_type']}  |  연면적: {row['floor_area']:,} ㎡  |  지붕 면적: {row['roof_area']:,} ㎡\n"
                f"- 전기 비용 기여율: {row['annual_energy_cost_share']}%  |  자료 준비도: {row['data_readiness_score']}점\n"
                f"- 시설 개선 부담 등급: {row['facility_burden_score']}점 (100점에 가까울수록 공사 리스크 높음)\n"
                f"- 관리팀 소견: 본 건물은 비용 규모 측면에서 기여도가 높으며, 고효율 냉난방 인버터 모터 전력 제어 장치 "
                "도입과 옥상 방수 공사와 연계한 친환경 고반사 도료(Cool Roof) 시공 시 비용 효율성이 타 건물 대비 비약적으로 뛰어납니다."
            )
            add_body_paragraph(doc, b_text, space_after=8)
    else:
        add_body_paragraph(doc, "등록된 건물 데이터가 없어 상세 분석을 수행할 수 없습니다.", space_after=8)
        
    doc.add_page_break()
    
    # ----------------------------------------------------
    # PAGE 8: 6장. 신재생에너지(태양광) 도입 타당성 모의
    # ----------------------------------------------------
    add_styled_heading(doc, "6장. 신재생에너지(태양광) 도입 타당성 모의", size=14)
    
    add_body_paragraph(
        doc, 
        "시설 내 유휴 지붕 및 옥상 공간을 활용한 태양광 발전설비 설치를 시뮬레이션한 결과입니다. "
        "탄소중립 기조 달성과 전력 피크 요금 대체를 위한 필수 신공법 적용 타당성을 검토합니다.",
        space_after=12
    )
    
    add_styled_heading(doc, "6.1 태양광 설비 예측 수치", size=11, space_before=10)
    
    table_sol = doc.add_table(rows=5, cols=2)
    table_sol.alignment = WD_TABLE_ALIGNMENT.CENTER
    
    if solar_info:
        sol_data = [
            ("검토 시나리오명", solar_info['scenario_name']),
            ("총 가용면적 (유효면적 비율)", f"{solar_info['available_area']:,} ㎡ ({int(solar_info['effective_area_ratio']*100)}% 유효)"),
            ("예상 발전 설비 용량 (kW)", f"{solar_info['expected_capacity_kw']:,.1f} kW"),
            ("연간 예상 총 발전량 (kWh)", f"{solar_info['annual_generation_kwh']:,.0f} kWh"),
            ("연간 기대 혜택 / 비용 절감액", f"{solar_info['expected_annual_benefit']:,.0f} 원")
        ]
        solar_note = solar_info['facility_burden_note']
    else:
        sol_data = [("태양광 시나리오", "데이터 미등록")] * 5
        solar_note = "특이사항 없음"
        
    for idx, (label, val) in enumerate(sol_data):
        row = table_sol.rows[idx]
        row.cells[0].text = label
        row.cells[1].text = val
        set_cell_background(row.cells[0], "F3F4F6")
        set_cell_margins(row.cells[0], top=80, bottom=80)
        set_cell_margins(row.cells[1], top=80, bottom=80)
        row.cells[0].paragraphs[0].runs[0].font.bold = True
        set_cell_border(row.cells[0], top=border_gray, bottom=border_gray, left=border_gray, right=border_gray)
        set_cell_border(row.cells[1], top=border_gray, bottom=border_gray, left=border_gray, right=border_gray)
        
    add_styled_heading(doc, "6.2 구조 안전성 및 시설 실제 부담 사항", size=11, space_before=12)
    
    # 핑크빛 특이사항 알림 박스
    note_box = doc.add_table(rows=1, cols=1)
    note_box.alignment = WD_TABLE_ALIGNMENT.CENTER
    c_note = note_box.rows[0].cells[0]
    c_note.width = Inches(6.5)
    set_cell_background(c_note, "FFF1F2")
    set_cell_margins(c_note, top=120, bottom=120, left=150, right=150)
    set_cell_border(c_note, left={"sz": 12, "val": "single", "color": "DC2626"})
    
    nb_p = c_note.paragraphs[0]
    nb_run = nb_p.add_run(f"🚨 시설 관리팀 실제 안전 진단 메모:\n{solar_note}")
    nb_run.font.size = Pt(9)
    nb_run.font.color.rgb = RGBColor(157, 23, 77)
    
    doc.add_page_break()
    
    # ----------------------------------------------------
    # PAGE 9: 7장. 에너지 효율화 사업(ESCO) 도입 리스크 진단
    # ----------------------------------------------------
    add_styled_heading(doc, "7장. 에너지 효율화 사업(ESCO) 도입 리스크 진단", size=14)
    
    add_body_paragraph(
        doc, 
        "에너지 비용 절감 보증계약(ESCO) 및 대규모 설비 개보수 진행 시 발생 가능한 사업적 리스크를 진단하고 "
        "사전 보완 대책을 강구함으로써 최고의사결정자의 관리 부담을 제거합니다.",
        space_after=12
    )
    
    add_styled_heading(doc, "7.1 5대 핵심 리스크 진단 매트릭스", size=11, space_before=10)
    
    table_risk = doc.add_table(rows=1, cols=4)
    table_risk.alignment = WD_TABLE_ALIGNMENT.CENTER
    
    r_hdrs = ["리스크 항목", "위험수준", "적용 검증방식", "보완 관리 대책 및 대응방안"]
    for idx, text in enumerate(r_hdrs):
        table_risk.rows[0].cells[idx].text = text
        set_cell_background(table_risk.rows[0].cells[idx], "1E3A8A")
        table_risk.rows[0].cells[idx].paragraphs[0].runs[0].font.bold = True
        table_risk.rows[0].cells[idx].paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255)
        table_risk.rows[0].cells[idx].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_border(table_risk.rows[0].cells[idx], top=border_gray, bottom=border_gray, left=border_gray, right=border_gray)
        
    if not risks.empty:
        for idx, row_r in risks.iterrows():
            row_cells = table_risk.add_row().cells
            data_r = [
                row_r['risk_type'],
                row_r['risk_level'],
                row_r['baseline_method'],
                row_r['verification_note']
            ]
            for c_idx, val_r in enumerate(data_r):
                row_cells[c_idx].text = val_r
                set_cell_margins(row_cells[c_idx], top=60, bottom=60)
                set_cell_border(row_cells[c_idx], top=border_gray, bottom=border_gray, left=border_gray, right=border_gray)
                if c_idx == 1:
                    row_cells[c_idx].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
                    if val_r == '높음':
                        row_cells[c_idx].paragraphs[0].runs[0].font.bold = True
                        row_cells[c_idx].paragraphs[0].runs[0].font.color.rgb = RGBColor(220, 38, 38)
                else:
                    row_cells[c_idx].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.LEFT
    else:
        row_cells = table_risk.add_row().cells
        for c_idx, text in enumerate(["진단 데이터 없음", "-", "-", "-"]):
            row_cells[c_idx].text = text
            set_cell_border(row_cells[c_idx], top=border_gray, bottom=border_gray, left=border_gray, right=border_gray)
            
    doc.add_page_break()
    
    # ----------------------------------------------------
    # PAGE 10: 8장. 성과 검증(M&V) 설계 및 후속 로드맵
    # ----------------------------------------------------
    add_styled_heading(doc, "8장. 성과 검증(M&V) 설계 및 후속 로드맵", size=14)
    
    add_body_paragraph(
        doc, 
        "마지막 단계로, 효율화 사업 이후 발생한 전력 요금 절감분을 객관적으로 측정하기 위한 성과검증(M&V) 체계 설계와 "
        "향후 최고의사결정회의 승인 일정에 따른 추진 마일스톤을 제안합니다.",
        space_after=12
    )
    
    add_styled_heading(doc, "8.1 성과검증 표준 절차 수립", size=11, space_before=10)
    
    mv_text = (
        "• 검증 베이스라인 기준: 사업 추진 직전 12개월간의 에너지 사용량 평균치를 기준으로 설정합니다.\n"
        "• 외부 변수 보정: 외부 기온 변동(냉난방 도일수) 및 건물 가동 인원수의 급격한 변화가 감지될 시 M&V 표준 보정 공식을 적용합니다.\n"
        "• 검증 데이터 수집 도구: 한전 i-Smart API 및 사설 전력 계측기 측정값 간 교차 상호 검증 체계를 수립합니다."
    )
    add_body_paragraph(doc, mv_text, space_after=12)
    
    add_styled_heading(doc, "8.2 향후 추진 로드맵 일정", size=11, space_before=12)
    
    # 8.2 마일스톤 테이블
    table_roadmap = doc.add_table(rows=5, cols=3)
    table_roadmap.alignment = WD_TABLE_ALIGNMENT.CENTER
    
    roadmap_hdrs = ["구분 단계", "주요 마일스톤 업무", "추진 예정 일정"]
    for idx, text in enumerate(roadmap_hdrs):
        table_roadmap.rows[0].cells[idx].text = text
        set_cell_background(table_roadmap.rows[0].cells[idx], "1E3A8A")
        table_roadmap.rows[0].cells[idx].paragraphs[0].runs[0].font.bold = True
        table_roadmap.rows[0].cells[idx].paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255)
        table_roadmap.rows[0].cells[idx].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_border(table_roadmap.rows[0].cells[idx], top=border_gray, bottom=border_gray, left=border_gray, right=border_gray)
        
    milestones = [
        ("1단계", "본 정밀 보고서 최고의사결정기구(이사회/교육청) 제출 및 결재 승인", "D-Day ~ D+10"),
        ("2단계", "우선순위 1위 대상 건물 정밀 실사 및 외주 ESCO 파트너 입찰 공고", "D+15 ~ D+30"),
        ("3단계", "태양광 유효 부지 하중 강도 안전 보강 시공 및 패널 인프라 구축", "D+45 ~ D+75"),
        ("4단계", "한전 i-Smart 계측 실시간 대시보드 구축 및 분기별 M&V 평가 개시", "D+90 ~ 지속")
    ]
    for idx, (step, task, sched) in enumerate(milestones):
        row = table_roadmap.rows[idx+1]
        row.cells[0].text = step
        row.cells[1].text = task
        row.cells[2].text = sched
        row.cells[0].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        row.cells[2].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_margins(row.cells[0], top=60, bottom=60)
        set_cell_margins(row.cells[1], top=60, bottom=60)
        set_cell_margins(row.cells[2], top=60, bottom=60)
        set_cell_border(row.cells[0], top=border_gray, bottom=border_gray, left=border_gray, right=border_gray)
        set_cell_border(row.cells[1], top=border_gray, bottom=border_gray, left=border_gray, right=border_gray)
        set_cell_border(row.cells[2], top=border_gray, bottom=border_gray, left=border_gray, right=border_gray)
        
    doc.add_paragraph()
    add_body_paragraph(
        doc,
        "위와 같이 보고서를 제출하오니 의사결정 시 참고하여 주시기 바랍니다.  - 건물시설관리단 배상",
        space_after=6,
        italic=True,
        color="1E3A8A"
    )
    
    doc.save(output_path)
    return True

def generate_xlsx_report(site_id, output_path):
    """(이전과 동일하게 다중 탭을 지원하는 정밀 엑셀 진단 보고서를 생성합니다.)"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM Site WHERE id = ?", (site_id,))
    site = cursor.fetchone()
    conn.close()
    
    if not site:
        return False
        
    energy_summary = ea.analyze_energy_bill(site_id)
    scenarios = ea.calculate_saving_scenarios(site_id)
    buildings_scored, _ = pa.rank_building_priority(site_id)
    solar_info = sc.get_solar_scenario(site_id)
    risks = rv.get_risk_verifications(site_id)
    energy_bills = ea.get_energy_bills(site_id)
    
    wb = openpyxl.Workbook()
    ws1 = wb.active
    ws1.title = "종합 요약"
    
    font_title = Font(name="맑은 고딕", size=16, bold=True, color="09090B")
    font_section = Font(name="맑은 고딕", size=12, bold=True, color="2563EB")
    font_header = Font(name="맑은 고딕", size=10, bold=True, color="FFFFFF")
    font_data = Font(name="맑은 고딕", size=10, color="333333")
    font_bold_data = Font(name="맑은 고딕", size=10, bold=True, color="333333")
    
    fill_header = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
    fill_zebra = PatternFill(start_color="F3F4F6", end_color="F3F4F6", fill_type="solid")
    
    border_thin = Border(
        left=Side(style='thin', color='D1D5DB'),
        right=Side(style='thin', color='D1D5DB'),
        top=Side(style='thin', color='D1D5DB'),
        bottom=Side(style='thin', color='D1D5DB')
    )
    
    align_center = Alignment(horizontal="center", vertical="center")
    align_left = Alignment(horizontal="left", vertical="center")
    align_right = Alignment(horizontal="right", vertical="center")
    
    # 타이틀
    ws1.merge_cells("A1:E1")
    ws1["A1"] = f"{site['site_name']} 에너지 진단 보고서 요약"
    ws1["A1"].font = font_title
    ws1["A1"].alignment = align_center
    ws1.row_dimensions[1].height = 40
    
    # 1. 기본 개요
    ws1["A3"] = "1. 대상 시설 개요"
    ws1["A3"].font = font_section
    
    ws1.append(["구분", "내용", "", "에너지 지표", "가치"])
    ws1.merge_cells("B4:C4")
    ws1.append(["사업장명", site['site_name'], "", "연간 총 사용량", f"{energy_summary['total_usage']:,.0f} kWh"])
    ws1.merge_cells("B5:C5")
    ws1.append(["유형 및 보고대상", f"{site['site_type']} ({site['report_target']})", "", "연간 총 전기요금", f"{energy_summary['total_amount']:,.0f} 원"])
    ws1.merge_cells("B6:C6")
    ws1.append(["관리소재지", site['address'], "", "월평균 요금", f"{energy_summary['avg_amount']:,.0f} 원"])
    ws1.merge_cells("B7:C7")
    ws1.append(["담당자 연락처", f"{site['manager_name']} ({site['manager_phone']})", "", "최대 피크 부하월", f"{energy_summary['max_demand_month']} ({energy_summary['max_demand']:,.1f} kW)"])
    ws1.merge_cells("B8:C8")
    
    for r in range(4, 9):
        ws1.row_dimensions[r].height = 22
        for col_idx in [1, 2, 3, 4, 5]:
            cell = ws1.cell(row=r, column=col_idx)
            cell.font = font_bold_data if r == 4 else font_data
            cell.border = border_thin
            if col_idx in [1, 4]:
                cell.alignment = align_center
                if r == 4:
                    cell.fill = fill_header
                    cell.font = font_header
                else:
                    cell.fill = fill_zebra
            elif col_idx in [2, 3, 5]:
                cell.alignment = align_left
                if r == 4:
                    cell.fill = fill_header
                    cell.font = font_header
                    cell.alignment = align_center
                    
    # 2. 절감 시나리오
    ws1["A10"] = "2. 절감 목표 시나리오"
    ws1["A10"].font = font_section
    
    sc_headers = ["목표 절감률", "월평균 예상 절감액", "연간 예상 절감액", "5개년 누적 절감액", "비고"]
    ws1.append(sc_headers)
    for sc_item in scenarios:
        ws1.append([
            f"{sc_item['rate_percent']}% 절감",
            sc_item['monthly_saving'],
            sc_item['annual_saving'],
            sc_item['five_year_saving'],
            "-"
        ])
        
    for r in range(11, 16):
        ws1.row_dimensions[r].height = 22
        for col_idx in range(1, 6):
            cell = ws1.cell(row=r, column=col_idx)
            cell.border = border_thin
            if r == 11:
                cell.fill = fill_header
                cell.font = font_header
                cell.alignment = align_center
            else:
                cell.font = font_data
                if col_idx == 1:
                    cell.alignment = align_center
                    cell.fill = fill_zebra
                elif col_idx in [2, 3, 4]:
                    cell.alignment = align_right
                    cell.number_format = '#,##0'
                else:
                    cell.alignment = align_center
                    
    # 3. 태양광 및 리스크
    ws1["A17"] = "3. 신재생에너지(태양광) 및 리스크 현황"
    ws1["A17"].font = font_section
    
    ws1.append(["태양광 항목", "분석 결과", "", "핵심 리스크 구분", "위험도 및 조치사항"])
    ws1.merge_cells("B18:C18")
    
    if solar_info:
        solar_rows = [
            ("가용 면적 (유효율)", f"{solar_info['available_area']:,} ㎡ ({int(solar_info['effective_area_ratio']*100)}%)"),
            ("예상 설치 용량", f"{solar_info['expected_capacity_kw']:,.1f} kW"),
            ("연간 예상 발전량", f"{solar_info['annual_generation_kwh']:,.0f} kWh"),
            ("연간 기대 수익", f"{solar_info['expected_annual_benefit']:,.0f} 원")
        ]
    else:
        solar_rows = [("가용 면적", "-"), ("예상 용량", "-"), ("연간 발전량", "-"), ("연간 기대 수익", "-")]
        
    risk_list = risks.to_dict('records') if not risks.empty else []
    
    for idx in range(4):
        s_item = solar_rows[idx]
        r_item = risk_list[idx] if idx < len(risk_list) else {"risk_type": "-", "risk_level": "-", "verification_note": "-"}
        ws1.append([
            s_item[0], s_item[1], "",
            f"{r_item['risk_type']} ({r_item['risk_level']})",
            r_item['verification_note']
        ])
        ws1.merge_cells(f"B{19+idx}:C{19+idx}")
        
    for r in range(18, 23):
        ws1.row_dimensions[r].height = 22
        for col_idx in [1, 2, 3, 4, 5]:
            cell = ws1.cell(row=r, column=col_idx)
            cell.border = border_thin
            if r == 18:
                cell.fill = fill_header
                cell.font = font_header
                cell.alignment = align_center
            else:
                cell.font = font_data
                if col_idx in [1, 4]:
                    cell.fill = fill_zebra
                    cell.alignment = align_center
                    cell.font = font_bold_data
                elif col_idx in [2, 3]:
                    cell.alignment = align_left
                else:
                    cell.alignment = align_left
                    
    for col in ws1.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            if cell.coordinate in ws1.merged_cells:
                continue
            val_str = str(cell.value or '')
            if len(val_str) > max_len:
                max_len = len(val_str)
        ws1.column_dimensions[col_letter].width = max(max_len + 3, 14)
        
    # 월별 전기요금 시트
    ws2 = wb.create_sheet(title="월별 전기요금")
    ws2.append(["월", "사용량 (kWh)", "최대수요전력 (kW)", "전기요금 (원)"])
    for idx, r_bill in energy_bills.iterrows():
        ws2.append([
            r_bill['month'],
            r_bill['usage_kwh'],
            r_bill['demand_kw'],
            r_bill['amount_krw']
        ])
        
    ws2.row_dimensions[1].height = 25
    for col_idx in range(1, 5):
        cell = ws2.cell(row=1, column=col_idx)
        cell.fill = fill_header
        cell.font = font_header
        cell.alignment = align_center
        cell.border = border_thin
        
    for r in range(2, len(energy_bills) + 2):
        ws2.row_dimensions[r].height = 20
        for col_idx in range(1, 5):
            cell = ws2.cell(row=r, column=col_idx)
            cell.border = border_thin
            cell.font = font_data
            if col_idx == 1:
                cell.alignment = align_center
            elif col_idx in [2, 4]:
                cell.alignment = align_right
                cell.number_format = '#,##0'
            elif col_idx == 3:
                cell.alignment = align_right
                cell.number_format = '#,##0.0'
                
    ws2.column_dimensions['A'].width = 15
    ws2.column_dimensions['B'].width = 20
    ws2.column_dimensions['C'].width = 20
    ws2.column_dimensions['D'].width = 22
    
    # 건물 우선순위 시트
    ws3 = wb.create_sheet(title="건물 우선순위")
    ws3.append(["우선순위", "건물명", "용도", "연면적(㎡)", "지붕면적(㎡)", "전기요금 비중(40%)", "태양광 가능성(25%)", "시설 부담도(20%)", "자료확보 수준(15%)", "종합 점수"])
    
    for idx, r_b in buildings_scored.iterrows():
        ws3.append([
            f"{idx+1}위",
            r_b['building_name'],
            r_b['use_type'],
            r_b['floor_area'],
            r_b['roof_area'],
            f"{r_b['annual_energy_cost_share']}% (점수: {r_b['energy_score']:.1f})",
            f"{r_b['solar_potential_score']:.0f}점 (점수: {r_b['solar_score']:.1f})",
            f"{r_b['facility_burden_score']:.0f}점 (점수: {r_b['burden_reverse_score']:.1f})",
            f"{r_b['data_readiness_score']:.0f}점 (점수: {r_b['data_score']:.1f})",
            f"{r_b['total_score']:.1f} 점"
        ])
        
    ws3.row_dimensions[1].height = 25
    for col_idx in range(1, 11):
        cell = ws3.cell(row=1, column=col_idx)
        cell.fill = fill_header
        cell.font = font_header
        cell.alignment = align_center
        cell.border = border_thin
        
    for r in range(2, len(buildings_scored) + 2):
        ws3.row_dimensions[r].height = 20
        for col_idx in range(1, 11):
            cell = ws3.cell(row=r, column=col_idx)
            cell.border = border_thin
            cell.font = font_data
            if col_idx in [1, 2, 3]:
                cell.alignment = align_center
            elif col_idx in [4, 5]:
                cell.alignment = align_right
                cell.number_format = '#,##0'
            else:
                cell.alignment = align_center
                if col_idx == 10:
                    cell.font = font_bold_data
                    
    for col in ws3.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            val_str = str(cell.value or '')
            if len(val_str) > max_len:
                max_len = len(val_str)
        ws3.column_dimensions[col_letter].width = max(max_len + 3, 14)
        
    wb.save(output_path)
    return True
