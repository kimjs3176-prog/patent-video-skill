"""Golden table for the narration text rules: what the screen writes → what the narrator says.

Run from the repository root:  python -I -X utf8 -m unittest discover -s tests
No network and no TTS: only speak(), josa() and sentences() are exercised. When a rule changes on purpose, update the
expected line here in the same commit; any other difference is a regression.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))

from narration import changed, josa, on_beats, on_steps, sentences, speak, spoken  # noqa: E402

SPEAK = [
    ("3만 원/톤", "톤당 3만 원."),
    ("1세대/년", "연간 1세대."),
    ("≒ 3배", "약 3배."),
    ("B/C율 1.8", "비용 편익 비율 1.8."),
    ("8:2로 섞은", "8 대 2로 섞은."),
    ("2.5 kg/두/일", "하루 마리당 2.5 킬로그램."),
    ("0.5회/분", "분당 0.5회."),
    ("1~2회/시간", "시간당 1에서 2회."),
    ("0.5 m/sec", "초당 0.5 미터."),
    ("질소 5.2 kg N/10a", "질소 10아르당 5.2 킬로그램."),
    ("1:1,000 희석액", "1 대 1,000 희석액."),
    ("1/5,000a 포트", "5,000분의 1 아르 포트."),
    ("30a 규모", "30아르 규모."),
    ("3-4월 파종", "3에서 4월 파종."),
    # units and figures
    ("25℃", "25도."),
    ("1,000 rpm", "1,000 알피엠."),
    ("0.5 ㎛", "0.5 마이크로미터."),
    ("3 mL을 첨가", "3 밀리리터를 첨가."),
    ("10 m²의 면적", "10 제곱미터의 면적."),
    ("R² 값", "R 제곱 값."),
    ("5 mM 용액", "5 밀리몰 용액."),
    ("10⁻³ M", "10의 마이너스 3제곱 몰."),
    ("10 kGy 조사", "10 킬로그레이 조사."),
    ("5,000 lux", "5,000 럭스."),
    ("50 ppm", "50 피피엠."),
    ("12 °Brix", "12 브릭스."),
    ("5 m를", "5 미터를."),
    ("5 s 동안", "5 초 동안."),
    ("3 mol", "3 몰."),
    ("2 GPa", "2 기가파스칼."),
    ("100 mPa·s", "100 밀리파스칼초."),
    ("10 N·m", "10 뉴턴미터."),
    ("1 ha", "1 헥타르."),
    ("Ø 30 mm", "지름 30 밀리미터."),
    ("6.5±0.2", "6.5 플러스마이너스 0.2."),
    ("1,500×g로 원심분리", "1,500 지로 원심분리."),
    ("1x10⁸ CFU/g", "그램당 1 곱하기 10의 8제곱 CFU."),
    ("10⁸CFU", "10의 8제곱 CFU."),
    ("5×10⁶ cells/mL", "밀리리터당 5 곱하기 10의 6제곱 세포."),
    ("1.5 mg·kg⁻¹", "킬로그램당 1.5 밀리그램."),
    ("CEC 12 cmol(+)/kg", "CEC 킬로그램당 12 센티몰."),
    ("엔진 55 kW(75 ps)", "엔진 55 킬로와트, 75 마력."),
    ("AC 220V/60Hz", "AC 220 볼트, 60 헤르츠."),
    ("N 9 kg/10a", "질소 10아르당 9 킬로그램."),
    ("SPF 50+", "SPF 50 플러스."),
    ("PA++++ 등급", "PA 포 플러스 등급."),
    ("0.5 vvm", "0.5 브이브이엠."),
    ("발효조 5 L×2기", "발효조 5 리터 2기."),
    ("BC₃F₂ 세대", "BC3F2 세대."),
    ("3~5 log CFU/g", "그램당 3에서 5 로그 CFU."),
    ("COD 350→40 mg/L", "COD 리터당 350에서 40 밀리그램."),
    ("NH₃-N 농도", "암모니아태 질소 농도."),
    ("NO₃-N 20 mg/L", "질산태 질소 리터당 20 밀리그램."),
    ("질소:인산:칼리=3:1:2", "질소, 인산, 칼리는 3 대 1 대 2."),
    ("α-아밀라아제 활성 500 U/g", "알파 아밀라아제 활성 그램당 500 유닛."),
    ("효소 10~20 U/mL", "효소 밀리리터당 10에서 20 유닛."),
    ("효소 2 U/mg", "효소 밀리그램당 2 유닛."),
    ("경도 3.2 N", "경도 3.2 뉴턴."),
    ("20 °P 맥즙", "20 플라토 맥즙."),
    ("열관류율 4.5 W/m²·K", "열관류율 제곱미터 켈빈당 4.5 와트."),
    ("열관류율 4.5 W/㎡·℃", "열관류율 제곱미터 도당 4.5 와트."),
    ("1,200 kcal/㎡·h", "제곱미터 시간당 1,200 킬로칼로리."),
    ("1-2W형 비닐하우스", "1 다시 2 더블유형 비닐하우스."),
    ("1:20~1:30으로 희석", "1 대 20에서 1 대 30으로 희석."),
    ("9:00~18:00", "9시에서 18시."),
    ("06:30~18:00", "6시 30분에서 18시."),
    ("폭 7m × 길이 50m", "폭 7 미터, 길이 50 미터."),
    ("경사 1/100", "경사 100분의 1."),
    ("10 mm × 20 mm", "10 밀리미터 곱하기 20 밀리미터."),
    ("0.2~0.5 kg/m²", "제곱미터당 0.2에서 0.5 킬로그램."),
    ("1.0×10⁷ cells/well", "웰당 1.0 곱하기 10의 7제곱 세포."),
    ("EC 1.5 dS/m", "EC 1.5 데시지멘스 퍼 미터."),
    ("300 nm~400 nm", "300 나노미터에서 400 나노미터."),
    ("0.05% (w/v)", "0.05퍼센트, 중량 대 부피."),
    ("Brix 12° 이상", "브릭스 12도 이상."),
    ("약 50배입니다", "약 오십 배입니다."),
    ("1,000배", "천 배."),
    ("2배 증가", "2배 증가."),
    ("10배양", "10배양."),
    ("≥10⁶ CFU", "10의 6제곱 CFU 이상."),
    ("광량 200 µmol·m⁻²·s⁻¹", "광량 제곱미터 초당 200 마이크로몰."),
    ("150~200 μmol m⁻² s⁻¹", "제곱미터 초당 150에서 200 마이크로몰."),
    ("과중 350~500g/송이", "과중 송이당 350에서 500 그램."),
    ("10 kg/상자", "상자당 10 킬로그램."),
    ("200 μmol/m²/s", "제곱미터 초당 200 마이크로몰."),
    ("Δ 2.5", "델타 2.5."),
    ("0.1N NaOH 용액", "0.1 노말 수산화나트륨 용액."),
    ("0.1 N HCl로 세척", "0.1 노말 염산으로 세척."),
    ("5'-말단 서열", "5 프라임 말단 서열."),
    ("50mM Tris-HCl 완충액", "50 밀리몰 트리스 염산 완충액."),
    ("1 N H2SO4", "1 노말 황산."),
    ("16/8 h 명암 주기", "16 대 8 시간 명암 주기."),
    ("12/12 시간 광주기", "12 대 12 시간 광주기."),
    ("1/2 h", "1/2 시간."),
    ("NO₃⁻ 농도", "질산 이온 농도."),
    ("NH₄⁺-N 함량", "암모늄태 질소 함량."),
    ("NO3-N", "질산태 질소."),
    ("PO₄³⁻", "인산 이온."),
    ("Ca²⁺ 농도", "칼슘 이온 농도."),
    ("Fe²⁺ 이온", "철 이온."),
    ("10^6 CFU", "10의 6제곱 CFU."),
    ("10^-3 M", "10의 마이너스 3제곱 몰."),
    ("P<0.05", "P값 0.05 미만."),
    ("약 1/3", "약 3분의 1."),
    ("NO₂⁻ 농도", "아질산 이온 농도."),
    ("NO₂ 가스", "이산화질소 가스."),
    ("NO₂⁻-N 함량", "아질산태 질소 함량."),
    ("SO₄²⁻ 이온", "황산 이온."),
    ("HPO₄²⁻와 H₂PO₄⁻", "인산수소 이온과 인산이수소 이온."),
    ("Cl⁻ 농도", "염화 이온 농도."),
    ("Mn²⁺, Zn²⁺", "망가니즈 이온, 아연 이온."),
    ("H⁺ 농도", "수소 이온 농도."),
    ("Ⅱ 단계", "2 단계."),
    ("제Ⅲ장", "제3장."),
    ("K₂O 10%", "산화칼륨 10퍼센트."),
    ("P2O5 함량", "오산화인 함량."),
    ("CaO와 MgO", "산화칼슘과 산화마그네슘."),
    ("C/N 비 20", "탄질비 20."),
    ("C/N율", "탄질률."),
    ("60~70% RH", "상대습도 60에서 70퍼센트."),
    ("Ca(OH)₂ 처리", "수산화칼슘 처리."),
    ("(NH₄)₂SO₄를", "황산암모늄을."),
    ("Ca(NO₃)₂ 1 mM", "질산칼슘 1 밀리몰."),
    ("KNO₃와 NH₄NO₃", "질산칼륨과 질산암모늄."),
    ("CRISPR/Cas9 기술", "크리스퍼 카스나인 기술."),
    ("CRISPR 유전자가위", "크리스퍼 유전자가위."),
    ("그 결과 수율이 높아집니다. 또한 비용이 줄어듭니다.", "그 결과, 수율이 높아집니다. 또한, 비용이 줄어듭니다."),
    ("즉시 적용됩니다.", "즉시 적용됩니다."),
    ("C₂H₄ 처리", "에틸렌 처리."),
    ("H₂S 제거", "황화수소 제거."),
    ("Ca₃(PO₄)₂ 첨가", "인산칼슘 첨가."),
    ("NaClO 세척", "차아염소산나트륨 세척."),
    ("C2H4 농도", "에틸렌 농도."),
    ("GA₃ 100 ppm", "지베렐린산 100 피피엠."),
    ("총 페놀 12 mg GAE/g", "총 페놀 그램당 12 밀리그램 GAE."),
    ("ORAC 1,200 μmol TE/g", "ORAC 그램당 1,200 마이크로몰 TE."),
    ("3.1 mmol Trolox/g", "그램당 3.1 밀리몰 Trolox."),
    ("10 a당 500 kg", "10아르당 500 킬로그램."),
    ("Hunter L* 값", "Hunter L 값."),
    ("L*a*b* 색도", "L, a, b 색도."),
    ("aw 0.6 이하", "수분활성도 0.6 이하."),
    ("점도 1,200 cP", "점도 1,200 센티푸아즈."),
    ("0.5 h⁻¹ 속도", "시간당 0.5 속도."),
    ("감소 속도 0.12 d⁻¹", "감소 속도 일당 0.12."),
    ("Vit. C 함량", "비타민 C 함량."),
    ("N-P₂O₅-K₂O = 10-5-8 kg/10a", "10아르당 질소, 인산, 칼리 각각 10, 5, 8 킬로그램."),
    ("시비량(N-P₂O₅-K₂O) 9-4.5-5.7 kg/10a", "시비량 10아르당 질소, 인산, 칼리 각각 9, 4.5, 5.7 킬로그램."),
    ("1:100 희석", "1 대 100 희석."),
    ("1:100으로 희석", "1 대 100으로 희석."),
    ("IC₅₀ = 12.3 μg/mL", "IC 50은 밀리리터당 12.3 마이크로그램."),
    ("β-카로틴 2.5 mg/100 g", "베타 카로틴 100 그램당 2.5 밀리그램."),
    ("γ-아미노뷰티르산(GABA)", "감마 아미노뷰티르산, GABA."),
    ("수분퍼텐셜 -1.5 MPa", "수분퍼텐셜 마이너스 1.5 메가파스칼."),
    ("SD ± 0.3", "SD 플러스마이너스 0.3."),
    ("r = 0.92", "r은 0.92."),
    ("수분 13% (w.b.)", "수분 13퍼센트, 습량 기준."),
    ("8% d.b.", "8퍼센트 건량 기준."),
    ("8.5 mg QE/g DW", "그램당 8.5 밀리그램 QE DW."),
    ("GA3를 처리", "지베렐린산을 처리."),
    ("MeJA 처리", "메틸 자스모네이트 처리."),
    ("2,4-D가 들어간", "이사디가 들어간."),
    ("특히, 겨울에 좋습니다.", "특히, 겨울에 좋습니다."),
    ("30분/회 처리", "회당 30분 처리."),
    ("10 N·m", "10 뉴턴미터."),
    ("5.0 × 10⁻³ mol/L", "리터당 5.0 곱하기 10의 마이너스 3제곱 몰."),
    ("15 μS/cm", "센티미터당 15 마이크로지멘스."),
    ("300 mg/100 g", "100 그램당 300 밀리그램."),
    ("35‰", "35퍼밀."),
    ("200 kcal/100 g", "100 그램당 200 킬로칼로리."),
    ("3 log CFU/g 감소", "그램당 3 로그 CFU 감소."),
    ("12 h 명/12 h 암", "12 시간 명, 12 시간 암."),
    ("65℃/30분 살균", "65도에서 30분 살균."),
    ("1.5배~2배", "1.5배에서 2배."),
    ("Mw 3,000 Da", "Mw 3,000 달톤."),
    ("Log 3 감소", "로그 3 감소."),
    ("16L:8D 조건에서 배양", "명기 16시간, 암기 8시간 조건에서 배양."),
    # percentages
    ("5%p 증가", "5퍼센트포인트 증가."),
    ("0.1 wt%의", "0.1중량퍼센트의."),
    ("10~20 wt%", "10에서 20중량퍼센트."),
    ("2.5배↑", "2.5배 증가."),
    ("최대 3배↑ 증가", "최대 3배 증가."),
    ("제1항~제5항", "제1항에서 제5항."),
    ("A~C 처리구", "A에서 C 처리구."),
    ("(A)~(C)", "A에서 C."),
    ("No. 3 균주", "3번 균주."),
    ("#3 계통", "3번 계통."),
    ("표 2-1", "표 2 다시 1."),
    ("1.5 kb 단편", "1.5 킬로베이스 단편."),
    ("260/280 비율", "260 대 280 비율."),
    ("3-1 실시예", "3 다시 1 실시예."),
    ("온도 3-5 범위", "온도 3-5 범위."),
    ("pH≥7", "pH 7 이상."),
    ("수분≤40%", "수분 40퍼센트 이하."),
    ("ITS 염기서열(SEQ ID NO: 1)", "ITS 염기서열, 서열번호 1."),
    ("Na⁺/K⁺ 비율", "나트륨 이온 대 칼륨 이온 비율."),
    ("질소/인 비율이 높다", "질소 대 인 비율이 높다."),
    ("10%↓ 줄어든", "10퍼센트 줄어든."),
    ("수율 30%↓", "수율 30퍼센트 감소."),
    # ranges
    ("50~90분", "50에서 90분."),
    ("60-80℃", "60에서 80도."),
    ("-40℃에서 보관", "영하 40도에서 보관."),
    ("-20~-5℃", "영하 20에서 영하 5도."),
    ("pH 6.5-7.0", "pH 6.5에서 7.0."),
    ("10-2019-0145266", "10-2019-0145266."),
    # rates
    ("3,250 kg/10a", "10아르당 3,250 킬로그램."),
    ("2-3 g/주", "주당 2에서 3 그램."),
    ("3~5마리/㎡로 사육", "제곱미터당 3에서 5마리로 사육."),
    ("8포기/㎡를 심고", "제곱미터당 8포기를 심고."),
    ("100주/3.3㎡", "3.3 제곱미터당 100주."),
    ("80~100주/3.3㎡ 재식", "3.3 제곱미터당 80에서 100주 재식."),
    ("수확량 25 kg/3.3㎡", "수확량 3.3 제곱미터당 25 킬로그램."),
    ("3-way 밸브", "3웨이 밸브."),
    ("6,000주/10a 재식", "10아르당 6,000주 재식."),
    ("10만 마리/㎡", "제곱미터당 10만 마리."),
    ("2,500톤/년을 처리", "연간 2,500톤을 처리."),
    ("30개/분으로 선별", "분당 30개로 선별."),
    ("-1.5℃/h로 냉각", "시간당 마이너스 1.5도로 냉각."),
    ("시간당 200 kg/h", "시간당 200 킬로그램."),
    ("10a당 500 kg/10a", "10아르당 500 킬로그램."),
    ("350 g/ea", "개당 350 그램."),
    ("1/2인치 배관", "2분의 1인치 배관."),
    ("2/3 지점", "3분의 2 지점."),
    ("1/2 배", "2분의 1 배."),
    ("줄기 1/3 높이", "줄기 3분의 1 높이."),
    ("1/2 배지", "1/2 배지."),
    ("C:N비 25", "탄질비 25."),
    ("50/60Hz 전원", "50, 60 헤르츠 전원."),
    ("10~20 mg/L", "리터당 10에서 20 밀리그램."),
    ("1~3 mL/min", "분당 1에서 3 밀리리터."),
    ("300~500 kg/10a", "10아르당 300에서 500 킬로그램."),
    ("1,200원/kg", "킬로그램당 1,200원."),
    ("Ca 120 mg/100g", "칼슘 100 그램당 120 밀리그램."),
    ("칼슘(Ca) 120 mg", "칼슘 120 밀리그램."),
    ("Zn 함량", "아연 함량."),
    ("Mn 3 mg", "망가니즈 3 밀리그램."),
    ("10⁴~10⁶ CFU/g", "그램당 10의 4제곱에서 10의 6제곱 CFU."),
    ("10~20 CFU/g", "그램당 10에서 20 CFU."),
    ("10³~10⁴ cells/cm²", "제곱센티미터당 10의 3제곱에서 10의 4제곱 세포."),
    ("t₁/₂ 3.2 h", "반감기 3.2 시간."),
    ("반감기(t1/2) 2일", "반감기 2일."),
    ("RH 85%에서", "상대습도 85퍼센트에서."),
    ("상대습도(RH) 60%", "상대습도 60퍼센트."),
    ("3만 원/10a", "10아르당 3만 원."),
    ("×100 배율로 관찰", "백 배 배율로 관찰."),
    ("배율(×400)", "배율, 사백 배."),
    ("2.5 g/L을 첨가", "리터당 2.5 그램을 첨가."),
    ("3 mg/L로", "리터당 3 밀리그램으로."),
    ("5 m/s", "초당 5 미터."),
    ("2 h/day", "하루 2 시간."),
    ("12시간/일 조명", "하루 12시간 조명."),
    ("1~2회/일", "하루 1에서 2회."),
    ("2-3회/일 살포", "하루 2에서 3회 살포."),
    ("2.0 L/분 유량", "분당 2.0 리터 유량."),
    ("3 kg/일 급여", "하루 3 킬로그램 급여."),
    ("5 g/시간으로", "시간당 5 그램으로."),
    ("3 g/개체 투여", "개체당 3 그램 투여."),
    ("10 μL/웰 분주", "웰당 10 마이크로리터 분주."),
    ("5 mL/회 살포", "회당 5 밀리리터 살포."),
    ("30 W·h", "30 와트시."),
    ("1.2 kWh 소비", "1.2 킬로와트시 소비."),
    ("12,000 rpm/10분 원심분리", "12,000 알피엠으로 10분 원심분리."),
    ("4,000×g/15분", "4,000 지로 15분."),
    ("1/2 MS 배지", "2분의 1 MS 배지."),
    ("OD₆₀₀ 0.5", "OD 600 0.5."),
    ("IC₅₀ 12 μM", "IC 50 12 마이크로몰."),
    ("CaCO₃ 첨가", "탄산칼슘 첨가."),
    ("3.0 kgf/cm²", "제곱센티미터당 3.0 킬로그램힘."),
    ("3 N/cm²", "제곱센티미터당 3 뉴턴."),
    ("압력은 1.2 kgf/cm²입니다.", "압력은 제곱센티미터당 1.2 킬로그램힘입니다."),
    ("1.2~3.0 kgf/cm²이며", "제곱센티미터당 1.2에서 3.0 킬로그램힘이며."),
    ("5 mg/cm²입니다.", "제곱센티미터당 5 밀리그램입니다."),
    ("유량은 3 L/분입니다.", "유량은 분당 3 리터입니다."),
    ("경도 12.5 N/mm² 이상", "경도 제곱밀리미터당 12.5 뉴턴 이상."),
    ("10 kPa·s", "10 킬로파스칼초."),
    ("0.1 MPa·s", "0.1 메가파스칼초."),
    ("3.2 kWh/t", "톤당 3.2 킬로와트시."),
    ("10 mA/cm²", "제곱센티미터당 10 밀리암페어."),
    ("20 mA 전류", "20 밀리암페어 전류."),
    ("0.1 N 염산", "0.1 노말 염산."),
    ("100 mesh 통과", "100 메시 통과."),
    ("1 atm, 5 bar", "1 기압, 5 바."),
    ("0.3 g/L/day", "하루 리터당 0.3 그램."),
    ("1×10⁻⁴ S/cm", "센티미터당 1 곱하기 10의 마이너스 4제곱 지멘스."),
    ("0.5 S/m", "미터당 0.5 지멘스."),
    ("DC 12 V 5 A", "DC 12 볼트 5 암페어."),
    ("당산비 25:1", "당산비 25 대 1."),
    ("혼합비는 1:2:3", "혼합비는 1 대 2 대 3."),
    ("설비 10:30 점검", "설비 10:30 점검."),
    ("500 mL × 20병", "500 밀리리터 20병."),
    ("전류 0.5A", "전류 0.5 암페어."),
    ("A 처리구 5 A급", "A 처리구 5 A급."),
    ("10 kg/ha/년", "연간 헥타르당 10 킬로그램."),
    ("3회/년 수확", "연 3회 수확."),
    ("7 d 후 측정", "7일 후 측정."),
    ("A₄₅₀ 값", "A 450 값."),
    ("5,000 IU/kg", "킬로그램당 5,000 국제단위."),
    ("121°C, 15 psi", "121도, 15 피에스아이."),
    ("3 mmHg 감압", "3 밀리미터 수은주 감압."),
    ("10 g/L/h", "시간당 리터당 10 그램."),
    ("LOD 0.1 ng/mL", "LOD 밀리리터당 0.1 나노그램."),
    ("Na₂CO₃ 0.1 M", "탄산나트륨 0.1 몰."),
    ("5 cm/day 생장", "하루 5 센티미터 생장."),
    ("30 mL/head/day", "하루 마리당 30 밀리리터."),
    ("2 × 10⁵ cells/cm²", "제곱센티미터당 2 곱하기 10의 5제곱 세포."),
    ("36.5 °C ± 0.5 °C", "36.5도 플러스마이너스 0.5도."),
    ("TCID₅₀", "TCID 50."),
    ("0.1 μL/well", "웰당 0.1 마이크로리터."),
    ("5 mL/분/kg", "킬로그램당 분당 5 밀리리터."),
    ("10 mL × 3회 세척", "10 밀리리터씩 3회 세척."),
    ("3 mm φ 구멍", "지름 3 밀리미터 구멍."),
    ("1,000× 확대", "천 배 확대."),
    ("10 kN 하중", "10 킬로뉴턴 하중."),
    ("1:3:6 (w/w/w)로 혼합", "1 대 3 대 6 중량비로 혼합."),
    ("15 MJ/kg", "킬로그램당 15 메가줄."),
    ("0.3 W/m·K", "0.3 와트 퍼 미터 켈빈."),
    ("1×10⁻³ Pa·s", "1 곱하기 10의 마이너스 3제곱 파스칼초."),
    ("60 dB(A) 이하", "60 데시벨 에이 이하."),
    ("25 °C/60 %RH 조건", "25도, 상대습도 60퍼센트 조건."),
    ("당도 5 °Bx", "당도 5 브릭스."),
    ("1 bar = 100 kPa", "1 바는 100 킬로파스칼."),
    ("10 Mpa 압력", "10 메가파스칼 압력."),
    ("10 nM 농도", "10 나노몰 농도."),
    ("3 log₁₀ 감소", "3 로그 감소."),
    ("0.5 M NaCl 용액", "0.5 몰 염화나트륨 용액."),
    ("1 g/kg BW/day", "하루 체중 킬로그램당 1 그램."),
    ("10 mg/kg BW 투여", "체중 킬로그램당 10 밀리그램 투여."),
    ("2 kJ/mol", "몰당 2 킬로줄."),
    ("9 dS m⁻¹", "9 데시지멘스 퍼 미터."),
    ("30 mg/kg/day 투여", "하루 체중 킬로그램당 30 밀리그램 투여."),
    ("감귤즙 55∼80 중량%를 섞습니다", "감귤즙 55에서 80 중량퍼센트를 섞습니다."),
    ("15중량%와 물", "15중량퍼센트와 물."),
    ("투여량이 0.5 ㎎/㎏인 조성물", "투여량이 킬로그램당 0.5 밀리그램인 조성물."),
    ("흡착/탈착 단계 및/또는 정제", "흡착, 탈착 단계 및 또는 정제."),
    ("멀티플렉스 pcr용 dna 마커", "멀티플렉스 PCR용 DNA 마커."),
    ("유청, 단백질 농축유청 (Protein concentrate) 18%", "유청, 단백질 농축유청 18퍼센트."),
    ("1회/일 투여", "하루 1회 투여."),
    # ratios, fractions, comparisons, arrows
    ("1/3로 감소", "3분의 1로 감소."),
    ("1:2:3 비율로 혼합", "1 대 2 대 3 비율로 혼합."),
    ("1:10의 중량비로", "1 대 10의 중량비로."),
    ("10:30에 시작", "10:30에 시작."),
    ("1:1 (w/w)로 섞는다", "1 대 1 중량 대 중량으로 섞는다."),
    ("0.1 w/w % 첨가", "0.1중량퍼센트 첨가."),
    ("0.5 w/v % 용액", "0.5 중량 대 부피 퍼센트 용액."),
    ("2 v/v % 혼합", "2부피퍼센트 혼합."),
    ("w/w %", "중량퍼센트."),
    ("0.1 w/w.% 첨가", "0.1중량퍼센트 첨가."),
    ("수분 <5%, 순도 >99%", "수분 5퍼센트 미만, 순도 99퍼센트 초과."),
    ("온도 ≤ 40℃, 습도 ≥ 80%", "온도 40도 이하, 습도 80퍼센트 이상."),
    ("<5 mg/L로 유지", "리터당 5 밀리그램 미만으로 유지."),
    ("23.6→14.6으로 감소", "23.6에서 14.6으로 감소."),
    ("23.6%→14.6%로 감소", "23.6퍼센트에서 14.6퍼센트로 감소."),
    ("가열 → 냉각", "가열, 그다음 냉각."),
    ("팽화미 + 맥아", "팽화미와 맥아."),
    ("가열·가압", "가열, 가압."),
    # formulas
    ("CO₂를 흡수", "이산화탄소를 흡수."),
    ("이산화탄소(CO₂)를", "이산화탄소를."),
    ("H₂O₂ 처리", "과산화수소 처리."),
    # asides, companies, acronyms, abbreviations
    ("설향(딸기)은 맛있다", "설향은 맛있다."),
    ("세포(45%)에 넣는다", "세포에, 45퍼센트, 넣는다."),
    ("(주)에이비씨에서 개발한 기술입니다", "주식회사 에이비씨에서 개발한 기술입니다."),
    ("한국(주)에서 개발한", "한국 주식회사에서 개발한."),
    ("(KIST)가 개발한 기술입니다", "KIST가 개발한 기술입니다."),
    ("PCR으로 증폭", "PCR로 증폭."),
    ("DNA이 포함", "DNA가 포함."),
    ("결과는 ca. 5배 높다", "결과는 약 5배 높다."),
    ("Fig. 3의 장치", "도 3의 장치."),
    # markup and end marks
    ("A &amp; B", "A & B."),
    ("줄바꿈<br />테스트", "줄바꿈 테스트."),
    ("흡입한다..", "흡입한다."),
    ("어렵다?.", "어렵다?"),
    ("잠시...", "잠시..."),
]

JOSA = [
    (("PCR", "으로로"), "PCR로"), (("DNA", "을를"), "DNA를"), (("HPLC", "으로로"), "HPLC로"), (("pH", "이가"), "pH가"),
    (("sensor", "이가"), "sensor가"), (("polymer", "을를"), "polymer를"), (("film", "을를"), "film을"),
    (("coating", "이가"), "coating이"), (("3", "은는"), "3은"), (("2", "을를"), "2를"), (("팽화미", "과와"), "팽화미와"),
    (("10 m²", "이가"), "10 m²가"), (("10⁸", "이가"), "10⁸이"), (("Ⅱ", "이가"), "Ⅱ가"),
]

SENTENCES = [
    ("도 3에 나타낸 바와 같이 Fig. 3의 장치는 수분을 응축한다. 그리고 물을 공급한다.",
     ["도 3에 나타낸 바와 같이 Fig. 3의 장치는 수분을 응축한다.", "그리고 물을 공급한다."]),
    ("시료 1. 혼합 단계 2. 가열 단계를 거친다. 끝.", ["시료 1. 혼합 단계 2. 가열 단계를 거친다.", "끝."]),
    ("결과는 ca. 5배 높다. 다음.", ["결과는 ca. 5배 높다.", "다음."]),
    ("농도는 2024. 다음 문장.", ["농도는 2024.", "다음 문장."]),
]


class Captions(unittest.TestCase):
    def test_captions_show_the_written_figures(self):
        from narration import caption_text
        src = "그 결과 로즈마린산 함량은 약 50배입니다. 또 세포 생존율 회복은 73.74%입니다."
        said = " ".join(sentences(speak(src)))
        self.assertEqual(caption_text(src, said), src)
        self.assertEqual(caption_text(src, sentences(speak(src))[0]), "그 결과 로즈마린산 함량은 약 50배입니다.")
        self.assertEqual(caption_text(src, "다른 문장."), "다른 문장.")  # not from this line: shown as voiced

    def test_caption_chunks_follow_the_voice(self):
        from captions import cues
        line = (10.0, 6.0, "그 결과 함량은 약 50배입니다. 또 생존율은 73.74%입니다.", "e4")
        words = {"e4": [(0.0, 0.3, "그"), (0.3, 0.6, "결과"), (0.6, 1.2, "함량은"), (1.2, 1.4, "약"), (1.4, 2.2, "50배입니다."),
                        (3.2, 3.4, "또"), (3.4, 4.0, "생존율은"), (4.0, 5.2, "칠십삼점칠사퍼센트입니다.")]}
        (a0, a1, _), (b0, b1, _) = cues([line], 26, words)
        self.assertEqual((a0, b0), (10.0, 13.2))  # the second sentence starts with its first word, after the pause
        self.assertAlmostEqual(b1, 15.6)  # held 0.4 s after the last word
        even = cues([line], 26)  # without word times: shares of the clip by length
        self.assertNotEqual(even[1][0], 13.2)

    def test_caption_lines_keep_dependent_nouns_with_their_word(self):
        from captions import chunks
        self.assertEqual(chunks("이슬점 이하로 낮출 수 있는 장치입니다.", 12), ["이슬점 이하로", "낮출 수 있는 장치입니다."])
        self.assertEqual(chunks("품종 대비 함량이 높은 것이 특징입니다.", 12), ["품종 대비 함량이", "높은 것이 특징입니다."])
        self.assertEqual(chunks("결빙을 막을 수 있는 구조입니다.", 12), ["결빙을 막을 수 있는", "구조입니다."])
        self.assertEqual(chunks("부풀린 쌀, 팽화미를 맥아와 함께 바로 당화합니다.", 16),
                         ["부풀린 쌀, 팽화미를 맥아와 함께", "바로 당화합니다."])  # 바로 is an adverb, not 바 + 로


class Voices(unittest.TestCase):
    def test_supertonic_is_the_house_voice_and_takes_short_names(self):
        import narration
        self.assertEqual(narration.default_voice(), "Supertonic-F1")
        for v, full in (("F1", "Supertonic-F1"), ("m1", "Supertonic-M1"), ("supertonic-m1", "Supertonic-M1"),
                        ("Supertonic-3-F3", "Supertonic-F3"), ("SunHi", "ko-KR-SunHiNeural"), ("Kore", "ko-KR-Chirp3-HD-Kore")):
            self.assertEqual(narration.voice_id(v), full)
        for bad in ("F6", "M0", "Supertonic"):
            self.assertRaises(ValueError, narration.voice_id, bad)
        self.assertEqual(narration.ST_FALLBACK, {"F": "ko-KR-SunHiNeural", "M": "ko-KR-InJoonNeural"})

    def test_supertonic_gets_numbers_and_letters_in_hangul(self):
        from narration import st_text
        for t, want in (("만 원은 12,500원입니다.", "만 원은 만 이천오백원입니다."), ("값은 0.35 밀리몰", "값은 영 점 삼오 밀리몰"),
                        ("10의 마이너스 3제곱", "십의 마이너스 삼제곱"), ("3개 층", "세 개 층"), ("72시간 동안", "일흔두 시간 동안"),
                        ("20가지", "스무 가지"), ("1번째", "첫 번째"), ("6월 10일", "유월 십일"), ("2026년", "이천이십육년"),
                        ("1,000 피피엠", "천 피피엠"), ("100,000,000원", "일억원"), ("10,000원", "만원"), ("제1 단계", "제일 단계"),
                        ("LED 조명", "엘이디 조명"), ("HPLC로", "에이치피엘씨로"), ("pH 6.5에서", "피에이치 육 점 오에서"),
                        ("Bacillus 균주", "Bacillus 균주"), ("약 50배", "약 오십배"), ("3번 균주", "삼 번 균주"), ("3번 반복", "세 번 반복"), ("2번 단계", "이 번 단계")):
            self.assertEqual(st_text(t), want, t)

    def test_supertonic_pace_follows_the_rate(self):
        import narration
        seen = []
        real = narration.subprocess.run
        def fake(cmd, **kw):
            seen.append(cmd)
            raise narration.subprocess.TimeoutExpired(cmd, 1)
        narration.subprocess.run = fake
        try:
            for rate in ("+0%", "+6%", "-10%"):
                self.assertRaises(RuntimeError, narration._supertonic, "가", "Supertonic-M1", rate, "x.mp3")
        finally:
            narration.subprocess.run = real
        self.assertEqual([c[c.index("--speed") + 1] for c in seen], ["1.05", "1.113", "0.945"])
        self.assertEqual({c[c.index("--voice") + 1] for c in seen}, {"M1"})
        self.assertTrue(all(narration.SUPERTONIC in c and "ko" in c for c in seen))


class Pronounce(unittest.TestCase):
    def test_numbers_said_either_way(self):
        from pronounce import _numbers
        for said, digits in (("다섯 단계입니다", "5단계입니다"), ("약 오십 배입니다", "약 50배입니다"), ("만이천 개", "12000개")):
            self.assertEqual(_numbers(said), _numbers(digits))


class Telemetry(unittest.TestCase):
    def test_hyperframes_telemetry_off_by_default(self):
        import importlib
        import hfpin
        os.environ.pop("HYPERFRAMES_NO_TELEMETRY", None)
        importlib.reload(hfpin)
        self.assertEqual(os.environ.get("HYPERFRAMES_NO_TELEMETRY"), "1")


class FrameCheck(unittest.TestCase):
    """framecheck.judge on made-up grey frames (W x 20): a picture with text, a blank one, a flat one, one that moves."""
    def frame(self, bg, mark=0, at=0):
        from framecheck import W
        px = bytearray([bg]) * (W * 20)
        for k in range(at, at + mark):
            px[W * 5 + k] = 255 - bg  # a few bright pixels in the top rows: the scene's content
        return bytes(px)

    def test_blank_flat_frozen_and_fine(self):
        from framecheck import judge
        self.assertEqual(judge([self.frame(0)] * 6, 20), ["blank"])
        self.assertEqual(judge([self.frame(128)] * 6, 20)[0][:12], "low contrast")
        self.assertTrue(judge([self.frame(30, 40)] * 6, 20)[0].startswith("frozen"))
        moving = [self.frame(30, 40, at=i * 30) for i in range(6)]
        self.assertEqual(judge(moving, 20), [])


class Gsap(unittest.TestCase):
    def test_local_copy_matches_its_hash_and_is_installed(self):
        import shutil
        import tempfile
        import gsapjs
        root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
        self.assertEqual(gsapjs._sha256(os.path.join(root, "assets", "vendor", "gsap.min.js")), gsapjs.SHA256)
        with tempfile.TemporaryDirectory() as out:
            open(os.path.join(out, "index.html"), "w", encoding="utf-8").write(gsapjs.TAG)
            self.assertTrue(gsapjs.install(out, root))
            self.assertEqual(gsapjs._sha256(os.path.join(out, "assets", "vendor", "gsap.min.js")), gsapjs.SHA256)
            empty = os.path.join(out, "noskill")
            os.makedirs(empty)
            self.assertFalse(gsapjs.install(out, empty))  # no copy: the CDN with its integrity hash
            self.assertIn('integrity="sha384-', open(os.path.join(out, "index.html"), encoding="utf-8").read())
            shutil.rmtree(empty)


class Readings(unittest.TestCase):
    def test_say_map_voices_the_reading_and_captions_keep_the_name(self):
        import narration
        try:
            narration.readings({"say": {"BORA CELL": "보라 셀", "DEW POT": "듀 팟"}})
            self.assertEqual(speak("DEW |POT."), "듀 팟.")
            self.assertEqual(speak("BORA CELL이 개발한 기술입니다."), "보라 셀이 개발한 기술입니다.")
            self.assertEqual(speak("DEW POTS."), "DEW POTS.")  # a longer word is not this name
            src = "BORA CELL은 약 50배입니다."
            said = " ".join(sentences(speak(src)))
            self.assertEqual(said, "보라 셀은 약 오십 배입니다.")
            self.assertEqual(narration.caption_text(src, said), src)
        finally:
            narration.readings({})
        self.assertEqual(speak("DEW POT."), "DEW POT.")


class CaptionsOnly(unittest.TestCase):
    def test_readable_keeps_what_can_be_read_in_the_scene(self):
        from narration import READ_CPS, _readable
        two = "쌀을 튀겨 팽화미를 만듭니다. 맥아와 함께 바로 당화합니다."
        self.assertEqual(_readable(two, None, 10.0), two)
        first = "쌀을 튀겨 팽화미를 만듭니다."
        self.assertEqual(_readable(two, None, (len(first.replace(" ", "")) + 1) / READ_CPS), first)
        self.assertIsNone(_readable(two, None, 0.5))
        self.assertEqual(_readable("끝맺지 않은 줄", None, 10.0), "끝맺지 않은 줄.")

    def test_voice_over_is_off_unless_asked(self):
        import produce
        real = produce.brief
        try:
            produce.brief = lambda: {}
            self.assertNotIn("--narrate", produce.options([])["flags"])
            self.assertIn("--narrate", produce.options(["--narrate"])["flags"])
            produce.brief = lambda: {"narration": True}
            self.assertIn("--narrate", produce.options([])["flags"])
            self.assertNotIn("--narrate", produce.options(["--no-narrate"])["flags"])
        finally:
            produce.brief = real


class SkillStamp(unittest.TestCase):
    def test_stamp_follows_the_code_not_line_endings(self):
        import tempfile
        import produce
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(os.path.join(root, "tools"))
            os.makedirs(os.path.join(root, "template"))
            f = os.path.join(root, "tools", "build.py")
            open(f, "wb").write(b"x = 1\n")
            a = produce.stamp(root)
            open(f, "wb").write(b"x = 1\r\n")
            self.assertEqual(produce.stamp(root), a)
            open(f, "wb").write(b"x = 2\n")
            self.assertNotEqual(produce.stamp(root), a)


class Fit916(unittest.TestCase):
    def test_content_is_enlarged_and_centred_below_the_caption_band(self):
        from fit916 import transform, content_box, _wrap
        s, tx, ty = transform((300, 200, 780, 700), 1080, 1920, 136)  # a 480 x 500 box near the top
        self.assertEqual(s, 1.3)
        self.assertAlmostEqual(tx + s * 540, 540, delta=1)  # its centre lands on the middle of the free area
        self.assertAlmostEqual(ty + s * 450, (136 + 1920) / 2, delta=1)
        self.assertIsNone(transform((40, 700, 1040, 1300), 1080, 1920, 136))  # already wide and centred: left alone
        # F's apps: a centred title over a left-aligned list (box 100..760, left of centre). The frame's centre line stays
        # put, so the title stays in the middle and the box still fits inside the side margins
        s, tx, ty = transform((100, 250, 760, 1280), 1080, 1920, 136, centre_line=True)
        self.assertAlmostEqual(tx + s * 540, 540, delta=1)
        self.assertGreaterEqual(tx + s * (100 - 60), 40 - 1)
        from fit916 import keep_top  # C's hook: the cover measured at the end, TECH REVEAL at y 300 shown first
        self.assertEqual(keep_top((1.0, 0.0, -170.0), (72, 300, 1000, 620), 136), (1.0, 0.0, -124.0))
        self.assertEqual(keep_top((1.0, 0.0, -170.0), (72, 700, 1000, 900), 136), (1.0, 0.0, -170.0))  # early content lower
        self.assertEqual(keep_top((1.2, 5.0, 80.0), None, 136), (1.2, 5.0, 80.0))
        a, b = bytes(100 * 50), bytearray(100 * 50)
        for y in range(10, 20):
            for x in range(30, 60):
                b[y * 100 + x] = 200
        self.assertEqual(content_box(a, bytes(b), 100, 50), (30, 10, 60, 20))
        html = '<div id="f1-in" class="blk"><div class="t">A</div><div><div>B</div></div></div><script></script>'
        out = _wrap(html, "f1-in", 1.2, -10, 30)
        self.assertIn('<div id="f1-in" class="blk"><div class="fit916"', out)
        self.assertTrue(out.endswith("</div></div></div></div><script></script>"))
        self.assertIsNone(_wrap(out, "f1-in", 1.2, -10, 30))  # fitted once only
        c = ('<style>.beat { position: absolute; inset: 0; }</style><div id="c3-in"><div class="beat" style="background: red">'
             '<div class="ghost" data-layout-ignore>POP</div><div class="k">A</div><svg><path d="M0 0" /></svg></div></div>')
        out = _wrap(c, "c3-in", 1.1, 0, 200)
        self.assertIn('<div class="beat" style="background: red"><div class="ghost" data-layout-ignore>POP</div><div class="fit916"', out)
        self.assertIn('<div class="k">A</div><svg><path d="M0 0" /></svg></div></div></div>', out)  # panel and decoration stay

    def test_fit916_keeps_a_wider_earlier_panel_in_frame(self):
        # C's performance scene shows panels one after another: the last (무독성) is narrow, an earlier one has bars with
        # their values at the right edge (x 72..1008). Measured at the end only, the scene was enlarged 1.18x and the
        # values went past the frame; the middle of the scene is measured too and sets the width.
        import tempfile
        import fit916
        boxes = {9.25: (72, 260, 700, 900), 5.0: (72, 260, 1008, 1210), 1.0: (72, 260, 700, 900)}  # end, middle, early
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "compositions"))
            open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(
                '<div data-composition-id="main" data-width="1080" data-height="1920">'
                '<div id="c4" data-composition-id="c4" data-composition-src="compositions/c4.html" data-start="0" data-duration="10"></div>')
            open(os.path.join(d, "compositions", "c4.html"), "w", encoding="utf-8").write(
                '<template><div data-composition-id="c4"><div id="c4-in"><div class="k">A</div></div></div></template>')
            snap = lambda _d, times, _o: {t: t for t in times}  # noqa: E731  a frame is named by its time
            old = fit916._grey, fit916.content_box
            fit916._grey = lambda t, w, h: t
            fit916.content_box = lambda a, b, w, h: tuple(v / 4 for v in boxes[a]) if b == a and a in boxes else None
            try:
                done = fit916.fit(d, snap)
            finally:
                fit916._grey, fit916.content_box = old
        s, tx, _ = done.get("c4", (1.0, 0.0, 0.0))
        self.assertLessEqual(tx + s * 1008, 1080)  # the bar values stay inside the frame


class Narration(unittest.TestCase):
    def test_speak(self):
        for src, want in SPEAK:
            with self.subTest(src=src):
                self.assertEqual(speak(src), want)

    def test_speak_leaves_spoken_lines_alone(self):
        for line in ("팽화미로 만든 쌀맥주입니다.", "액화 공정 없이 완성하는 쌀맥주."):
            self.assertEqual(speak(line), line)

    def test_josa(self):
        for (word, pair), want in JOSA:
            with self.subTest(word=word):
                self.assertEqual(josa(word, pair), want)

    def test_sentences(self):
        for src, want in SENTENCES:
            with self.subTest(src=src):
                self.assertEqual(sentences(src), want)

    def test_full_line_is_not_marked_shortened(self):  # a stray '…' between sentences is not a cut
        self.assertEqual(spoken("좋다! … 정말 좋다."), "좋다! 정말 좋다.")


class Changed(unittest.TestCase):
    def test_unit_on_both_figures(self):
        self.assertEqual(changed("수분", 35, 42, "%", "대조군 "), "수분은 대조군 35%에서 42%로 높아졌습니다.")

    def test_no_change_is_not_called_one(self):
        self.assertNotIn("달라졌", changed("경도", 5, 5))


class AutoLines(unittest.TestCase):
    def test_word_result(self):
        from narration import _value_line
        self.assertEqual(_value_line({"big": "무독성", "l": "세포 안전성"}), "세포 안전성은 무독성으로 나타났습니다.")
        self.assertEqual(_value_line({"big": "동일", "l": "향"}), "향은 동일합니다.")
        self.assertEqual(_value_line({"big": "약 50배", "l": "함량"}), "함량은 약 50배입니다.")

    def test_changes_are_told_as_changes(self):
        from narration import _value_line
        self.assertEqual(_value_line({"big": "+18", "u": "%", "l": "수확량"}), "수확량은 18% 늘었습니다.")
        self.assertEqual(_value_line({"big": "30", "u": "% 절감", "l": "약제 사용량"}), "약제 사용량은 30% 절감됐습니다.")
        self.assertEqual(_value_line({"big": "강", "l": "저항성"}), "저항성은 강합니다.")

    def test_what_is_left_out_is_not_praised(self):
        from narration import _merits
        self.assertEqual(_merits({"features": {"tiles": [{"v": "무첨가", "l": "식품첨가물"}, {"v": "無", "l": "냄새"}, {"v": "무독성", "l": "세포 안전성"}]}}),
                         ["식품첨가물 무첨가", "냄새 없음", "세포 안전성"])

    def test_merits_before_bare_figures(self):
        from narration import _merits
        tiles = [{"v": "40.4", "l": "로즈마린산"}, {"v": "보라", "l": "고유 품종"}, {"v": "14.6", "l": "쓴맛 감소"}]
        self.assertEqual(_merits({"features": {"tiles": tiles}}), ["고유 품종", "쓴맛 감소", "로즈마린산"])


class OnSteps(unittest.TestCase):
    C = {"process": {"steps": [{"n": "줄기세포 획득"}, {"n": "고체배양"}, {"n": "액체배양"}, {"n": "추출·정량"}]}}
    LINE = "공정은 줄기세포 획득에서 시작해, 고체배양과 액체배양을 거쳐, 추출·정량까지 이어집니다."

    def run_on(self, mark, line):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "x.html"), "w", encoding="utf-8") as f:
                f.write(mark)
            return on_steps(d, "x.html", 8.6, 9.2, 17.3, line, self.C)

    def test_each_part_with_its_step(self):
        cues = self.run_on("<!-- process-beats: 0.35 2.59 5.03 7.47 -->", self.LINE)
        self.assertEqual(len(cues), 3)
        self.assertAlmostEqual(cues[1][0], 11.29, 1)
        self.assertGreater(cues[2][0], 15.2)  # with step 4 (16.07), a little early so it can be read
        self.assertTrue(all(a[1] <= b[0] for a, b in zip(cues, cues[1:])))

    def test_out_of_order_or_unmarked_falls_back(self):
        self.assertIsNone(self.run_on("", self.LINE))
        self.assertIsNone(self.run_on("<!-- process-beats: 0.35 2.59 5.03 7.47 -->", "액체배양을 먼저 거친 다음에, 고체배양으로 넘어갑니다."))


class ReadingStarts(unittest.TestCase):
    def test_longer_text_gets_longer(self):
        from build import reading_starts
        T = reading_starts(0.5, 12, [{"l": "당도"}, {"l": "세포 생존율", "s": "산화 손상 세포에 추출물 100 μg/mL 처리 뒤 24시간"}, {"l": "안전성"}])
        span = [b - a for a, b in zip(T, T[1:] + [12.5])]
        self.assertEqual(T[0], 0.5)
        self.assertGreater(span[1], 4.6)
        self.assertGreater(min(span), 12 / 3 * 0.6)

    def test_equal_text_stays_even(self):
        from build import reading_starts
        self.assertEqual(reading_starts(0, 9, [1, 2, 3]), [0, 3, 6])


class ProofBeats(unittest.TestCase):
    """Captions without a voice change with the result on screen."""
    C = {"proof": {"items": [{"big": "약 50", "u": "배", "l": "로즈마린산 함량"}, {"big": "73.74", "u": "%", "l": "세포 생존율 회복"},
                             {"big": "무독성", "l": "세포 안전성"}]}}

    def pace(self, text, beats="0.40 4.20 8.00", c=None):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "s.html"), "w", encoding="utf-8") as f:
                f.write(f"<div><!-- proof-beats: {beats} --></div>" if beats else "<div></div>")
            return on_beats(d, "s.html", 17.5, 18.1, 29.0, text, c or self.C)

    def test_each_sentence_sits_on_its_result(self):
        got = self.pace("그 결과 로즈마린산 함량은 약 50배입니다. 또한 세포 생존율 회복은 73.74%입니다. 세포 안전성은 무독성입니다.")
        self.assertEqual([(a, b) for a, b, _ in got], [(18.1, 21.6), (21.8, 25.4), (25.6, 29.0)])
        self.assertIn("73.74", got[1][2])

    def test_a_sentence_without_a_figure_stays_with_the_result_before(self):
        got = self.pace("함량은 약 50배입니다. 백진 대비입니다. 안전성은 무독성입니다.")
        self.assertEqual([t for _, _, t in got], ["함량은 약 50배입니다. 백진 대비입니다.", "안전성은 무독성입니다."])
        self.assertEqual(got[1][0], 25.6)

    def test_clauses_of_one_sentence(self):
        c = {"proof": {"items": [{"big": "14.6", "l": "쓴맛 지수"}, {"big": "0.024", "l": "탁도 (맥즙)"}, {"big": "5.4", "u": "%", "l": "알코올 함량 유지"}]}}
        got = self.pace("쓴맛 지수는 14.6으로 맥아 맥주보다 낮고, 탁도는 개선되며, 알코올 5.4%는 그대로입니다.", c=c)
        self.assertEqual([t for _, _, t in got], ["쓴맛 지수는 14.6으로 맥아 맥주보다 낮고,", "탁도는 개선되며,", "알코올 5.4%는 그대로입니다."])

    def test_otherwise_the_line_is_spread_as_before(self):
        self.assertIsNone(self.pace("안전성은 무독성입니다. 함량은 약 50배입니다."))  # not in the order shown
        self.assertIsNone(self.pace("함량은 약 50배이고 생존율은 73.74%입니다."))  # one clause for two
        self.assertIsNone(self.pace("함량은 약 50배입니다. 안전성은 무독성입니다.", beats=""))
        self.assertIsNone(self.pace("함량은 약 50배로 " + "아주 긴 설명이 이어지는 문장이며 " * 6 + "끝입니다. 안전성은 무독성입니다."))


class Flow(unittest.TestCase):
    def test_steps_are_told_in_screen_order(self):
        from narration import _flow
        self.assertEqual(_flow(["획득", "고체배양", "액체배양", "추출"]), "공정은 획득에서 시작해, 고체배양과 액체배양을 거쳐, 추출까지 이어집니다.")
        self.assertIn("세척, 건조, 분쇄 등을 거쳐", _flow(["수확", "세척", "건조", "분쇄", "추출", "농축"]))
        self.assertEqual(_flow(["혼합", "성형"]), "공정은 혼합에서 시작해, 성형까지 차례로 이어집니다.")
        self.assertEqual(_flow(["발효"]), "핵심 공정은 발효입니다.")


if __name__ == "__main__":
    unittest.main()
