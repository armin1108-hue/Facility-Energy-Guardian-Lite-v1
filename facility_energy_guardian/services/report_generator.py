import os
import datetime
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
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
    """표 셀의 배경색을 설정합니다."""
    shading_xml = f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>'
    cell._tc.get_or_add_tcPr().append(parse_xml(shading_xml))

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    """셀 여백을 설정합니다 (dxa 단위, 20 dxa = 1 pt)."""
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('w:top', top), ('w:bottom', bottom), ('w:left', left), ('w:right', right)]:
        node = OxmlElement(m)
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def set_cell_border(cell, **kwargs):
    """셀 테두리를 설정합니다. kwargs 예: top={"sz": 4, "val": "single", "color": "D3D3D3"}"""
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = OxmlElement('w:tcBorders')
    for border_name in ['top', 'left', 'bottom', 'right', 'insideH', 'insideV']:
        if border_name in kwargs:
            edge = OxmlElement(f'w:{border_name}')
            for key, val in kwargs[border_name].items():
                edge.set(qn(f'w:{key}'), str(val))
            tcBorders.append(edge)
    tcPr.append(tcBorders)

def generate_docx_report(site_id, output_path):
    """1페이지 요약 보고서용 Word 문서를 생성합니다."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM Site WHERE id = ?", (site_id,))
    site = cursor.fetchone()
    conn.close()
    
    if not site:
        return False
    
    # 1. 분석 결과 가져오기
    energy_summary = ea.analyze_energy_bill(site_id)
    scenarios = ea.calculate_saving_scenarios(site_id)
    buildings_scored, _ = pa.rank_building_priority(site_id)
    solar_info = sc.get_solar_scenario(site_id)
    risks = rv.get_risk_verifications(site_id)
    
    # 2. Document 생성
    doc = Document()
    
    # 여백 좁게 설정 (1페이지에 들어가도록 함 - 상하좌우 0.5인치 = 약 1.27cm)
    sections = doc.sections
    for section in sections:
        section.top_margin = Inches(0.5)
        section.bottom_margin = Inches(0.5)
        section.left_margin = Inches(0.5)
        section.right_margin = Inches(0.5)
        
    # 스타일 설정
    style_normal = doc.styles['Normal']
    font = style_normal.font
    font.name = '맑은 고딕'
    font.size = Pt(8.5)
    font.color.rgb = RGBColor(51, 51, 51) # Charcoal
    
    # 제목 추가
    title_p = doc.add_paragraph()
    title_p.paragraph_format.space_before = Pt(0)
    title_p.paragraph_format.space_after = Pt(2)
    title_run = title_p.add_run(f"에너지 비용 분석 및 관리 요약서 (대상: {site['report_target']})")
    title_run.font.name = '맑은 고딕'
    title_run.font.size = Pt(14)
    title_run.font.bold = True
    title_run.font.color.rgb = RGBColor(9, 9, 11) # Zinc-950
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    # 소제목/날짜
    subtitle_p = doc.add_paragraph()
    subtitle_p.paragraph_format.space_before = Pt(0)
    subtitle_p.paragraph_format.space_after = Pt(8)
    subtitle_p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    sub_run = subtitle_p.add_run(f"시설명: {site['site_name']}  |  보고일자: {datetime.date.today().strftime('%Y년 %m월 %d일')}")
    sub_run.font.size = Pt(8)
    sub_run.font.color.rgb = RGBColor(113, 113, 122) # Zinc-500
    
    # 구분선 추가
    border_kwargs = {"sz": 4, "val": "single", "color": "E4E4E7"}
    
    # --- 1. 대상 시설 개요 & 전기요금 분석 요약 (2단 구성 또는 표 배치) ---
    p_sec1 = doc.add_paragraph()
    p_sec1.paragraph_format.space_before = Pt(6)
    p_sec1.paragraph_format.space_after = Pt(3)
    p_sec1_run = p_sec1.add_run("1. 대상 시설 개요 및 전기요금 현황")
    p_sec1_run.font.bold = True
    p_sec1_run.font.size = Pt(9.5)
    p_sec1_run.font.color.rgb = RGBColor(37, 99, 235) # Accent (Blue)
    
    # 표 생성 (1행 2열 또는 1행 4열로 개요 정보를 압축)
    table_info = doc.add_table(rows=2, cols=4)
    table_info.alignment = WD_TABLE_ALIGNMENT.CENTER
    
    headers_info = ["시설명", "유형/위치", "연간 총 전기요금", "최대 피크월 (수요)"]
    vals_info = [
        site['site_name'],
        f"{site['site_type']} / {site['address']}",
        f"{energy_summary['total_amount'] / 1000000:,.1f} 백만원",
        f"{energy_summary['max_demand_month']} ({energy_summary['max_demand']:,.1f} kW)"
    ]
    
    # 헤더 입력
    hdr_cells = table_info.rows[0].cells
    for idx, text in enumerate(headers_info):
        hdr_cells[idx].text = text
        set_cell_background(hdr_cells[idx], "F4F4F5")
        set_cell_margins(hdr_cells[idx], top=60, bottom=60)
        hdr_cells[idx].paragraphs[0].runs[0].font.bold = True
        hdr_cells[idx].paragraphs[0].runs[0].font.size = Pt(8)
        hdr_cells[idx].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_border(hdr_cells[idx], bottom=border_kwargs, top=border_kwargs, left=border_kwargs, right=border_kwargs)
        
    # 값 입력
    val_cells = table_info.rows[1].cells
    for idx, text in enumerate(vals_info):
        val_cells[idx].text = text
        set_cell_margins(val_cells[idx], top=60, bottom=60)
        val_cells[idx].paragraphs[0].runs[0].font.size = Pt(8)
        val_cells[idx].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_border(val_cells[idx], bottom=border_kwargs, top=border_kwargs, left=border_kwargs, right=border_kwargs)
        
    # --- 2. 절감 시나리오 및 경제성 분석 ---
    p_sec2 = doc.add_paragraph()
    p_sec2.paragraph_format.space_before = Pt(8)
    p_sec2.paragraph_format.space_after = Pt(3)
    p_sec2_run = p_sec2.add_run("2. 에너지 절감 목표 시나리오 (기본 한전 계약 분석 기반)")
    p_sec2_run.font.bold = True
    p_sec2_run.font.size = Pt(9.5)
    p_sec2_run.font.color.rgb = RGBColor(37, 99, 235)
    
    table_saving = doc.add_table(rows=1, cols=4)
    table_saving.alignment = WD_TABLE_ALIGNMENT.CENTER
    
    # 헤더
    s_headers = ["목표 절감률", "월평균 예상 절감액", "연간 예상 절감액", "5개년 누적 절감액"]
    shdr_cells = table_saving.rows[0].cells
    for idx, text in enumerate(s_headers):
        shdr_cells[idx].text = text
        set_cell_background(shdr_cells[idx], "F4F4F5")
        set_cell_margins(shdr_cells[idx], top=60, bottom=60)
        shdr_cells[idx].paragraphs[0].runs[0].font.bold = True
        shdr_cells[idx].paragraphs[0].runs[0].font.size = Pt(8)
        shdr_cells[idx].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_border(shdr_cells[idx], bottom=border_kwargs, top=border_kwargs, left=border_kwargs, right=border_kwargs)
        
    for sc_item in scenarios:
        row_cells = table_saving.add_row().cells
        data_saving = [
            f"{sc_item['rate_percent']}% 절감",
            f"{sc_item['monthly_saving']/10000:,.0f} 만원",
            f"{sc_item['annual_saving']/10000:,.0f} 만원",
            f"{sc_item['five_year_saving']/1000000:,.1f} 백만원"
        ]
        for idx, text in enumerate(data_saving):
            row_cells[idx].text = text
            set_cell_margins(row_cells[idx], top=60, bottom=60)
            row_cells[idx].paragraphs[0].runs[0].font.size = Pt(8)
            row_cells[idx].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
            set_cell_border(row_cells[idx], bottom=border_kwargs, top=border_kwargs, left=border_kwargs, right=border_kwargs)
            
    # --- 3. 건물별 개선 우선순위 TOP 3 ---
    p_sec3 = doc.add_paragraph()
    p_sec3.paragraph_format.space_before = Pt(8)
    p_sec3.paragraph_format.space_after = Pt(3)
    p_sec3_run = p_sec3.add_run("3. 건물별 개선 우선순위 (TOP 3)")
    p_sec3_run.font.bold = True
    p_sec3_run.font.size = Pt(9.5)
    p_sec3_run.font.color.rgb = RGBColor(37, 99, 235)
    
    table_buildings = doc.add_table(rows=1, cols=6)
    table_buildings.alignment = WD_TABLE_ALIGNMENT.CENTER
    
    b_headers = ["우선순위", "건물명", "용도", "전기요금 비중", "자료확보 수준", "종합 평가점수"]
    bhdr_cells = table_buildings.rows[0].cells
    for idx, text in enumerate(b_headers):
        bhdr_cells[idx].text = text
        set_cell_background(bhdr_cells[idx], "F4F4F5")
        set_cell_margins(bhdr_cells[idx], top=60, bottom=60)
        bhdr_cells[idx].paragraphs[0].runs[0].font.bold = True
        bhdr_cells[idx].paragraphs[0].runs[0].font.size = Pt(8)
        bhdr_cells[idx].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_border(bhdr_cells[idx], bottom=border_kwargs, top=border_kwargs, left=border_kwargs, right=border_kwargs)
        
    top_3_b = buildings_scored.head(3)
    for idx, row in top_3_b.iterrows():
        row_cells = table_buildings.add_row().cells
        data_b = [
            f"제 {idx+1}순위",
            row['building_name'],
            row['use_type'],
            f"{row['annual_energy_cost_share']}%",
            f"{row['data_readiness_score']}점",
            f"{row['total_score']}점 / 100"
        ]
        for c_idx, text in enumerate(data_b):
            row_cells[c_idx].text = text
            set_cell_margins(row_cells[c_idx], top=60, bottom=60)
            row_cells[c_idx].paragraphs[0].runs[0].font.size = Pt(8)
            row_cells[c_idx].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
            if c_idx == 5:
                row_cells[c_idx].paragraphs[0].runs[0].font.bold = True
            set_cell_border(row_cells[c_idx], bottom=border_kwargs, top=border_kwargs, left=border_kwargs, right=border_kwargs)
            
    # --- 4. 태양광 검토 시나리오 ---
    p_sec4 = doc.add_paragraph()
    p_sec4.paragraph_format.space_before = Pt(8)
    p_sec4.paragraph_format.space_after = Pt(3)
    p_sec4_run = p_sec4.add_run("4. 신재생에너지(태양광) 도입 타당성 검토")
    p_sec4_run.font.bold = True
    p_sec4_run.font.size = Pt(9.5)
    p_sec4_run.font.color.rgb = RGBColor(37, 99, 235)
    
    table_solar = doc.add_table(rows=2, cols=4)
    table_solar.alignment = WD_TABLE_ALIGNMENT.CENTER
    
    s_headers2 = ["가용면적(유효율)", "예상 설치 용량", "연간 예상 발전량", "연간 기대 혜택 / 임대수익"]
    shdr_cells2 = table_solar.rows[0].cells
    for idx, text in enumerate(s_headers2):
        shdr_cells2[idx].text = text
        set_cell_background(shdr_cells2[idx], "F4F4F5")
        set_cell_margins(shdr_cells2[idx], top=60, bottom=60)
        shdr_cells2[idx].paragraphs[0].runs[0].font.bold = True
        shdr_cells2[idx].paragraphs[0].runs[0].font.size = Pt(8)
        shdr_cells2[idx].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_border(shdr_cells2[idx], bottom=border_kwargs, top=border_kwargs, left=border_kwargs, right=border_kwargs)
        
    if solar_info:
        val_solar = [
            f"{solar_info['available_area']:,}㎡ ({int(solar_info['effective_area_ratio']*100)}%)",
            f"{solar_info['expected_capacity_kw']:,.1f} kW",
            f"{solar_info['annual_generation_kwh']:,.0f} kWh",
            f"{solar_info['expected_annual_benefit']/10000:,.0f} 만원/년"
        ]
        note_text = f"※ 시설 부담 특이사항: {solar_info['facility_burden_note']}"
    else:
        val_solar = ["데이터 없음", "0 kW", "0 kWh", "0 원"]
        note_text = "※ 시설 부담 특이사항: 등록된 태양광 시나리오가 없습니다."
        
    val_cells2 = table_solar.rows[1].cells
    for idx, text in enumerate(val_solar):
        val_cells2[idx].text = text
        set_cell_margins(val_cells2[idx], top=60, bottom=60)
        val_cells2[idx].paragraphs[0].runs[0].font.size = Pt(8)
        val_cells2[idx].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_border(val_cells2[idx], bottom=border_kwargs, top=border_kwargs, left=border_kwargs, right=border_kwargs)
        
    p_note = doc.add_paragraph()
    p_note.paragraph_format.space_before = Pt(2)
    p_note.paragraph_format.space_after = Pt(2)
    p_note_run = p_note.add_run(note_text)
    p_note_run.font.size = Pt(7.5)
    p_note_run.font.italic = True
    p_note_run.font.color.rgb = RGBColor(113, 113, 122)
    
    # --- 5. 사업 리스크 진단 및 절감 검증 방식 ---
    p_sec5 = doc.add_paragraph()
    p_sec5.paragraph_format.space_before = Pt(8)
    p_sec5.paragraph_format.space_after = Pt(3)
    p_sec5_run = p_sec5.add_run("5. 주요 리스크 요인 및 성과 검증 방안")
    p_sec5_run.font.bold = True
    p_sec5_run.font.size = Pt(9.5)
    p_sec5_run.font.color.rgb = RGBColor(37, 99, 235)
    
    table_risk = doc.add_table(rows=1, cols=4)
    table_risk.alignment = WD_TABLE_ALIGNMENT.CENTER
    
    r_headers = ["리스크 구분", "위험 수준", "검증/대응 방식", "보완 및 관리 사항"]
    rhdr_cells = table_risk.rows[0].cells
    for idx, text in enumerate(r_headers):
        rhdr_cells[idx].text = text
        set_cell_background(rhdr_cells[idx], "F4F4F5")
        set_cell_margins(rhdr_cells[idx], top=60, bottom=60)
        rhdr_cells[idx].paragraphs[0].runs[0].font.bold = True
        rhdr_cells[idx].paragraphs[0].runs[0].font.size = Pt(8)
        rhdr_cells[idx].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_border(rhdr_cells[idx], bottom=border_kwargs, top=border_kwargs, left=border_kwargs, right=border_kwargs)
        
    if not risks.empty:
        for idx, r_row in risks.iterrows():
            row_cells = table_risk.add_row().cells
            data_r = [
                r_row['risk_type'],
                r_row['risk_level'],
                f"{r_row['baseline_method']} ({r_row['verification_cycle']})",
                r_row['verification_note']
            ]
            for c_idx, text in enumerate(data_r):
                row_cells[c_idx].text = text
                set_cell_margins(row_cells[c_idx], top=60, bottom=60)
                row_cells[c_idx].paragraphs[0].runs[0].font.size = Pt(7.5)
                if c_idx == 1:
                    row_cells[c_idx].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
                    # 리스크 수준에 따른 강조 색상
                    if text == '높음':
                        row_cells[c_idx].paragraphs[0].runs[0].font.bold = True
                        row_cells[c_idx].paragraphs[0].runs[0].font.color.rgb = RGBColor(220, 38, 38)
                else:
                    row_cells[c_idx].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.LEFT
                set_cell_border(row_cells[c_idx], bottom=border_kwargs, top=border_kwargs, left=border_kwargs, right=border_kwargs)
    else:
        row_cells = table_risk.add_row().cells
        for c_idx, text in enumerate(["진단된 리스크 없음", "-", "-", "-"]):
            row_cells[c_idx].text = text
            set_cell_margins(row_cells[c_idx], top=60, bottom=60)
            row_cells[c_idx].paragraphs[0].runs[0].font.size = Pt(8)
            set_cell_border(row_cells[c_idx], bottom=border_kwargs, top=border_kwargs, left=border_kwargs, right=border_kwargs)
            
    # --- 6. 종합 소견 및 향후 추진 계획 ---
    p_sec6 = doc.add_paragraph()
    p_sec6.paragraph_format.space_before = Pt(8)
    p_sec6.paragraph_format.space_after = Pt(2)
    p_sec6_run = p_sec6.add_run("6. 종합 권고 및 향후 검토 필요사항")
    p_sec6_run.font.bold = True
    p_sec6_run.font.size = Pt(9.5)
    p_sec6_run.font.color.rgb = RGBColor(37, 99, 235)
    
    # 추천 메시지 구성
    rec_box = doc.add_paragraph()
    rec_box.paragraph_format.left_indent = Inches(0.1)
    rec_box.paragraph_format.right_indent = Inches(0.1)
    rec_box.paragraph_format.space_before = Pt(2)
    rec_box.paragraph_format.space_after = Pt(2)
    
    # 추천 가이드 구성
    r_text = (
        f"본 보고서는 '{site['site_name']}'의 전기요금 내역과 주요 건물의 잠재 효율을 계량화하여 평가한 자료입니다. "
        f"가장 높은 가동 점수와 전기 비용 비중을 갖는 '{top_3_b.iloc[0]['building_name'] if not top_3_b.empty else '상위 건물'}'을 개선 1순위 사업 대상으로 선정하여 정밀 진단을 추진할 것을 권장합니다.\n"
        f"태양광 시나리오에 따라 약 {solar_info['expected_capacity_kw'] if solar_info else 0} kW 규모의 시설 도입 시 연간 약 "
        f"{solar_info['expected_annual_benefit']/10000 if solar_info else 0:,.0f} 만원의 비용 혜택이 발생할 것으로 예상되며, "
        f"ESCO 사업 진행 시 '실제 절감액 미달' 및 '성과 검증 불명확성' 리스크를 최소화하기 위해 한전 Power Planner 기반의 검증 체계를 조기에 확립해야 합니다."
    )
    rec_run = rec_box.add_run(r_text)
    rec_run.font.size = Pt(8)
    rec_run.font.color.rgb = RGBColor(75, 85, 99) # Zinc-600
    
    doc.save(output_path)
    return True

def generate_xlsx_report(site_id, output_path):
    """3개의 시트로 구성된 종합 요약 Excel 문서를 생성합니다."""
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
    
    # openpyxl 워크북 생성
    wb = openpyxl.Workbook()
    # 첫 시트 이름 설정
    ws1 = wb.active
    ws1.title = "종합 요약"
    
    # 폰트 및 스타일 지정
    font_title = Font(name="맑은 고딕", size=16, bold=True, color="09090B")
    font_section = Font(name="맑은 고딕", size=12, bold=True, color="2563EB")
    font_header = Font(name="맑은 고딕", size=10, bold=True, color="FFFFFF")
    font_data = Font(name="맑은 고딕", size=10, color="333333")
    font_bold_data = Font(name="맑은 고딕", size=10, bold=True, color="333333")
    
    fill_header = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid") # Dark Blue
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
    
    # --- 시트 1: 종합 요약 ---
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
    
    # 스타일 적용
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
                    
    # 3. 태양광 도입 및 리스크 요약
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
                    
    # 열 너비 자동 조정
    for col in ws1.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            # 병합된 셀 제외하고 글자 길이 산정
            if cell.coordinate in ws1.merged_cells:
                continue
            val_str = str(cell.value or '')
            if len(val_str) > max_len:
                max_len = len(val_str)
        ws1.column_dimensions[col_letter].width = max(max_len + 3, 14)
        
    # --- 시트 2: 월별 전기요금 ---
    ws2 = wb.create_sheet(title="월별 전기요금")
    ws2.append(["월", "사용량 (kWh)", "최대수요전력 (kW)", "전기요금 (원)"])
    for idx, r_bill in energy_bills.iterrows():
        ws2.append([
            r_bill['month'],
            r_bill['usage_kwh'],
            r_bill['demand_kw'],
            r_bill['amount_krw']
        ])
        
    # 스타일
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
    
    # --- 시트 3: 건물 우선순위 상세 ---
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
                    
    # 너비 자동 조정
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
