# app.py
# -*- coding: utf-8 -*-
# ------------------------------------------------------------
# HS코드 × 무역(수입/수출) × 재생에너지/CO2 대시보드 (좌/우 2단)
# - 상단: HSCode / 품목 선택 (Parsed_HSCode_Metadata.csv 기반)
# - 좌측: 대한민국 수입 기업 (City→좌표 매핑: dictionary 내장 / 원본 DF 변경 없음)
# - 우측: 세계 수출 국가 Choropleth (기업 수 + RE/CO₂ hover)
# - 하단: 수입/수출 원본 테이블
# ------------------------------------------------------------

import os
import glob
import re
import pandas as pd
import plotly.express as px
import streamlit as st

# ========== (1) 배포용 상대 경로 설정 ==========
BASE_DIR = os.path.join(os.path.dirname(__file__), "Data")
# ===============================================

st.set_page_config(page_title="RE x ITC Dashboard", layout="wide", page_icon="🌍")

# Custom CSS for enhanced styling
st.markdown("""
<style>
    /* Main title styling */
    .main-title {
        background: linear-gradient(90deg, #87CEEB 0%, #4FC3F7 100%);
        color: white;
        padding: 1.5rem 2rem;
        border-radius: 15px;
        text-align: center;
        margin-bottom: 2rem;
        box-shadow: 0 4px 15px rgba(0,0,0,0.1);
        font-size: 2.2rem;
        font-weight: 700;
        text-shadow: 1px 1px 2px rgba(0,0,0,0.3);
    }
    
    /* Section headers */
    .section-header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 1.2rem 2rem;
        border-radius: 12px;
        margin: 1.5rem 0 1rem 0;
        box-shadow: 0 3px 15px rgba(0,0,0,0.15);
        font-size: 1.8rem;
        font-weight: 700;
        text-shadow: 1px 1px 2px rgba(0,0,0,0.2);
    }
    
    /* Info boxes */
    .info-box {
        background: linear-gradient(135deg, #4a5568 0%, #2d3748 100%);
        color: white;
        padding: 0.8rem 1.2rem;
        border-radius: 8px;
        margin: 0.5rem 0;
        font-weight: 500;
    }
    
    /* Metric cards enhancement */
    .metric-card {
        background: white;
        padding: 1rem;
        border-radius: 10px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        border-left: 4px solid #4CAF50;
        margin: 0.5rem 0;
    }
    
    /* Button styling */
    .stButton > button {
        background: linear-gradient(45deg, #FF6B6B, #FF8E8E);
        color: white;
        border: none;
        border-radius: 25px;
        padding: 0.5rem 1.5rem;
        font-weight: 600;
        transition: all 0.3s ease;
        box-shadow: 0 2px 8px rgba(0,0,0,0.2);
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 15px rgba(0,0,0,0.3);
        background: linear-gradient(45deg, #FF5252, #FF6B6B);
    }
    
    /* Remove custom selectbox styling to use default */
    
    /* Dataframe styling */
    .dataframe {
        border-radius: 10px;
        overflow: hidden;
        box-shadow: 0 2px 10px rgba(0,0,0,0.1);
    }
    
    /* Caption styling */
    .caption-enhanced {
        background: linear-gradient(135deg, #4a5568 0%, #2d3748 100%);
        color: white;
        padding: 0.5rem 1rem;
        border-radius: 5px;
        margin: 0.5rem 0;
        font-style: italic;
        font-weight: 500;
    }
    
    /* Sidebar styling */
    .css-1d391kg {
        background: linear-gradient(180deg, #667eea 0%, #764ba2 100%);
    }
    
    /* Hide Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    
    /* Custom spacing */
    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
    }
    
    /* Chart containers */
    .chart-container {
        background: white;
        padding: 1rem;
        border-radius: 10px;
        box-shadow: 0 2px 10px rgba(0,0,0,0.05);
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

# Enhanced main title
st.markdown('<div class="main-title">🌍 HS코드 기반 신재생에너지·CO₂ 대시보드</div>', unsafe_allow_html=True)

# ----------------------------
# 좌표 매핑(도시명 → 위도/경도) 사전 내장
# ----------------------------
city_coords_en = {
    "Seoul": (37.5665, 126.9780),
    "Incheon": (37.4563, 126.7052),
    "Busan": (35.1796, 129.0756),
    "Daegu": (35.8714, 128.6014),
    "Daejeon": (36.3504, 127.3845),
    "Ulsan": (35.5384, 129.3114),
    "Suwon": (37.2636, 127.0286),
    "Goyang-Si": (37.6584, 126.8327),
    "Bucheon": (37.5034, 126.7660),
    "Seongnam": (37.4200, 127.1265),
    "Siheung": (37.3798, 126.8031),
    "Cheonan": (36.8151, 127.1139),
    "Haman": (35.2722, 128.4064),
    "Yangsan-Gun": (35.3384, 129.0398),
    "Ansan": (37.3219, 126.8309),
    "Yongin-Gun": (37.2411, 127.1776),
    "Yeongcheon": (35.9664, 128.9396),
    "Gyeongsan": (35.8239, 128.7375),
    "Pohang": (36.0190, 129.3435),
    "Kwangyang": (34.9401, 127.6950),
    "Osan": (37.1522, 127.0704),
    "Anyang": (37.3943, 126.9568),
    "Gumi": (36.1195, 128.3445),
    "Paju": (37.7599, 126.7802),
    "Pyeongtaek": (36.9947, 127.0882),
    "Changwon": (35.2286, 128.6811),
    "Suncheon": (34.9506, 127.4875),
    "Anseong": (37.0106, 127.2702),
    "Gimpo": (37.6237, 126.7143),
    "Gunpo": (37.3580, 126.9352),
    "Cheongju": (36.6424, 127.4890),
    "Gimcheon": (36.1217, 128.1190),
    "Umsong": (36.9374, 127.6926),
    "Gyeonggi-do": (37.4138, 127.5183),
    "Hwaseong": (37.1995, 126.8310),
    "Gwangju": (35.1595, 126.8526)
}

# ----------------------------
# 유틸: 안전 로더 / 컬럼 선택
# ----------------------------
def read_csv_smart(path, usecols=None):
    last_err = None
    for enc in ["utf-8-sig", "cp949", "utf-8"]:
        try:
            return pd.read_csv(path, usecols=usecols, encoding=enc)
        except Exception as e:
            last_err = e
    raise last_err

def pick_col(cols, candidates):
    low = {c.lower(): c for c in cols}
    for cand in candidates:
        if cand.lower() in low:
            return low[cand.lower()]
    return None

# ----------------------------
# 파일 경로
# ----------------------------
PATH_META  = os.path.join(BASE_DIR, "Parsed_HSCode_Metadata.csv")
PATH_RECO2 = os.path.join(BASE_DIR, "CO2_N_Renewable_Merged.csv")

if not os.path.exists(PATH_META):
    st.error(f"메타 파일을 찾을 수 없습니다: {PATH_META}")
    st.stop()
if not os.path.exists(PATH_RECO2):
    st.error(f"RE/CO₂ 파일을 찾을 수 없습니다: {PATH_RECO2}")
    st.stop()

# ----------------------------
# 메타 로드 (HSCode / Product 선택)
# ----------------------------
meta = read_csv_smart(PATH_META)
need_cols = ["HSCode", "Role", "Product"]
for c in need_cols:
    if c not in meta.columns:
        st.error(f"메타 파일에 '{c}' 컬럼이 필요합니다.")
        st.stop()

# HSCode 목록: 실제 폴더가 존재하는 것만 필터링
hs_dirs = {os.path.basename(p): p for p in glob.glob(os.path.join(BASE_DIR, "*")) if os.path.isdir(p)}
hs_in_meta = sorted(meta["HSCode"].astype(str).unique().tolist())
hs_options = [hs for hs in hs_in_meta if hs in hs_dirs]

col1, col2 = st.columns(2)
with col1:
    sel_hs = st.selectbox("HSCode 선택", hs_options, index=0)
with col2:
    product_options = sorted(meta.loc[meta["HSCode"].astype(str) == str(sel_hs), "Product"].dropna().unique().tolist())
    if not product_options:
        product_options = [""]
    sel_product = st.selectbox("품목명 선택", product_options, index=0)

# 품목 한국어 번역 매핑
product_translations = {
    "Farm-product raw materials, nec": "농산물 원자재(기타)",
    "Tobacco and tobacco products": "담배 및 담배 제품",
    "Electrical apparatus and equipment": "전기 기기 및 장비",
    "Electronic parts and equipment, nec": "전자 부품 및 장비(기타)",
    "Transformers and auto-transformers": "변압기 및 자동 변압기",
    "Electronic coils and transformers": "전자 코일 및 변압기",
    "Electronic components, nspf": "전자 부품(기타, 별도 분류되지 않음)",
    "Porcelain electrical and electronic supplies": "자기(포세린) 재질 전기·전자 용품",
    "Spare parts and accessories for electric rotary machines and converters": "전동 회전기 및 컨버터용 예비 부품 및 부속품",
    "Permanent magnets": "영구 자석",
    "Solenoids": "솔레노이드",
    "Relays and industrial controls, and parts, nspf": "계전기 및 산업용 제어장치와 그 부품(기타)",
    "Transportation equipment and supplies": "운송 장비 및 관련 용품"
}

# 현재 선택된 품목 정보 표시
if sel_product and sel_product in product_translations:
    st.markdown(f'<div class="info-box">📋 <strong>HSCode</strong>: {sel_hs} | <strong>선택된 품목</strong>: {sel_product} → <strong>{product_translations[sel_product]}</strong></div>', unsafe_allow_html=True)
elif sel_product:
    st.markdown(f'<div class="info-box">📋 <strong>HSCode</strong>: {sel_hs} | <strong>선택된 품목</strong>: {sel_product}</div>', unsafe_allow_html=True)

HS_DIR = hs_dirs.get(sel_hs, None)
if not HS_DIR:
    st.error(f"HS 디렉터리를 찾을 수 없습니다: {sel_hs}")
    st.stop()

# ----------------------------
# 수입/수출 파일 찾기 (공백/특수문자 대응)
# ----------------------------
def find_trade_file(hs_dir, role, product, country_hint):
    # 예: 240110_Korea_Import_Tobacco and tobacco products.csv
    pats = [
        os.path.join(hs_dir, f"{sel_hs}_{country_hint}_{role}_{product}.csv"),
        os.path.join(hs_dir, f"{sel_hs}_{country_hint}_{role}_{product[:60]}*.csv"),
        os.path.join(hs_dir, f"{sel_hs}_{role}_{product}.csv"),
        os.path.join(hs_dir, f"{sel_hs}_{role}_{product[:60]}*.csv"),
    ]
    for pat in pats:
        found = glob.glob(pat)
        if found:
            return found[0]
    return None

imp_file = find_trade_file(HS_DIR, "Import", sel_product, "Korea")
exp_file = find_trade_file(HS_DIR, "Export", sel_product, "World")

if not imp_file:
    st.warning("수입(대한민국) 파일을 찾지 못했습니다.")
if not exp_file:
    st.warning("수출(세계) 파일을 찾지 못했습니다.")

imp_df = read_csv_smart(imp_file) if imp_file else pd.DataFrame()
exp_df = read_csv_smart(exp_file) if exp_file else pd.DataFrame()

# ----------------------------
# RE/CO2 로드 및 표준화
# ----------------------------
reco2_raw = read_csv_smart(PATH_RECO2)
c_country = pick_col(reco2_raw.columns, ["Country Name", "Country", "Entity"])
c_re      = pick_col(reco2_raw.columns, ["2021 Renewable Energy (%)", "Renewable", "Renewables_Share"])
c_co2     = pick_col(reco2_raw.columns, ["2021 CO2 emissions (tonnes)", "CO2", "CO2_Emissions"])

if not c_country:
    st.error("RE/CO2 파일에서 국가 컬럼(Country Name/Entity 등)을 찾을 수 없습니다.")
    st.stop()

reco2 = reco2_raw[[c_country] + [c for c in [c_re, c_co2] if c is not None]].copy()
reco2.rename(columns={c_country: "Country",
                      **({c_re: "Renewable"} if c_re else {}),
                      **({c_co2: "CO2"} if c_co2 else {})}, inplace=True)

# ----------------------------
# 1. 세계지도 (전체 폭)
# ----------------------------
st.markdown('<div class="section-header">🌍 세계 수출 국가 분석</div>', unsafe_allow_html=True)
st.caption("🖱️ 파란색으로 표시된 국가를 클릭하면 해당 국가의 탄소배출량과 신재생에너지 비율을 확인할 수 있습니다")

if exp_df.empty:
    st.info("표시할 수출 데이터가 없습니다.")
    merged_exp = pd.DataFrame()
else:
    c_country_exp = pick_col(exp_df.columns, ["Country"])
    if not c_country_exp:
        st.info("수출 파일에 Country 컬럼이 필요합니다.")
        merged_exp = pd.DataFrame()
    else:
        grouped = (exp_df.groupby(c_country_exp, dropna=True)
                         .size()
                         .reset_index(name="company_count")
                         .rename(columns={c_country_exp: "Country"}))
        merged_exp = grouped.merge(reco2, on="Country", how="left")
        
        # 데이터가 있는 국가만 표시
        if not merged_exp.empty:
            # 세계지도 표시
            fig_exp = px.choropleth(
                merged_exp,
                locations="Country",
                locationmode="country names",
                color="company_count",
                hover_name="Country",
                hover_data={
                    "company_count": ":,d",
                    "Renewable": ":.1f",
                    "CO2": ":,.0f"
                },
                color_continuous_scale=[[0, '#E3F2FD'], [0.3, '#90CAF9'], [0.6, '#42A5F5'], [1, '#1565C0']],
                height=500,
                labels={
                    "Country": "국가",
                    "company_count": "기업 수",
                    "Renewable": "신재생에너지(%)",
                    "CO2": "CO2(톤)"
                }
            )
            fig_exp.update_layout(
                margin=dict(l=0, r=0, t=10, b=0),
                geo=dict(
                    showframe=False,
                    showcoastlines=True,
                    coastlinecolor="lightgray",
                    showland=True,
                    landcolor="rgb(250, 250, 250)",
                    showocean=True,
                    oceancolor="rgb(230, 245, 255)",
                    projection_type='natural earth'
                ),
                coloraxis_colorbar=dict(
                    title=dict(text="기업 수", font=dict(size=12)),
                    len=0.6,
                    thickness=12,
                    x=1.02
                )
            )
            
            # 지도 클릭 이벤트 처리 (다중 선택 지원)
            world_map_key = f"world_map_{st.session_state.get('world_map_reset_counter', 0)}"
            
            # 지도 상단에 다중 선택 안내 추가
            st.caption("💡 Ctrl+클릭으로 여러 국가를 선택하여 비교할 수 있습니다")
            
            selected_country_points = st.plotly_chart(
                fig_exp, 
                use_container_width=True, 
                on_select="rerun", 
                selection_mode="points", 
                key=world_map_key
            )
            
            # 클릭된 국가 정보 저장 (다중 선택 지원)
            if selected_country_points and 'selection' in selected_country_points and 'points' in selected_country_points['selection']:
                if selected_country_points['selection']['points']:
                    # 선택된 모든 국가들 가져오기
                    clicked_countries = [point['location'] for point in selected_country_points['selection']['points']]
                    
                    if len(clicked_countries) == 1:
                        # 단일 선택: 기존 방식
                        st.session_state.selected_country = clicked_countries[0]
                        # 비교 목록에도 자동 추가
                        if 'country_comparison' not in st.session_state:
                            st.session_state.country_comparison = []
                        if clicked_countries[0] not in st.session_state.country_comparison:
                            st.session_state.country_comparison = [clicked_countries[0]]
                    else:
                        # 다중 선택: 비교 목록에 추가
                        st.session_state.country_comparison = clicked_countries[:5]  # 최대 5개
                        st.session_state.selected_country = clicked_countries[0]  # 첫 번째를 메인으로
            
            # 선택된 국가의 상세 정보 표시
            if 'selected_country' in st.session_state and st.session_state.selected_country:
                selected_country = st.session_state.selected_country
                country_data = merged_exp[merged_exp['Country'] == selected_country]
                
                if not country_data.empty:
                    country_info = country_data.iloc[0]
                    
                    # 국가 정보 헤더
                    st.markdown(f"### 📊 {selected_country} 상세 정보")
                    
                    # 메트릭 표시
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("기업 수", f"{country_info['company_count']:,}개")
                    with col2:
                        if pd.notna(country_info.get('Renewable')):
                            st.metric("신재생에너지 비율", f"{country_info['Renewable']:.1f}%")
                        else:
                            st.metric("신재생에너지 비율", "데이터 없음")
                    with col3:
                        if pd.notna(country_info.get('CO2')):
                            st.metric("CO₂ 배출량", f"{country_info['CO2']:,.0f}톤")
                        else:
                            st.metric("CO₂ 배출량", "데이터 없음")
                    
                    # 막대그래프 생성 (신재생에너지와 CO2 데이터가 있는 경우만)
                    if pd.notna(country_info.get('Renewable')) and pd.notna(country_info.get('CO2')):
                        # 전체 데이터에서 CO2 최대값 구하기
                        max_co2 = merged_exp['CO2'].max()
                        
                        # CO2를 0-100 스케일로 정규화 (최대값을 100으로)
                        co2_normalized = (country_info['CO2'] / max_co2) * 100
                        
                        # 데이터 준비 - 둘 다 0-100 스케일로 맞춤
                        chart_data = pd.DataFrame({
                            '지표': ['신재생에너지 비율 (%)', 'CO₂ 배출량 (정규화)'],
                            '값': [country_info['Renewable'], co2_normalized],
                            '원본값': [f"{country_info['Renewable']:.1f}%", f"{country_info['CO2']:,.0f}톤"],
                            '색상': ['#2E8B57', '#DC143C']  # 녹색, 빨간색
                        })
                        
                        fig_bar = px.bar(
                            chart_data,
                            x='지표',
                            y='값',
                            color='지표',
                            color_discrete_map={
                                '신재생에너지 비율 (%)': '#2E8B57',
                                'CO₂ 배출량 (정규화)': '#DC143C'
                            },
                            title=f"{selected_country}의 환경 지표 (0-100 스케일)",
                            height=300
                        )
                        
                        fig_bar.update_layout(
                            showlegend=False,
                            margin=dict(l=0, r=0, t=40, b=0),
                            xaxis_title="",
                            yaxis_title="정규화된 값 (0-100)",
                            yaxis=dict(range=[0, 100])  # Y축을 0-100으로 고정
                        )
                        
                        # 각 막대에 개별적으로 텍스트 설정
                        for i, trace in enumerate(fig_bar.data):
                            if i == 0:  # 신재생에너지
                                trace.text = [f"{country_info['Renewable']:.1f}%"]
                            else:  # CO2
                                trace.text = [f"{co2_normalized:.1f}%"]
                            trace.textposition = 'outside'
                        
                        st.plotly_chart(fig_bar, use_container_width=True)
                        
                        # 설명 추가
                        st.caption(f"💡 CO₂ 배출량은 전체 데이터 최대값({max_co2:,.0f}톤) 기준으로 정규화하여 신재생에너지 비율과 비교 가능하게 표시했습니다.")
                    else:
                        st.info("해당 국가의 환경 데이터가 부족하여 막대그래프를 표시할 수 없습니다.")
                    
                    # 초기화 버튼
                    if st.button("선택 초기화", key="reset_country_selection"):
                        if 'selected_country' in st.session_state:
                            del st.session_state.selected_country
                        st.session_state.world_map_reset_counter = st.session_state.get('world_map_reset_counter', 0) + 1
                        st.rerun()
                else:
                    st.warning(f"선택된 국가 '{selected_country}'의 데이터를 찾을 수 없습니다.")
            else:
                st.info("👆 위 지도에서 국가를 클릭하면 해당 국가의 탄소배출량과 신재생에너지 비율을 확인할 수 있습니다.")
        else:
            st.info("Choropleth에 표시할 데이터가 없습니다. (RE/CO₂ 매칭 확인)")

# ----------------------------
# 1.5. 다중 국가 비교 분석
# ----------------------------
st.markdown("#### 🔄 다중 국가 비교 분석")

if 'merged_exp' in locals() and not merged_exp.empty:
    # 비교 가능한 국가 목록 (환경 데이터가 있는 국가만)
    available_countries = merged_exp.dropna(subset=['Renewable', 'CO2'])['Country'].unique().tolist()
    
    if len(available_countries) >= 2:
        # 다중 선택 위젯
        col1, col2 = st.columns([3, 1])
        with col1:
            selected_countries = st.multiselect(
                "비교할 국가를 선택하세요 (최대 5개)",
                available_countries,
                default=[],
                max_selections=5,
                key="country_comparison"
            )
        with col2:
            if st.button("선택 초기화", key="clear_comparison"):
                # 위젯이 생성된 후에는 직접 수정할 수 없으므로 del 사용
                if 'country_comparison' in st.session_state:
                    del st.session_state.country_comparison
                st.rerun()
        
        if len(selected_countries) >= 2:
            # 선택된 국가들의 데이터 필터링
            comparison_data = merged_exp[merged_exp['Country'].isin(selected_countries)].copy()
            
            # 비교 차트 생성
            col_chart1, col_chart2 = st.columns(2)
            
            with col_chart1:
                # 재생에너지 비율 비교
                fig_renewable = px.bar(
                    comparison_data.sort_values('Renewable', ascending=False),
                    x='Country',
                    y='Renewable',
                    title="재생에너지 비율 비교 (%)",
                    color='Renewable',
                    color_continuous_scale='Greens',
                    height=400
                )
                fig_renewable.update_layout(
                    showlegend=False,
                    xaxis_title="국가",
                    yaxis_title="재생에너지 비율 (%)"
                )
                fig_renewable.update_traces(
                    texttemplate='%{y:.1f}%',
                    textposition='outside'
                )
                st.plotly_chart(fig_renewable, use_container_width=True)
            
            with col_chart2:
                # CO2 배출량 비교
                fig_co2 = px.bar(
                    comparison_data.sort_values('CO2', ascending=True),
                    x='Country',
                    y='CO2',
                    title="CO₂ 배출량 비교 (톤)",
                    color='CO2',
                    color_continuous_scale='Reds',
                    height=400
                )
                fig_co2.update_layout(
                    showlegend=False,
                    xaxis_title="국가",
                    yaxis_title="CO₂ 배출량 (톤)"
                )
                fig_co2.update_traces(
                    texttemplate='%{y:,.0f}',
                    textposition='outside'
                )
                st.plotly_chart(fig_co2, use_container_width=True)
            
            # 레이더 차트 (다차원 비교)
            st.markdown("#### 📊 종합 비교 (레이더 차트)")
            
            # 데이터 정규화 (0-100 스케일)
            comparison_normalized = comparison_data.copy()
            comparison_normalized['Renewable_norm'] = comparison_data['Renewable']
            comparison_normalized['CO2_norm'] = 100 - (comparison_data['CO2'] / comparison_data['CO2'].max() * 100)
            comparison_normalized['Company_norm'] = comparison_data['company_count'] / comparison_data['company_count'].max() * 100
            
            # 레이더 차트 데이터 준비
            radar_data = []
            for _, country in comparison_normalized.iterrows():
                radar_data.extend([
                    dict(Country=country['Country'], Metric='재생에너지', Value=country['Renewable_norm']),
                    dict(Country=country['Country'], Metric='CO₂ 배출량', Value=country['CO2_norm']),
                    dict(Country=country['Country'], Metric='기업활동', Value=country['Company_norm'])
                ])
            
            radar_df = pd.DataFrame(radar_data)
            
            fig_radar = px.line_polar(
                radar_df,
                r='Value',
                theta='Metric',
                color='Country',
                line_close=True,
                title="국가별 종합 성과 비교 (0-100 스케일)",
                height=500
            )
            fig_radar.update_traces(fill='toself', opacity=0.3)
            fig_radar.update_layout(
                polar=dict(
                    radialaxis=dict(visible=True, range=[0, 100])
                )
            )
            st.plotly_chart(fig_radar, use_container_width=True)
            
            # 비교 테이블
            st.markdown("#### 📋 상세 비교표")
            
            # 테이블용 데이터 준비
            table_data = comparison_data[['Country', 'company_count', 'Renewable', 'CO2']].copy()
            table_data['Renewable'] = table_data['Renewable'].round(1).astype(str) + '%'
            table_data['CO2'] = table_data['CO2'].apply(lambda x: f"{x:,.0f}톤")
            table_data['company_count'] = table_data['company_count'].apply(lambda x: f"{x:,}개")
            table_data.columns = ['국가', '기업 수', '재생에너지 비율', 'CO₂ 배출량']
            
            # 순위 추가
            comparison_temp = merged_exp[merged_exp['Country'].isin(selected_countries)].copy()
            comparison_temp['재생에너지_순위'] = comparison_temp['Renewable'].rank(ascending=False).astype(int)
            comparison_temp['CO2_순위'] = comparison_temp['CO2'].rank(ascending=True).astype(int)  # 낮을수록 좋음
            comparison_temp['기업수_순위'] = comparison_temp['company_count'].rank(ascending=False).astype(int)
            
            rank_data = comparison_temp[['Country', '재생에너지_순위', 'CO2_순위', '기업수_순위']].copy()
            rank_data.columns = ['국가', '재생에너지 순위', 'CO₂ 순위', '기업 수 순위']
            
            col_table1, col_table2 = st.columns(2)
            with col_table1:
                st.markdown("**기본 정보**")
                st.dataframe(table_data, use_container_width=True, hide_index=True)
            with col_table2:
                st.markdown("**순위 (선택된 국가 내)**")
                st.dataframe(rank_data, use_container_width=True, hide_index=True)
            
            # 인사이트 제공
            st.markdown("#### 💡 분석 인사이트")
            
            best_renewable = comparison_data.loc[comparison_data['Renewable'].idxmax(), 'Country']
            best_co2 = comparison_data.loc[comparison_data['CO2'].idxmin(), 'Country']
            most_companies = comparison_data.loc[comparison_data['company_count'].idxmax(), 'Country']
            
            insight_col1, insight_col2, insight_col3 = st.columns(3)
            with insight_col1:
                st.success(f"🌱 **재생에너지 선도국**\n{best_renewable}")
            with insight_col2:
                st.success(f"🌍 **환경 친화적**\n{best_co2}")
            with insight_col3:
                st.info(f"🏭 **기업 활동 활발**\n{most_companies}")
            
                
        elif len(selected_countries) == 1:
            st.info("비교를 위해 최소 2개 국가를 선택해주세요.")
        else:
            st.info("👆 위에서 비교하고 싶은 국가들을 선택해주세요.")
    else:
        st.warning("비교 가능한 국가가 부족합니다. (환경 데이터가 있는 국가 2개 이상 필요)")
else:
    st.info("국가 비교를 위한 데이터가 없습니다.")

# ----------------------------
# 2. 세계 수출 국가 테이블
# ----------------------------
st.markdown("#### 🌍 세계 수출 국가 테이블")

# 테이블 뷰 토글 버튼
col1, col2 = st.columns([1, 4])
with col1:
    if st.button("📊 집계 테이블" if st.session_state.get('show_detailed_export', False) else "📋 전체 기업", 
                 key="toggle_export_table"):
        st.session_state.show_detailed_export = not st.session_state.get('show_detailed_export', False)
        st.rerun()

# 테이블 표시
if st.session_state.get('show_detailed_export', False):
    # 전체 기업 테이블 표시
    if not exp_df.empty:
        st.caption("💡 모든 수출 기업의 상세 정보")
        # 한글 컬럼명으로 표시용 복사본 생성
        display_exp = exp_df.copy()
        # 일반적인 컬럼명들을 한글로 변경
        column_mapping = {
            'Company name': '회사명',
            'Country': '국가',
            'City': '도시',
            'Turnover (USD)': '매출액(USD)',
            'Export value': '수출액',
            'Import value': '수입액',
            'Address': '주소',
            'Phone': '전화번호',
            'Email': '이메일',
            'Website': '웹사이트',
            'Number of employees': '직원수',
            'Number of product or service categories traded': '연관된 카테고리수'
        }
        # 존재하는 컬럼만 변경
        existing_columns = {k: v for k, v in column_mapping.items() if k in display_exp.columns}
        display_exp = display_exp.rename(columns=existing_columns)
        st.dataframe(display_exp, use_container_width=True, height=300)
    else:
        st.info("표시할 수출 데이터가 없습니다.")
else:
    # 집계된 국가별 테이블 표시
    if 'merged_exp' in locals() and not merged_exp.empty:
        st.caption("💡 국가별 기업 수 및 환경 데이터 집계")
        # 한글 컬럼명으로 표시용 복사본 생성
        display_merged = merged_exp.sort_values("company_count", ascending=False).copy()
        display_merged = display_merged.rename(columns={
            'Country': '국가',
            'company_count': '기업 수',
            'Renewable': '재생에너지 비율(%)',
            'CO2': 'CO₂ 배출량(톤)'
        })
        st.dataframe(display_merged, use_container_width=True, height=300)
    elif not exp_df.empty:
        st.dataframe(exp_df, use_container_width=True, height=300)
    else:
        st.info("표시할 수출 데이터가 없습니다.")

# ----------------------------
# 3. 대한민국 수입 기업 지도
# ----------------------------
st.markdown("---")
st.markdown('<div class="section-header">🇰🇷 대한민국 수입 기업</div>', unsafe_allow_html=True)
st.caption("💡 원의 크기는 기업 수를 나타냅니다")
if imp_df.empty:
    st.info("표시할 수입 데이터가 없습니다.")
else:
    c_city = pick_col(imp_df.columns, ["City"])
    c_comp = pick_col(imp_df.columns, ["Company name"])
    c_rev  = pick_col(imp_df.columns, ["Turnover (USD)"])

    if c_city:
        # 원본 DF를 변경하지 않기 위해 복사본에서만 좌표 컬럼 생성
        view = imp_df[[c for c in [c_comp, c_city, c_rev] if c]].copy()
        view = view.assign(
            Latitude=view[c_city].map(lambda x: city_coords_en.get(str(x), (None, None))[0]),
            Longitude=view[c_city].map(lambda x: city_coords_en.get(str(x), (None, None))[1]),
        ).dropna(subset=["Latitude", "Longitude"])

        if not view.empty:
            # 테이블 필터 상태 확인하여 지도에도 반영
            if 'selected_city' in st.session_state and st.session_state.selected_city and st.session_state.selected_city != "전체":
                # 특정 도시가 선택된 경우 해당 도시만 표시
                view_filtered = view[view[c_city] == st.session_state.selected_city]
            else:
                # 전체 표시
                view_filtered = view
            
            if not view_filtered.empty:
                # 도시별 집계
                city_agg = view_filtered.groupby(c_city, dropna=True).agg({
                    'Latitude': 'first',
                    'Longitude': 'first'
                }).reset_index()
                city_agg['company_count'] = view_filtered.groupby(c_city, dropna=True).size().values
                
                # 크기 정규화: 최소 크기를 보장하여 작은 도시도 보이게 함
                min_size = 3
                max_count = city_agg['company_count'].max()
                city_agg['normalized_size'] = city_agg['company_count'].apply(
                    lambda x: min_size + (x / max_count) * 5  # 3~8 범위로 정규화
                )
                
                # 도시별 고정 색상 매핑 (각 도시마다 고유한 진한 색상)
                city_color_map = {
                        "Seoul": "#E53E3E",          # 진한 빨간색
                        "Incheon": "#319795",        # 진한 청록색
                        "Busan": "#3182CE",          # 진한 파란색
                        "Daegu": "#38A169",          # 진한 녹색
                        "Daejeon": "#D69E2E",        # 진한 노란색
                        "Ulsan": "#9F7AEA",          # 진한 보라색
                        "Suwon": "#805AD5",          # 진한 자주색
                        "Goyang-Si": "#DD6B20",      # 진한 주황색
                        "Bucheon": "#C53030",        # 진한 적색
                        "Seongnam": "#2B6CB0",       # 진한 남색
                        "Siheung": "#B7791F",        # 진한 갈색
                        "Cheonan": "#2F855A",        # 진한 초록색
                        "Haman": "#C05621",          # 진한 오렌지
                        "Yangsan-Gun": "#553C9A",    # 진한 보라
                        "Ansan": "#1A365D",          # 진한 네이비
                        "Yongin-Gun": "#744210",     # 진한 브라운
                        "Yeongcheon": "#22543D",     # 진한 포레스트
                        "Gyeongsan": "#9C4221",      # 진한 러스트
                        "Pohang": "#44337A",         # 진한 퍼플
                        "Kwangyang": "#1A202C",      # 진한 차콜
                        "Osan": "#652B19",           # 진한 마룬
                        "Anyang": "#2A4365",         # 진한 스틸블루
                        "Gumi": "#276749",           # 진한 시그린
                        "Paju": "#975A16",           # 진한 골드
                        "Pyeongtaek": "#4A5568",     # 진한 그레이
                        "Changwon": "#9C2A2A",       # 진한 크림슨
                        "Suncheon": "#2C5282",       # 진한 로얄블루
                        "Anseong": "#68D391",        # 밝은 민트
                        "Gimpo": "#F6AD55",          # 밝은 오렌지
                        "Gunpo": "#FC8181",          # 밝은 코랄
                        "Cheongju": "#90CDF4",       # 밝은 스카이
                        "Gimcheon": "#C6F6D5",       # 밝은 그린
                        "Umsong": "#FED7D7",         # 밝은 핑크
                        "Gyeonggi-do": "#E9D8FD",    # 밝은 라벤더
                        "Hwaseong": "#BEE3F8",       # 밝은 블루
                        "Gwangju": "#38B2AC"         # 진한 틸색
                }
                city_agg['color'] = city_agg[c_city].map(city_color_map)
                
                fig_imp = px.scatter_mapbox(
                        city_agg,
                        lat="Latitude", lon="Longitude",
                        size="normalized_size",
                        color=c_city,
                        color_discrete_map=city_color_map,
                        hover_name=c_city,
                        hover_data={'company_count': True, 'Latitude': True, 'Longitude': True, 'normalized_size': False},
                        zoom=6, height=520,
                        size_max=8,
                        labels={
                            c_city: '도시', 
                            'company_count': '기업 수',
                            'Latitude': '위도',
                            'Longitude': '경도',
                            'normalized_size': False
                    }
                )
                fig_imp.update_traces(
                    marker=dict(
                        opacity=0.85,
                        sizemode='diameter'
                    )
                )
                fig_imp.update_layout(
                    mapbox_style='open-street-map',
                    mapbox=dict(center=dict(lat=36.5, lon=127.5), zoom=6),
                    margin=dict(l=0, r=0, t=10, b=0),
                    legend=dict(
                        orientation="v",
                        yanchor="top",
                        y=1,
                        xanchor="left",
                        x=1.02
                    )
                )
                # 지도 클릭 이벤트 처리 (초기화 시 차트 리렌더링)
                chart_key = f"map_chart_{st.session_state.get('chart_reset_counter', 0)}"
                selected_points = st.plotly_chart(fig_imp, use_container_width=True, on_select="rerun", selection_mode="points", key=chart_key)
                
                # 클릭된 도시 정보 저장
                if selected_points and 'selection' in selected_points and 'points' in selected_points['selection']:
                    if selected_points['selection']['points']:
                        clicked_city = selected_points['selection']['points'][0]['hovertext']
                        st.session_state.selected_city = clicked_city
                else:
                    st.info("선택된 도시에 표시할 데이터가 없습니다.")
        else:
            # 좌표 매칭 실패 시: 도시별 기업 수 막대 (원본 변경 없음)
            cnt = (imp_df.groupby(c_city, dropna=True)
                          .size()
                          .reset_index(name="company_count")
                          .sort_values("company_count", ascending=False)
                          .head(30))
            fig_bar = px.bar(cnt, x="company_count", y=c_city, orientation="h",
                             height=520, title="도시별 기업 수 (상위 30)")
            fig_bar.update_layout(margin=dict(l=0, r=0, t=40, b=0))
            st.plotly_chart(fig_bar, use_container_width=True)
    else:
        st.info("City 컬럼이 없어 지도/막대 모두 표시할 수 없습니다.")

# ----------------------------
# 4. 대한민국 수입 기업 테이블
# ----------------------------
st.markdown("#### 🇰🇷 대한민국 수입 기업 테이블")

# 도시 필터 추가
if not imp_df.empty and c_city:
    col_filter1, col_filter2 = st.columns([2, 1])
    with col_filter1:
        available_cities = sorted(imp_df[c_city].dropna().unique().tolist())
        # 필터 초기화 플래그 확인
        if st.session_state.get('filter_reset', False):
            default_index = 0
            st.session_state.filter_reset = False
        else:
            default_index = 0 if 'selected_city' not in st.session_state else (
                available_cities.index(st.session_state.selected_city) + 1 
                if st.session_state.selected_city in available_cities else 0
            )
        
        selected_city_filter = st.selectbox(
            "도시 선택", 
            ["전체"] + available_cities,
            index=default_index
        )
    with col_filter2:
        if st.button("필터 초기화", key="reset_filter"):
            # 모든 도시 선택 상태 초기화
            if 'selected_city' in st.session_state:
                del st.session_state.selected_city
            # 지도 차트 리셋을 위한 카운터 증가
            st.session_state.chart_reset_counter = st.session_state.get('chart_reset_counter', 0) + 1
            st.session_state.filter_reset = True
            st.rerun()
    
    # 테이블 필터링 및 세션 상태 업데이트
    if selected_city_filter == "전체":
        filtered_df = imp_df
        # 전체 선택 시 세션 상태 초기화
        if 'selected_city' in st.session_state:
            del st.session_state.selected_city
            st.rerun()  # 지도 즉시 업데이트
    else:
        # 드롭다운에서 특정 도시 선택 시
        filtered_df = imp_df[imp_df[c_city] == selected_city_filter]
        # 세션 상태가 변경된 경우에만 rerun
        if st.session_state.get('selected_city') != selected_city_filter:
            st.session_state.selected_city = selected_city_filter
            st.rerun()  # 지도 즉시 업데이트
        st.info(f"선택된 도시: **{selected_city_filter}** ({len(filtered_df)}개 기업)")
        
    # 한글 컬럼명으로 표시용 복사본 생성
    display_imp = filtered_df.copy()
    # 일반적인 컬럼명들을 한글로 변경
    column_mapping = {
        'Company name': '회사명',
        'Country': '국가',
        'City': '도시',
        'Turnover (USD)': '매출액(USD)',
        'Export value': '수출액',
        'Import value': '수입액',
        'Address': '주소',
        'Phone': '전화번호',
        'Email': '이메일',
        'Website': '웹사이트',
        'Number of employees': '직원수',
        'Number of product or service categories traded': '연관된 카테고리수(HSCODE)'
    }
    # 존재하는 컬럼만 변경
    existing_columns = {k: v for k, v in column_mapping.items() if k in display_imp.columns}
    display_imp = display_imp.rename(columns=existing_columns)
    st.dataframe(display_imp, use_container_width=True, height=360)
else:
    st.info("표시할 수입 데이터가 없습니다.")