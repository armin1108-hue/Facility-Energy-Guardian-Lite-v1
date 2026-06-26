# Facility Energy Guardian Lite v1 + Service Agent Demo

본 프로젝트는 학교, 공장, 병원, 물류센터 등 다양한 공공 및 상업 시설의 전기요금 데이터를 분석하고, 건물별 에너지 효율화 사업 우선순위를 도출하며, 태양광 도입 타당성 검토와 성과 검증(M&V) 리스크 체크를 통해 **이사회, 교육청, 대표 보고용 1페이지 의사결정 요약서**를 자동으로 생성해 주는 Streamlit 기반의 MVP 웹 애플리케이션입니다.

교육장 시연을 위한 **Service Agent Demo Mode**를 탑재하여 단 5분 안에 전 과정을 가상으로 완전 자동 시뮬레이션할 수 있습니다.

---

## 📂 폴더 구조

```text
facility_energy_guardian/
├── app.py                      # 메인 엔트리포인트 및 사이드바 내비게이션
├── requirements.txt            # 라이브러리 의존성 명세
├── README.md                   # 본 프로젝트 설명서
├── database.py                 # SQLite DB 설계 및 샘플 데이터 적재
├── sample_energy_bill.xlsx     # 요금 일괄 등록용 테스트 엑셀 템플릿
├── data/
│   └── facility_energy.db      # 로컬 SQLite 데이터베이스 파일
├── pages/                      # Streamlit 멀티페이지 파일
│   ├── 01_Dashboard.py         # 종합 통계 및 KPI 대시보드
│   ├── 02_Energy_Bill_Input.py  # 요금 입력 (수기/엑셀 업로드) 및 절감 시나리오
│   ├── 03_Building_Priority_Analyzer.py # 건물별 평가 및 가중치 점수 도출
│   ├── 04_Solar_Scenario.py    # 태양광 발전 및 예상 편익 시뮬레이션
│   ├── 05_Risk_Verification.py # 5대 리스크 체크 및 검증(M&V) 설계
│   ├── 06_One_Page_Report_Generator.py # 1페이지 요약 미리보기 및 Word/Excel 다운로드
│   └── 07_Service_Agent_Demo.py # 자동화 시연 에이전트 모드
└── services/                   # 주요 비즈니스 로직 서비스 모듈
    ├── energy_analysis.py      # 요금 집계 및 절감 시나리오 계산
    ├── priority_analyzer.py    # 건물 우선순위 가중치 스코어링 공식
    ├── solar_calculator.py     # 태양광 발전 용량 및 연간 발전량 연산
    ├── risk_verification.py    # 리스크 진단 텍스트 및 M&V 결과 조율
    ├── report_generator.py     # python-docx & openpyxl 활용 보고서 렌더링
    └── demo_agent.py           # 7단계 시연 제어 오케스트레이션
```

---

## 🛠️ 설치 방법

로컬 터미널을 열고 파이썬 가상환경을 구축한 뒤 의존성 패키지를 설치합니다.

1. **프로젝트 폴더로 이동**:
   ```bash
   cd "c:\Users\금오4\Desktop\Facility Energy Guardian Lite v1"
   ```

2. **파이썬 가상환경 생성 및 활성화**:
   ```powershell
   python -m venv venv
   # Windows PowerShell 기준
   .\venv\Scripts\Activate.ps1
   ```

3. **필수 라이브러리 설치**:
   ```bash
   pip install -r facility_energy_guardian/requirements.txt
   ```

---

## 🚀 실행 방법

가상환경이 활성화된 상태에서 아래 명령어를 실행하여 Streamlit 웹앱을 켭니다.

```bash
streamlit run facility_energy_guardian/app.py
```
실행이 완료되면 자동으로 브라우저 창(`http://localhost:8501`)이 열립니다.

---

## 🧑‍💻 시연 및 사용법

### 1. Service Agent Demo 실행 방법 (추천)
교육장이나 대표 보고 시 **5분 이내의 속도감 있는 시연**이 필요할 때 활용합니다.
1. 왼쪽 사이드바에서 **`07 Service Agent Demo`** 메뉴를 클릭합니다.
2. 메인 화면의 **`자동 시연 시작`** 버튼을 클릭합니다.
3. 시연 에이전트가 가동되어 다음 **7단계 프로세스**를 자동으로 수행합니다.
   * **1단계**: 미래캠퍼스(가상 학교 사업장) 샘플 데이터 로드
   * **2단계**: 12개월 전기요금 피크 분석
   * **3단계**: 절감 시나리오(5%~20%) 산출
   * **4단계**: 건물 5개동 개선 우선순위 스코어링 공식(총합 100점) 적용
   * **5단계**: 태양광 설치 잠재량 및 혜택 예측
   * **6단계**: ESCO 리스크 진단 및 보완 조치 매핑
   * **7단계**: Word / Excel 보고서 빌드 및 저장
4. 모든 단계가 완료되면 우측 결과 패널에 최종 분석이 렌더링되며, **`Word 문서 다운로드`** 버튼이 활성화되어 실제 출력물을 확인하실 수 있습니다.

### 2. 수기 입력 및 개별 기능 점검 방법
1. **`02 Energy Bill Input`**: 상단의 '샘플 엑셀 양식 다운로드' 버튼으로 `sample_energy_bill.xlsx` 파일을 받고, 값을 편집해 '엑셀 파일 업로드'하거나 '직접 수기 편집' 표를 이용해 연간 요금을 저장합니다.
2. **`03 Building Priority Analyzer`**: 건물 스펙을 입력하고 '건물 정보 및 우선순위 갱신'을 누르면 `전기비중(40) + 태양광 가능성(25) + 시설부담도 역점수(20) + 자료수준(15) = 100점 만점`으로 자동 환산되어 랭킹 차트와 추천 문구를 줍니다.
3. **`04 Solar Scenario`**: 면적 및 발전시간을 튜닝하여 예상 발전량을 즉시 모의합니다.
4. **`05 Risk & Verification`**: 5대 리스크 수준과 보완책을 설정합니다.
5. **`06 One Page Report Generator`**: 상단의 'Word / Excel 보고서 즉시 빌드 및 생성' 버튼을 누른 뒤, 생성된 Word 파일 및 Excel 파일을 다운로드하여 1페이지 요약본을 대면 검토합니다.

---

## 🛡️ v1에서 구현하지 않은 기능 (범위 제한)
첫 릴리즈 버전(v1 Lite MVP)으로 빠른 가치 실현에 집중하기 위해 아래 고급 기술은 연동 범위에서 제외하였습니다:
- **PDF OCR 자동 파싱**: 고지서 PDF 사진 및 문서 인식
- **한전 Power Planner 자동 로그인**: 크롤러 기반 실시간 연동
- **BEMS 실시간 수집**: 빌딩 제어 시스템 및 스마트 미터기 연동 API
- **법률 계약서 자동검토**: AI 에이전트를 이용한 대형 ESCO 계약서 조항 심사

---

## 🔮 향후 v2 개발 방향 (제품 로드맵)
* **PDF 청구서 자동 인식**: 모바일 카메라 촬영 또는 PDF 파일 드롭 시 OCR을 적용해 월별 요금 데이터 완전 자동 입력
* **태양광 정밀 시뮬레이션**: 국토교통부 3D 건물 도면 API 및 기상청 기후 데이터를 연계해 방위각과 계절별 정확한 일사 조건 자동 모의
* **요금제 계약 전략 고도화**: 한전 종별 요금제(교육용甲, 산업용乙 등) 및 계절/시간대별 부하 조정을 통한 최적 요금제 알고리즘 자동 추천
* **모바일 및 PPT 자동 생성**: 이사회 보고용 1페이지 요약 외에 프레젠테이션용 슬라이드(.pptx) 자동 템플릿 렌더러 연동
