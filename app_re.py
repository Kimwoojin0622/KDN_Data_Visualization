# app_refactored.py
# -*- coding: utf-8 -*-
# ============================================================
# HS코드 기반 수출 × 환경 리스크 대시보드
# 메인: 탄소집약도, CO2, GDP | 조연: 재생에너지
# ============================================================

import os
import glob
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import numpy as np
from sklearn.linear_model import LinearRegression

# ========== 설정 ==========
BASE_DIR = os.path.join(os.path.dirname(__file__), "Data")
st.set_page_config(page_title="국가별 환경 리스크 분석 대시보드", layout="wide", page_icon="🌍")

# ========== CSS 스타일 ==========
st.markdown("""
<style>
    .main-title {
        background: linear-gradient(90deg, #27AE60 0%, #229954 100%);
        color: white;
        padding: 1.5rem 2rem;
        border-radius: 15px;
        text-align: center;
        margin-bottom: 2rem;
        box-shadow: 0 4px 15px rgba(0,0,0,0.2);
        font-size: 2.2rem;
        font-weight: 700;
    }
    .section-header {
        background: linear-gradient(135deg, #16A085 0%, #138D75 100%);
        color: white;
        padding: 1.2rem 2rem;
        border-radius: 12px;
        margin: 1.5rem 0 1rem 0;
        box-shadow: 0 3px 15px rgba(0,0,0,0.15);
        font-size: 1.8rem;
        font-weight: 700;
    }
    .info-box {
        background: linear-gradient(135deg, #34495E 0%, #2C3E50 100%);
        color: white;
        padding: 0.8rem 1.2rem;
        border-radius: 8px;
        margin: 0.5rem 0;
        font-weight: 500;
    }
    .metric-main {
        background: linear-gradient(135deg, #E74C3C 0%, #C0392B 100%);
        color: white;
        padding: 1rem;
        border-radius: 10px;
        text-align: center;
        margin: 0.5rem 0;
    }
    .metric-sub {
        background: linear-gradient(135deg, #95A5A6 0%, #7F8C8D 100%);
        color: white;
        padding: 0.8rem;
        border-radius: 8px;
        text-align: center;
        margin: 0.5rem 0;
        font-size: 0.9rem;
    }
    .stButton > button {
        background: linear-gradient(45deg, #3498DB, #2980B9);
        color: white;
        border: none;
        border-radius: 25px;
        padding: 0.5rem 1.5rem;
        font-weight: 600;
        transition: all 0.3s ease;
    }
    .stButton > button:hover {
        background: linear-gradient(45deg, #2980B9, #21618C);
        transform: translateY(-2px);
        box-shadow: 0 4px 15px rgba(0,0,0,0.3);
    }

        /* Streamlit 기본 상단 여백 제거 */
    .block-container {
        padding-top: 1rem;
    }

    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="main-title">🌍 국가별 환경 리스크 분석 대시보드</div>', unsafe_allow_html=True)

# ========== 데이터 로더 ==========
@st.cache_data
def load_csv(path):
    """다양한 인코딩으로 CSV 파일 읽기"""
    for enc in ["utf-8-sig", "cp949", "utf-8", "latin1"]:
        try:
            return pd.read_csv(path, encoding=enc, low_memory=False)
        except:
            continue
    raise Exception(f"파일을 읽을 수 없습니다: {path}")

# ========== 파일 확인 및 로드 ==========
PATH_RECO2 = os.path.join(BASE_DIR, "CO2_N_Renewable_Merged_TimeSeires.csv")

if not os.path.exists(PATH_RECO2):
    st.error(f"환경 데이터 파일을 찾을 수 없습니다: {PATH_RECO2}")
    st.stop()

# HS코드 파일 목록
hscode_files = sorted(glob.glob(os.path.join(BASE_DIR, "hscode_*.csv")))
if not hscode_files:
    st.error("HS코드 파일을 찾을 수 없습니다.")
    st.stop()

# HS코드 옵션 추출
hs_options = [os.path.basename(f).replace("hscode_", "").replace(".csv", "") for f in hscode_files]

# 제거할 HS 코드 목록 (파일을 삭제한 코드들)
excluded_hs_codes = ['33', '39', '84', '85', '90', '94', '54', '56', '71', '34']

# HS코드 필터링
hs_options = [code for code in hs_options if code not in excluded_hs_codes]

# ========== HS코드 분류 사전 ==========
HS_CLASSIFICATION = {
    "15": "동물성·식물성·미생물성 지방과 기름 및 이들의 분해생산물, 조제한 식용 지방과 동물성·식물성 왁스",
    "29": "유기화학품",
    "30": "의료용품",
    "32": "유연용·염색용 추출물, 탄닌과 이들의 유도체, 염료·안료와 그 밖의 착색제, 페인트·바니시, 퍼티와 그 밖의 메스틱, 잉크",
    "33": "정유와 레지노이드, 조제향료와 화장품·화장용품",
    "34": "비누·유기계면활성제·조제 세제·조제 윤활제·인조 왁스·조제 왁스·광택용이나 연마용 조제품·양초와 이와 유사한 물품·조형용 페이스트·치과용 왁스와 플리스터를 기본 재료로 한 치과용 조제품",
    "35": "단백질계 물질, 변성전분, 글루, 효소",
    "38": "각종 화학공업 생산품",
    "39": "플라스틱과 그 제품",
    "40": "고무와 그 제품",
    "51": "양모·동물의 부드러운 털이나 거친 털·말의 털로 만든 실과 직물",
    "54": "인조필라멘트, 인조방직용 섬유재료의 스트립과 이와 유사한 것",
    "56": "워딩·펠트·부직포, 특수사, 끈·배의 밧줄·로프·케이블과 이들의 제품",
    "59": "침투·도포·피복하거나 적층한 방직용 섬유의 직물, 공업용인 방직용 섬유제품",
    "60": "메리야스 편물과 뜨개질 편물",
    "68": "돌·플라스터·시멘트·석면·운모나 이와 유사한 재료의 제품",
    "70": "유리와 유리제품",
    "71": "천연진주·양식진주·귀석·반귀석·귀금속·귀금속을 입힌 금속과 이들의 제품, 모조 신변장식용품, 주화",
    "73": "철강의 제품",
    "74": "구리와 그 제품",
    "76": "알루미늄과 그 제품",
    "82": "비금속으로 만든 공구·도구·칼붙이·스푼·포크, 이들의 부분품",
    "84": "원자로·보일러·기계류와 이들의 부분품",
    "85": "전기기기와 그 부분품, 녹음기·음성 재생기·텔레비전의 영상과 음성의 기록기·재생기와 이들의 부분품·부속품",
    "87": "철도용이나 궤도용 외의 차량과 그 부분품·부속품",
    "90": "광학기기·사진용 기기·영화용 기기·측정기기·검사기기·정밀기기·의료용 기기, 이들의 부분품과 부속품",
    "94": "가구, 침구·매트리스·매트리스 서포트·쿠션과 이와 유사한 물품, 다른 류로 분류되지 않은 조명기구, 조명용 사인·조명용 네임플레이트와 이와 유사한 물품, 조립식 건출물"
}

# ========== 지도 표시 모드 선택 ==========
map_mode = st.radio(
    "지도 표시 모드 선택",
    ["탄소집약도", "기업 수"],
    horizontal=True,
    help="탄소집약도: 환경 효율성 표시 | 기업 수: HS코드별 국가의 기업 수 표시"
)

# ========== HS코드 선택 (기업 수 모드일 때만 표시) ==========
if map_mode == "기업 수":
    # HS코드와 한글 설명을 함께 표시하는 옵션 생성
    hs_options_with_desc = [f"{code} - {HS_CLASSIFICATION.get(code, '분류 정보 없음')}" for code in hs_options]
    
    sel_hs_with_desc = st.selectbox("📦 HS코드 선택", hs_options_with_desc, index=0)
    
    # 선택된 값에서 HS코드만 추출
    sel_hs = sel_hs_with_desc.split(" - ")[0]
    
    hs_desc = HS_CLASSIFICATION.get(sel_hs, "분류 정보 없음")
    st.markdown(f'<div class="info-box">📋 <strong>HS CODE {sel_hs}</strong>  ▶  [{hs_desc}]</div>', unsafe_allow_html=True)
else:
    # 탄소집약도 모드일 때는 기본 HS코드 사용 (첨번째)
    sel_hs = hs_options[0]

# ========== Export 데이터 로드 ==========
selected_file = os.path.join(BASE_DIR, f"hscode_{sel_hs}.csv")
if not os.path.exists(selected_file):
    st.error(f"파일을 찾을 수 없습니다: {selected_file}")
    st.stop()

exp_df = load_csv(selected_file)

if exp_df.empty:
    st.warning("데이터가 없습니다.")
    st.stop()

# ========== 환경 데이터 로드 (시계열 전체) ==========
reco2_raw = load_csv(PATH_RECO2)

# 숫자형 변환
for col in ['CO2', 'Renewable', 'GDP', 'Carbon_Intensity']:
    if col in reco2_raw.columns:
        reco2_raw[col] = pd.to_numeric(reco2_raw[col], errors='coerce')

# 최신 연도 데이터
if 'Year' in reco2_raw.columns:
    latest_year = reco2_raw['Year'].max()
    reco2 = reco2_raw[reco2_raw['Year'] == latest_year].copy()
else:
    reco2 = reco2_raw.copy()
    latest_year = 2023

# 필요한 컬럼만 선택
reco2 = reco2[['Country', 'CO2', 'Renewable', 'GDP', 'Carbon_Intensity']].copy()

# CO2를 Gt 단위로
reco2['CO2_Gt'] = reco2['CO2'] / 1e9

# ========== 국가별 집계 ==========
if 'Country' not in exp_df.columns:
    st.error("Export 데이터에 'Country' 컬럼이 없습니다.")
    st.stop()

grouped = exp_df.groupby('Country', dropna=True).size().reset_index(name="company_count")
merged_exp = grouped.merge(reco2, on="Country", how="left")

# 기업당 CO2 계산
merged_exp['CO2_per_company'] = merged_exp['CO2'] / merged_exp['company_count']

# ========== 세계 수출 국가 분석 ==========
# 섹션 헤더를 모드에 따라 다르게 표시
if map_mode == "기업 수":
    st.markdown(f'<div class="section-header">HS CODE {sel_hs} 수출 국가 환경 리스크 지도</div>', unsafe_allow_html=True)
else:
    st.markdown(f'<div class="section-header">국가별 환경 리스크 지도</div>', unsafe_allow_html=True)

if map_mode == "기업 수":
    st.caption("🖱️ 국가를 클릭하면 상세 환경 지표를 확인할 수 있습니다 | 색상: 기업 수 (진할수록 많음)")
else:
    st.caption("🖱️ 국가를 클릭하면 상세 환경 지표를 확인할 수 있습니다 | 색상: 탄소집약도 (빨강=높음/위험, 초록=낮음/안전)")

if not merged_exp.empty:
    # 로그 변환 (log1p = log(1+x) → 0값 처리)
    merged_exp['CI_Log'] = np.log1p(merged_exp['Carbon_Intensity'])
    
    # 지도 생성 (모드에 따라)
    if map_mode == "기업 수":
        # 기업 수에 '개' 단위 추가
        merged_exp['company_count_display'] = merged_exp['company_count'].apply(lambda x: f"{int(x):,}개" if pd.notna(x) else "N/A")
        
        fig_exp = px.choropleth(
            merged_exp,
            locations="Country",
            locationmode="country names",
            color="company_count",
            hover_name="Country",
            hover_data={
                "company_count_display": True,
                "company_count": False
            },
            color_continuous_scale='Blues',
            height=500,
            labels={
                "Country": "국가",
                "company_count_display": "기업 수"
            }
        )
        colorbar_title = "기업 수"
    else:
        fig_exp = px.choropleth(
            merged_exp,
            locations="Country",
            locationmode="country names",
            color="CI_Log",
            hover_name="Country",
            hover_data={
                "Carbon_Intensity": ":.1f",
                "CI_Log": False
            },
            color_continuous_scale='RdYlGn_r',
            height=500,
            labels={
                "Country": "국가",
                "Carbon_Intensity": "탄소집약도"
            }
        )
        colorbar_title = "탄소집약도<br>(로그 스케일)"
    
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
            title=dict(text=colorbar_title, font=dict(size=11)),
            len=0.6,
            thickness=12
        ),
        hoverlabel=dict(
            bgcolor="white",
            font_size=14,
            font_family="Arial",
            font_color="black",
            bordercolor="#ddd"
        )
    )
    
    # hover 템플릿 커스터마이징
    if map_mode == "기업 수":
        fig_exp.update_traces(
            hovertemplate='<b>%{hovertext}</b><br>기업 수: %{customdata[0]}<extra></extra>'
        )
    else:
        fig_exp.update_traces(
            hovertemplate='<b>%{hovertext}</b><br>탄소집약도: %{customdata[0]:.1f}<extra></extra>'
        )
    
    st.caption("💡 Shift+클릭으로 여러 국가를 선택하여 비교할 수 있습니다")
    
    world_map_key = f"world_map_{st.session_state.get('world_map_reset_counter', 0)}"
    selected_country_points = st.plotly_chart(
        fig_exp, 
        use_container_width=True, 
        on_select="rerun", 
        selection_mode="points", 
        key=world_map_key
    )
    
    # 클릭된 국가 정보 저장
    if selected_country_points and 'selection' in selected_country_points and 'points' in selected_country_points['selection']:
        if selected_country_points['selection']['points']:
            clicked_countries = [point['location'] for point in selected_country_points['selection']['points']]
            
            if len(clicked_countries) == 1:
                # 단일 국가 선택: 상세 정보 표시 모드
                st.session_state.selected_country = clicked_countries[0]
                st.session_state.country_comparison = []
                st.session_state.comparison_mode = False
            else:
                # 다중 국가 선택: 비교 모드로 전환
                st.session_state.country_comparison = clicked_countries[:5]
                st.session_state.selected_country = None
                st.session_state.comparison_mode = True
    
    # 단일 국가 상세 정보 (1개만 선택된 경우)
    if 'selected_country' in st.session_state and st.session_state.selected_country and not st.session_state.get('comparison_mode', False):
        selected_country = st.session_state.selected_country
        country_data = merged_exp[merged_exp['Country'] == selected_country]
        
        if not country_data.empty:
            country_info = country_data.iloc[0]
            
            st.markdown(f"### 🎯 {selected_country} 환경 리스크 분석")
            
            # 메인 지표 (크게)
            st.markdown("#### 📊 핵심 환경 지표")
            
            # 세 번째 지표 선택 라디오 버튼
            third_metric = st.radio(
                "세 번째 지표 선택", 
                ["재생에너지", "GDP"], 
                horizontal=True, 
                key='third_metric_choice',
                help="재생에너지: 친환경 에너지 소비 비중 | GDP: 경제 규모"
            )
            
            # 중앙값 및 순위 계산
            ci_median = merged_exp['Carbon_Intensity'].median()
            co2_median = merged_exp['CO2_Gt'].median()
            renewable_median = merged_exp['Renewable'].median()
            gdp_median = merged_exp['GDP'].median()
            
            # 순위 계산
            merged_exp['ci_rank'] = merged_exp['Carbon_Intensity'].rank(ascending=True, method='min')
            merged_exp['co2_rank'] = merged_exp['CO2_Gt'].rank(ascending=True, method='min')
            merged_exp['renewable_rank'] = merged_exp['Renewable'].rank(ascending=False, method='min')
            merged_exp['gdp_rank'] = merged_exp['GDP'].rank(ascending=False, method='min')
            
            # 전체 국가 수
            ci_total = merged_exp['Carbon_Intensity'].notna().sum()
            co2_total = merged_exp['CO2_Gt'].notna().sum()
            renewable_total = merged_exp['Renewable'].notna().sum()
            gdp_total = merged_exp['GDP'].notna().sum()
            
            # 순위 계산 후 country_info 업데이트
            country_data_updated = merged_exp[merged_exp['Country'] == selected_country]
            country_info = country_data_updated.iloc[0]

            #
            col1, col2, col3 = st.columns(3)

            with col1:
                ci_value = country_info.get('Carbon_Intensity', 0)
                if pd.notna(ci_value):
                    # 탄소집약도 등급 (사분위수 기반)
                    ci_q25 = merged_exp['Carbon_Intensity'].quantile(0.25)
                    ci_q50 = merged_exp['Carbon_Intensity'].quantile(0.50)
                    ci_q75 = merged_exp['Carbon_Intensity'].quantile(0.75)
                    
                    # 낮을수록 좋으므로 역순
                    if ci_value <= ci_q25:
                        grade = "🟢 우수"
                        color = "background: linear-gradient(135deg, #27AE60 0%, #229954 100%);"
                    elif ci_value <= ci_q50:
                        grade = "🟡 양호"
                        color = "background: linear-gradient(135deg, #F39C12 0%, #E67E22 100%);"
                    elif ci_value <= ci_q75:
                        grade = "🟠 보통"
                        color = "background: linear-gradient(135deg, #E67E22 0%, #D35400 100%);"
                    else:
                        grade = "🔴 주의"
                        color = "background: linear-gradient(135deg, #E74C3C 0%, #C0392B 100%);"
                    
                    # 순위 가져오기
                    ci_rank = country_info.get('ci_rank', 1)
                    
                    st.markdown(f"""
                    <div style="{color} color: white; padding: 1.5rem; border-radius: 10px; text-align: center;">
                        <div style="font-size: 0.9rem; opacity: 0.9;">탄소집약도</div>
                        <div style="font-size: 2rem; font-weight: bold; margin: 0.5rem 0;">{ci_value:.1f} / {ci_median:.1f} <span style="font-size: 0.7rem; opacity: 0.7;">(실제값/중앙값)</span></div>
                        <div style="font-size: 0.9rem; opacity: 0.8; margin-top: 0.2rem;">순위: {ci_rank:.0f}/{ci_total}위</div>
                        <div style="font-size: 1rem; margin-top: 0.5rem;">{grade}</div>
                        <div style="font-size: 0.8rem; opacity: 0.8; margin-top: 0.5rem;">CO₂/GDP 효율성</div>
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    st.metric("탄소집약도", "데이터 없음")
            
            with col2:
                co2_value = country_info.get('CO2_Gt', 0)
                if pd.notna(co2_value):
                    # 순위 가져오기
                    co2_rank = country_info.get('co2_rank', 1)
                    
                    st.markdown(f"""
                    <div style="background: linear-gradient(135deg, #E74C3C 0%, #C0392B 100%); color: white; padding: 1.5rem; border-radius: 10px; text-align: center;">
                        <div style="font-size: 0.9rem; opacity: 0.9;">CO₂ 배출량</div>
                        <div style="font-size: 2rem; font-weight: bold; margin: 0.5rem 0;">{co2_value:.2f} / {co2_median:.2f} <span style="font-size: 0.7rem; opacity: 0.7;">(실제값/중앙값)</span></div>
                        <div style="font-size: 0.9rem; opacity: 0.8; margin-top: 0.2rem;">순위: {co2_rank:.0f}/{co2_total}위</div>
                        <div style="font-size: 1rem; margin-top: 0.5rem;">Gt (기가톤)</div>
                        <div style="font-size: 0.8rem; opacity: 0.8; margin-top: 0.5rem;">전체 환경 영향</div>
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    st.metric("CO₂ 배출량", "데이터 없음")
            #
            with col3:
                if third_metric == "재생에너지":
                    renewable_value = country_info.get('Renewable', 0)
                    if pd.notna(renewable_value):
                        # 재생에너지 등급 (사분위수 기반)
                        renewable_q25 = merged_exp['Renewable'].quantile(0.25)
                        renewable_q50 = merged_exp['Renewable'].quantile(0.50)
                        renewable_q75 = merged_exp['Renewable'].quantile(0.75)
                        
                        # 높을수록 좋음
                        if renewable_value >= renewable_q75:
                            grade = "🟢 우수"
                            color = "background: linear-gradient(135deg, #27AE60 0%, #229954 100%);"
                        elif renewable_value >= renewable_q50:
                            grade = "🟡 양호"
                            color = "background: linear-gradient(135deg, #F39C12 0%, #E67E22 100%);"
                        elif renewable_value >= renewable_q25:
                            grade = "🟠 보통"
                            color = "background: linear-gradient(135deg, #E67E22 0%, #D35400 100%);"
                        else:
                            grade = "🔴 주의"
                            color = "background: linear-gradient(135deg, #E74C3C 0%, #C0392B 100%);"
                        
                        # 순위 가져오기
                        renewable_rank = country_info.get('renewable_rank', 1)
                        
                        st.markdown(f"""
                        <div style="{color} color: white; padding: 1.5rem; border-radius: 10px; text-align: center;">
                            <div style="font-size: 0.9rem; opacity: 0.9;">재생에너지</div>
                            <div style="font-size: 2rem; font-weight: bold; margin: 0.5rem 0;">{renewable_value:.1f} / {renewable_median:.1f} <span style="font-size: 0.7rem; opacity: 0.7;">(실제값/중앙값)</span></div>
                            <div style="font-size: 0.9rem; opacity: 0.8; margin-top: 0.2rem;">순위: {renewable_rank:.0f}/{renewable_total}위</div>
                            <div style="font-size: 1rem; margin-top: 0.5rem;">{grade}</div>
                            <div style="font-size: 0.8rem; opacity: 0.8; margin-top: 0.5rem;">재생 에너지 비중 (%)</div>
                        </div>
                        """, unsafe_allow_html=True)
                        
                    else:
                        st.metric("재생에너지", "데이터 없음")
                elif third_metric == "GDP":
                    gdp_value = country_info.get('GDP', 0)
                    if pd.notna(gdp_value):
                        # 순위 가져오기
                        gdp_rank = country_info.get('gdp_rank', 1)
                        
                        st.markdown(f"""
                        <div style="background: linear-gradient(135deg, #3498DB 0%, #2980B9 100%); color: white; padding: 1.5rem; border-radius: 10px; text-align: center;">
                            <div style="font-size: 0.9rem; opacity: 0.9;">GDP</div>
                            <div style="font-size: 2rem; font-weight: bold; margin: 0.5rem 0;">${gdp_value:,.0f} / ${gdp_median:,.0f} <span style="font-size: 0.7rem; opacity: 0.7;">(실제값/중앙값)</span></div>
                            <div style="font-size: 0.9rem; opacity: 0.8; margin-top: 0.3rem;">순위: {gdp_rank:.0f}/{gdp_total}위</div>
                            <div style="font-size: 1rem; margin-top: 0.5rem;">백만 달러</div>
                            <div style="font-size: 0.8rem; opacity: 0.8; margin-top: 0.5rem;">경제 규모</div>
                        </div>
                        """, unsafe_allow_html=True)
                    else:
                        st.metric("GDP", "데이터 없음")
            
            # 등급 설명
            st.markdown("<div style='margin-top: 1rem;'></div>", unsafe_allow_html=True)
            st.caption("🟢 우수 - 상위 25% | 🟡 양호 - 25%~50% | 🟠 보통 - 50%~75% | 🔴 주의 - 하위 25%")

            
            # 시계열 분석
            if 'Year' in reco2_raw.columns:
                st.markdown("<div style='margin-top: 2rem;'></div>", unsafe_allow_html=True)
                st.markdown(f"#### 📈 {selected_country} 시계열 변화 (2000-{int(latest_year)})")
                
                country_timeseries = reco2_raw[reco2_raw['Country'] == selected_country].copy()
                country_timeseries['CO2_Gt'] = country_timeseries['CO2'] / 1e9
                
                if not country_timeseries.empty and len(country_timeseries) > 1:
                    col_ts1, col_ts2, col_ts3 = st.columns(3)
                    
                    with col_ts1:
                        # 탄소집약도 변화 (메인)
                        fig_ci_trend = px.line(
                            country_timeseries,
                            x='Year',
                            y='Carbon_Intensity',
                            title=f"탄소집약도 변화 (낮을수록 좋음)",
                            markers=True,
                            color_discrete_sequence=['#E74C3C']
                        )
                        fig_ci_trend.update_traces(
                            hovertemplate='<b>연도</b>: %{x}<br><b>탄소집약도(t/million USD)</b>: %{y:.2f}<extra></extra>'
                        )
                        fig_ci_trend.update_layout(
                            xaxis_title="연도",
                            yaxis_title="탄소집약도",
                            height=300,
                            hoverlabel=dict(
                                bgcolor="white",
                                font_size=13,
                                font_family="Arial",
                                font_color="black"
                            )
                        )
                        st.plotly_chart(fig_ci_trend, use_container_width=True)
                    
                    with col_ts2:
                        # CO2 변화
                        fig_co2_trend = px.line(
                            country_timeseries,
                            x='Year',
                            y='CO2_Gt',
                            title=f"CO₂ 배출량 변화",
                            markers=True,
                            color_discrete_sequence=['#E67E22']
                        )
                        fig_co2_trend.update_traces(
                            hovertemplate='<b>연도</b>: %{x}<br><b>CO₂ 배출량(Gt)</b>: %{y:.2f}<extra></extra>'
                        )
                        fig_co2_trend.update_layout(
                            xaxis_title="연도",
                            yaxis_title="CO₂ (Gt)",
                            height=300,
                            hoverlabel=dict(
                                bgcolor="white",
                                font_size=13,
                                font_family="Arial",
                                font_color="black"
                            )
                        )
                        st.plotly_chart(fig_co2_trend, use_container_width=True)
                    
                    with col_ts3:
                        if third_metric == "재생에너지":
                            fig_re_trend = px.line(
                                country_timeseries,
                                x='Year',
                                y='Renewable',
                                title=f"재생에너지 비중 변화",
                                markers=True,
                                color_discrete_sequence=['#27AE60']
                            )
                            fig_re_trend.update_traces(
                                hovertemplate='<b>연도</b>: %{x}<br><b>재생에너지(%)</b>: %{y:.1f}<extra></extra>'
                            )
                            fig_re_trend.update_layout(
                                xaxis_title="연도",
                                yaxis_title="재생에너지 (%)",
                                height=300,
                                hoverlabel=dict(
                                    bgcolor="white",
                                    font_size=13,
                                    font_family="Arial",
                                    font_color="black"
                                )
                            )
                            st.plotly_chart(fig_re_trend, use_container_width=True)
                        elif third_metric == "GDP":
                            fig_gdp_trend = px.line(
                                country_timeseries,
                                x='Year',
                                y='GDP',
                                title=f"GDP 변화",
                                markers=True,
                                color_discrete_sequence=['#3498DB']
                            )
                            fig_gdp_trend.update_traces(
                                hovertemplate='<b>연도</b>: %{x}<br><b>GDP(백만 달러)</b>: %{y:,.0f}<extra></extra>'
                            )
                            fig_gdp_trend.update_layout(
                                xaxis_title="연도",
                                yaxis_title="GDP (백만 달러)",
                                height=300,
                                hoverlabel=dict(
                                    bgcolor="white",
                                    font_size=13,
                                    font_family="Arial",
                                    font_color="black"
                                )
                            )
                            st.plotly_chart(fig_gdp_trend, use_container_width=True)
                else:
                    st.info("해당 국가의 시계열 데이터가 충분하지 않습니다.")
            
            # 기업 수 모드일 때만 기업 리스트 표시
            if map_mode == "기업 수":
                st.markdown("<div style='margin-top: 2rem;'></div>", unsafe_allow_html=True)
                st.markdown(f"#### 🏢 {selected_country} - HS CODE {sel_hs} 기업 리스트")
                
                # 해당 국가의 기업 데이터 필터링
                country_companies = exp_df[exp_df['Country'] == selected_country].copy()
                
                if not country_companies.empty:
                    st.caption(f"총 {len(country_companies):,}개 기업")
                    
                    # 표시할 컬럼 선택
                    display_columns = ['Company name', 'City', 'Number of employees', 'Turnover (USD)', 'Website']
                    available_columns = [col for col in display_columns if col in country_companies.columns]
                    
                    # 데이터 정리
                    display_df = country_companies[available_columns].copy()
                    
                    # 컬럼명 한글화
                    column_mapping = {
                        'Company name': '기업명',
                        'City': '도시',
                        'Number of employees': '직원 수',
                        'Turnover (USD)': '매출액 (USD)',
                        'Website': '웹사이트'
                    }
                    display_df = display_df.rename(columns=column_mapping)
                    
                    # 인덱스 재설정 (1부터 시작)
                    display_df.reset_index(drop=True, inplace=True)
                    display_df.index = display_df.index + 1
                    
                    # 데이터프레임 표시 (스크롤 가능하도록 높이 설정)
                    st.dataframe(
                        display_df,
                        use_container_width=True,
                        height=400,
                        column_config={
                            '웹사이트': st.column_config.LinkColumn('웹사이트'),
                            '매출액 (USD)': st.column_config.NumberColumn(
                                '매출액 (USD)',
                                format="$%d"
                            ),
                            '직원 수': st.column_config.NumberColumn(
                                '직원 수',
                                format="%d명"
                            )
                        }
                    )
                    
                    # CSV 다운로드 버튼
                    csv = display_df.to_csv(index=False, encoding='utf-8-sig')
                    st.download_button(
                        label=f"{selected_country} 기업 리스트 다운로드 (CSV)",
                        data=csv,
                        file_name=f"{selected_country}_HS{sel_hs}_companies.csv",
                        mime="text/csv",
                        key="download_company_list"
                    )
                else:
                    st.info(f"{selected_country}에 해당하는 기업 데이터가 없습니다.")
            
            # 초기화 버튼
            if st.button("국가 선택 해제 ", key="reset_country_selection"):
                if 'selected_country' in st.session_state:
                    del st.session_state.selected_country
                st.session_state.world_map_reset_counter = st.session_state.get('world_map_reset_counter', 0) + 1
                st.rerun()
    else:
        st.info("")
st.markdown('<div class="section-header"> 다중 국가 비교 분석</div>', unsafe_allow_html=True)

available_countries = merged_exp.dropna(subset=['Carbon_Intensity', 'CO2_Gt'])['Country'].unique().tolist()

if len(available_countries) >= 2:
    selected_countries = st.multiselect(
        "비교할 국가를 선택하세요 (최대 5개)",
        available_countries,
        default=[],
        max_selections=5,
        key="country_comparison"
    )
    
    if len(selected_countries) >= 2:
        comparison_data = merged_exp[merged_exp['Country'].isin(selected_countries)].copy()
        
        # 메인 차트: 탄소집약도 + CO2 + 재생에너지
        col_chart1, col_chart2, col_chart3 = st.columns(3)
        
        with col_chart1:
            fig_ci_compare = px.bar(
                comparison_data.sort_values('Carbon_Intensity', ascending=True),
                x='Country',
                y='Carbon_Intensity',
                title="탄소집약도 비교 (낮을수록 좋음)",
                color='Carbon_Intensity',
                color_continuous_scale='RdYlGn_r',
                height=400,
                labels={'Carbon_Intensity': '탄소집약도', 'Country': ''}
            )
            fig_ci_compare.update_traces(
                texttemplate='%{y:.1f}',
                textposition='outside',
                hovertemplate='<b>국가</b>: %{x}<br><b>탄소집약도(t/million USD)</b>: %{y:.1f}<extra></extra>'
            )
            fig_ci_compare.update_layout(
                showlegend=False,
                xaxis_title="",
                yaxis_title="",
                yaxis_range=[0, comparison_data['Carbon_Intensity'].max() * 1.15],
                hoverlabel=dict(
                    bgcolor="white",
                    font_size=13,
                    font_family="Arial",
                    font_color="black"
                )
            )
            st.plotly_chart(fig_ci_compare, use_container_width=True)
        
        with col_chart2:
            fig_co2_compare = px.bar(
                comparison_data.sort_values('CO2_Gt', ascending=True),
                x='Country',
                y='CO2_Gt',
                title="CO₂ 배출량 비교 (Gt)",
                color='CO2_Gt',
                color_continuous_scale='RdYlGn_r',
                height=400,
                labels={'CO2_Gt': 'CO₂ 배출량', 'Country': ''}
            )
            fig_co2_compare.update_traces(
                texttemplate='%{y:.2f}',
                textposition='outside',
                hovertemplate='<b>국가</b>: %{x}<br><b>CO₂ 배출량(Gt)</b>: %{y:.2f}<extra></extra>'
            )
            fig_co2_compare.update_layout(
                showlegend=False,
                xaxis_title="",
                yaxis_title="",
                yaxis_range=[0, comparison_data['CO2_Gt'].max() * 1.15],
                hoverlabel=dict(
                    bgcolor="white",
                    font_size=13,
                    font_family="Arial",
                    font_color="black"
                )
            )
            st.plotly_chart(fig_co2_compare, use_container_width=True)
        
        with col_chart3:
            # 재생에너지 데이터가 있는 국가만 필터링
            renewable_data = comparison_data.dropna(subset=['Renewable'])
            if not renewable_data.empty:
                fig_renewable_compare = px.bar(
                    renewable_data.sort_values('Renewable', ascending=False),
                    x='Country',
                    y='Renewable',
                    title="재생에너지 비중 비교 (높을수록 좋음)",
                    color='Renewable',
                    color_continuous_scale='RdYlGn',
                    height=400,
                    labels={'Renewable': '재생에너지', 'Country': ''}
                )
                fig_renewable_compare.update_traces(
                    texttemplate='%{y:.1f}',
                    textposition='outside',
                    hovertemplate='<b>국가</b>: %{x}<br><b>재생에너지(%)</b>: %{y:.1f}<extra></extra>'
                )
                fig_renewable_compare.update_layout(
                    showlegend=False,
                    xaxis_title="국가",
                    yaxis_title="재생에너지 (%)",
                    yaxis_range=[0, renewable_data['Renewable'].max() * 1.15],
                    hoverlabel=dict(
                        bgcolor="white",
                        font_size=13,
                        font_family="Arial",
                        font_color="black"
                    )
                )
                st.plotly_chart(fig_renewable_compare, use_container_width=True)
            else:
                st.info("선택한 국가의 재생에너지 데이터가 없습니다.")
        
        # 시계열 비교 (메인 지표) - 2023년까지 선형 회귀 예측 포함
        if 'Year' in reco2_raw.columns:
            st.markdown("##### 시계열 비교 (2000-2023(선형 회귀 예측))")
            
            # 색상 매핑 생성 - 국가별 고정 색상 할당
            plotly_colors = ['#636EFA', '#EF553B', '#00CC96', '#AB63FA', '#FFA15A', '#19D3F3', '#FF6692', '#B6E880', '#FF97FF', '#FECB52']
            color_map = {country: plotly_colors[i % len(plotly_colors)] for i, country in enumerate(selected_countries)}
            
            # 공통 범례 표시
            legend_html = "범례: "
            for country in selected_countries:
                color = color_map[country]
                legend_html += f'<span style="display:inline-block; width:14px; height:14px; background-color:{color}; border-radius:50%; margin:0 5px; border:1px solid #ddd;"></span><span style="margin-right:15px; font-weight:500;">{country}</span>'
            st.markdown(legend_html, unsafe_allow_html=True)
            
            comparison_timeseries = reco2_raw[reco2_raw['Country'].isin(selected_countries)].copy()
            comparison_timeseries['CO2_Gt'] = comparison_timeseries['CO2'] / 1e9
            
            if not comparison_timeseries.empty:
                col_ts1, col_ts2, col_ts3 = st.columns(3)
                
                # 탄소집약도 그래프 with 선형 회귀
                with col_ts1:
                    fig_ci_ts = go.Figure()
                    
                    for country in selected_countries:
                        country_data = comparison_timeseries[comparison_timeseries['Country'] == country].copy()
                        country_data = country_data.dropna(subset=['Carbon_Intensity']).sort_values('Year')
                        
                        if len(country_data) >= 2:
                            # 실제 데이터
                            fig_ci_ts.add_trace(go.Scatter(
                                x=country_data['Year'],
                                y=country_data['Carbon_Intensity'],
                                mode='lines+markers',
                                name=country,
                                line=dict(color=color_map[country]),
                                marker=dict(size=6),
                                hovertemplate='<b>국가</b>: ' + country + '<br><b>연도</b>: %{x}<br><b>탄소집약도</b>: %{y:.2f}<extra></extra>'
                            ))
                            
                            # 선형 회귀 예측 (2023년까지)
                            X = country_data['Year'].values.reshape(-1, 1)
                            y = country_data['Carbon_Intensity'].values
                            
                            model = LinearRegression()
                            model.fit(X, y)
                            
                            # 예측 연도 생성 (마지막 연도부터 2023년까지)
                            last_year = int(country_data['Year'].max())
                            if last_year < 2023:
                                # 마지막 실제 값 가져오기
                                last_actual_value = country_data['Carbon_Intensity'].iloc[-1]
                                
                                future_years = np.arange(last_year + 1, 2024).reshape(-1, 1)
                                predictions = model.predict(future_years)
                                
                                # 마지막 실제 연도와 예측 연도를 합쳐서 연결
                                pred_years = np.concatenate([[last_year], future_years.flatten()])
                                pred_values = np.concatenate([[last_actual_value], predictions])
                                
                                fig_ci_ts.add_trace(go.Scatter(
                                    x=pred_years,
                                    y=pred_values,
                                    mode='lines',
                                    name=f'{country} (예측)',
                                    line=dict(color=color_map[country], dash='dot', width=2),
                                    hovertemplate='<b>국가</b>: ' + country + ' (예측)<br><b>연도</b>: %{x}<br><b>탄소집약도</b>: %{y:.2f}<extra></extra>'
                                ))
                    
                    fig_ci_ts.update_layout(
                        title="탄소집약도 변화 (낮을수록 좋음)",
                        height=350,
                        showlegend=False,
                        xaxis_title="연도",
                        yaxis_title="탄소집약도",
                        hoverlabel=dict(
                            bgcolor="white",
                            font_size=13,
                            font_family="Arial",
                            font_color="black"
                        )
                    )
                    st.plotly_chart(fig_ci_ts, use_container_width=True)
                
                # CO2 배출량 그래프 with 선형 회귀
                with col_ts2:
                    fig_co2_ts = go.Figure()
                    
                    for country in selected_countries:
                        country_data = comparison_timeseries[comparison_timeseries['Country'] == country].copy()
                        country_data = country_data.dropna(subset=['CO2_Gt']).sort_values('Year')
                        
                        if len(country_data) >= 2:
                            # 실제 데이터
                            fig_co2_ts.add_trace(go.Scatter(
                                x=country_data['Year'],
                                y=country_data['CO2_Gt'],
                                mode='lines+markers',
                                name=country,
                                line=dict(color=color_map[country]),
                                marker=dict(size=6),
                                hovertemplate='<b>국가</b>: ' + country + '<br><b>연도</b>: %{x}<br><b>CO₂ 배출량</b>: %{y:.2f} Gt<extra></extra>'
                            ))
                            
                            # 선형 회귀 예측 (2023년까지)
                            X = country_data['Year'].values.reshape(-1, 1)
                            y = country_data['CO2_Gt'].values
                            
                            model = LinearRegression()
                            model.fit(X, y)
                            
                            # 예측 연도 생성
                            last_year = int(country_data['Year'].max())
                            if last_year < 2023:
                                # 마지막 실제 값 가져오기
                                last_actual_value = country_data['CO2_Gt'].iloc[-1]
                                
                                future_years = np.arange(last_year + 1, 2024).reshape(-1, 1)
                                predictions = model.predict(future_years)
                                
                                # 마지막 실제 연도와 예측 연도를 합쳐서 연결
                                pred_years = np.concatenate([[last_year], future_years.flatten()])
                                pred_values = np.concatenate([[last_actual_value], predictions])
                                
                                fig_co2_ts.add_trace(go.Scatter(
                                    x=pred_years,
                                    y=pred_values,
                                    mode='lines',
                                    name=f'{country} (예측)',
                                    line=dict(color=color_map[country], dash='dot', width=2),
                                    hovertemplate='<b>국가</b>: ' + country + ' (예측)<br><b>연도</b>: %{x}<br><b>CO₂ 배출량</b>: %{y:.2f} Gt<extra></extra>'
                                ))
                    
                    fig_co2_ts.update_layout(
                        title="CO₂ 배출량 변화",
                        height=350,
                        showlegend=False,
                        xaxis_title="연도",
                        yaxis_title="CO₂ (Gt)",
                        hoverlabel=dict(
                            bgcolor="white",
                            font_size=13,
                            font_family="Arial",
                            font_color="black"
                        )
                    )
                    st.plotly_chart(fig_co2_ts, use_container_width=True)
                
                # 재생에너지 그래프 with 선형 회귀
                with col_ts3:
                    renewable_ts_data = comparison_timeseries.dropna(subset=['Renewable'])
                    if not renewable_ts_data.empty:
                        fig_renewable_ts = go.Figure()
                        
                        for country in selected_countries:
                            country_data = renewable_ts_data[renewable_ts_data['Country'] == country].copy()
                            country_data = country_data.sort_values('Year')
                            
                            if len(country_data) >= 2:
                                # 실제 데이터
                                fig_renewable_ts.add_trace(go.Scatter(
                                    x=country_data['Year'],
                                    y=country_data['Renewable'],
                                    mode='lines+markers',
                                    name=country,
                                    line=dict(color=color_map[country]),
                                    marker=dict(size=6),
                                    hovertemplate='<b>국가</b>: ' + country + '<br><b>연도</b>: %{x}<br><b>재생에너지</b>: %{y:.1f}%<extra></extra>'
                                ))
                                
                                # 선형 회귀 예측 (2023년까지)
                                X = country_data['Year'].values.reshape(-1, 1)
                                y = country_data['Renewable'].values
                                
                                model = LinearRegression()
                                model.fit(X, y)
                                
                                # 예측 연도 생성
                                last_year = int(country_data['Year'].max())
                                if last_year < 2023:
                                    # 마지막 실제 값 가져오기
                                    last_actual_value = country_data['Renewable'].iloc[-1]
                                    
                                    future_years = np.arange(last_year + 1, 2024).reshape(-1, 1)
                                    predictions = model.predict(future_years)
                                    
                                    # 마지막 실제 연도와 예측 연도를 합쳐서 연결
                                    pred_years = np.concatenate([[last_year], future_years.flatten()])
                                    pred_values = np.concatenate([[last_actual_value], predictions])
                                    
                                    fig_renewable_ts.add_trace(go.Scatter(
                                        x=pred_years,
                                        y=pred_values,
                                        mode='lines',
                                        name=f'{country} (예측)',
                                        line=dict(color=color_map[country], dash='dot', width=2),
                                        hovertemplate='<b>국가</b>: ' + country + ' (예측)<br><b>연도</b>: %{x}<br><b>재생에너지</b>: %{y:.1f}%<extra></extra>'
                                    ))
                        
                        fig_renewable_ts.update_layout(
                            title="재생에너지 비중 변화 (높을수록 좋음)",
                            height=350,
                            showlegend=False,
                            xaxis_title="연도",
                            yaxis_title="재생에너지 (%)",
                            hoverlabel=dict(
                                bgcolor="white",
                                font_size=13,
                                font_family="Arial",
                                font_color="black"
                            )
                        )
                        st.plotly_chart(fig_renewable_ts, use_container_width=True)
                    else:
                        st.info("선택한 국가의 재생에너지 시계열 데이터가 없습니다.")

        # 구분선
        st.markdown("---")
        
        st.markdown("### 💡 분석 인사이트")

        # 인사이트 선택 버튼 - 3개 버튼으로 확장
        col_left, col_btn1, col_btn2, col_btn3, col_right = st.columns([1, 1.5, 1.5, 1.5, 1])

        with col_btn1:
            if st.button("🆚 상대 비교", use_container_width=True):
                st.session_state['insight_view'] = 'comparison'

        with col_btn2:
            if st.button("📈 트렌드 분석", use_container_width=True):
                st.session_state['insight_view'] = 'trend'

        with col_btn3:
            if st.button("📊 분석 결과", use_container_width=True):
                st.session_state['insight_view'] = 'summary'
        
        # 트렌드 분석 섹션
        if st.session_state.get('insight_view') == 'trend':
            # 트렌드 분석 (실제 데이터 2017-2021 기반)
            st.markdown("#### 📈 트렌드 분석")
            st.markdown("##### 2017-2021년(최근 5년) 트렌드 분석 및 2023년 예측")
            
            # 실제 데이터만 필터링 (2021년까지)
            trend_data = reco2_raw[
                (reco2_raw['Country'].isin(selected_countries)) & 
                (reco2_raw['Year'] <= 2021)
            ].copy()
            
            # 최근 5년 데이터 (2017-2021)
            recent_5y = trend_data[trend_data['Year'] >= 2017].copy()
            
            if not recent_5y.empty:
                # 각 국가별 변화율 계산
                trend_results = []
                
                for country in selected_countries:
                    country_data = recent_5y[recent_5y['Country'] == country].sort_values('Year')
                    
                    if len(country_data) >= 2:
                        # 2017년과 2021년 값
                        first_year_data = country_data.iloc[0]
                        last_year_data = country_data.iloc[-1]
                        
                        # 탄소집약도 변화율
                        ci_2017 = first_year_data['Carbon_Intensity']
                        ci_2021 = last_year_data['Carbon_Intensity']
                        ci_change = ((ci_2021 - ci_2017) / ci_2017) * 100 if ci_2017 != 0 else 0
                        
                        # 재생에너지 변화
                        re_2017 = first_year_data['Renewable']
                        re_2021 = last_year_data['Renewable']
                        re_change = re_2021 - re_2017
                        
                        trend_results.append({
                            'country': country,
                            'ci_change': ci_change,
                            're_change': re_change,
                            'ci_2021': ci_2021,
                            're_2021': re_2021
                        })
                
                if trend_results:
                    col_trend1, col_trend2 = st.columns(2)
                    
                    with col_trend1:
                        sorted_ci = sorted(trend_results, key=lambda x: x['ci_change'])
                        
                        trend_html = '<div style="background: #e8eaed; padding: 1.3rem; border-radius: 10px; border: 2px solid #bbb; box-shadow: 0 2px 8px rgba(0,0,0,0.15);">'
                        trend_html += '<div style="margin-bottom: 1rem; border-bottom: 2px solid #bbb; padding-bottom: 0.5rem;">'
                        trend_html += '<span style="font-size: 1.5rem; margin-right: 0.5rem;">🏭</span>'
                        trend_html += '<span style="font-size: 1.1rem; font-weight: bold; color: #2c3e50;">탄소집약도 개선 순위</span>'
                        trend_html += '</div>'
                        trend_html += '<div style="font-size: 0.85rem; color: #2c3e50; margin-bottom: 1rem;">📅 2017-2021년 실제 데이터 기준</div>'
                        
                        for idx, result in enumerate(sorted_ci, 1):
                            change = result['ci_change']
                            if change < 0:
                                status = "개선"
                                emoji = "🟢"
                            else:
                                status = "악화"
                                emoji = "🔴"
                            
                            trend_html += '<div style="padding: 0.8rem 0;">'
                            trend_html += '<div style="display: flex; justify-content: space-between; align-items: center;">'
                            trend_html += '<div>'
                            trend_html += '<span style="font-weight: bold; font-size: 1rem; color: #2c3e50;">' + str(idx) + '. ' + result["country"] + '</span>'
                            trend_html += '<span style="margin-left: 0.5rem; font-size: 1.2rem;">' + emoji + '</span>'
                            trend_html += '</div>'
                            trend_html += '<div style="text-align: right;">'
                            trend_html += '<div style="font-size: 1.1rem; font-weight: bold; color: #2c3e50;">' + "{:+.1f}".format(change) + '%</div>'
                            trend_html += '<div style="font-size: 0.85rem; color: #2c3e50;">' + status + '</div>'
                            trend_html += '</div>'
                            trend_html += '</div>'
                            trend_html += '</div>'
                        
                        trend_html += '</div>'
                        st.markdown(trend_html, unsafe_allow_html=True)
                    
                    with col_trend2:
                        sorted_re = sorted(trend_results, key=lambda x: x['re_change'], reverse=True)
                        
                        trend_html = '<div style="background: #e8eaed; padding: 1.3rem; border-radius: 10px; border: 2px solid #bbb; box-shadow: 0 2px 8px rgba(0,0,0,0.15);">'
                        trend_html += '<div style="margin-bottom: 1rem; border-bottom: 2px solid #bbb; padding-bottom: 0.5rem;">'
                        trend_html += '<span style="font-size: 1.5rem; margin-right: 0.5rem;">🌳</span>'
                        trend_html += '<span style="font-size: 1.1rem; font-weight: bold; color: #2c3e50;">재생에너지 성장 순위</span>'
                        trend_html += '</div>'
                        trend_html += '<div style="font-size: 0.85rem; color: #2c3e50; margin-bottom: 1rem;">📅 2017-2021년 실제 데이터 기준</div>'
                        
                        for idx, result in enumerate(sorted_re, 1):
                            change = result['re_change']
                            if change > 0:
                                status = "성장"
                                grade_label = "🟢"
                                grade_color = "#27AE60"
                            else:
                                status = "정체/감소"
                                grade_label = "🔴"
                                grade_color = "#E74C3C"
                            
                            trend_html += '<div style="padding: 0.8rem 0;">'
                            trend_html += '<div style="display: flex; justify-content: space-between; align-items: center;">'
                            trend_html += '<div>'
                            trend_html += '<span style="font-weight: bold; font-size: 1rem; color: #2c3e50;">' + str(idx) + '. ' + result["country"] + '</span>'
                            trend_html += '<span style="margin-left: 0.5rem; font-size: 0.9rem; font-weight: bold; color: ' + grade_color + ';">' + grade_label + '</span>'
                            trend_html += '</div>'
                            trend_html += '<div style="text-align: right;">'
                            trend_html += '<div style="font-size: 1.1rem; font-weight: bold; color: #2c3e50;">' + "{:+.1f}".format(change) + '%</div>'
                            trend_html += '<div style="font-size: 0.85rem; color: #2c3e50;">' + status + '</div>'
                            trend_html += '</div>'
                            trend_html += '</div>'
                            trend_html += '</div>'
                        
                        trend_html += '</div>'
                        st.markdown(trend_html, unsafe_allow_html=True)
                    
                    # 2023년 예측 결과 (선형 회귀 기반)
                    st.markdown("<div style='margin-top: 2rem;'></div>", unsafe_allow_html=True)
                    st.markdown("##### 2023년 예측 결과 (선형 회귀 기반)")
                    
# 2023년 예측 결과 부분 수정 (라인 ~580부터)

                    # 2023년 예측값 계산
                    pred_2023_results = []
                    for country in selected_countries:
                        country_data = trend_data[trend_data['Country'] == country].copy()
                        
                        if len(country_data) >= 2:
                            # 2021년 실제값
                            data_2021 = country_data[country_data['Year'] == 2021]
                            if not data_2021.empty:
                                ci_2021 = data_2021.iloc[0]['Carbon_Intensity']
                                re_2021 = data_2021.iloc[0]['Renewable']
                            else:
                                ci_2021 = country_data.iloc[-1]['Carbon_Intensity']
                                re_2021 = country_data.iloc[-1]['Renewable']
                            
                            # 선형 회귀로 2023년 예측
                            X = country_data['Year'].values.reshape(-1, 1)
                            
                            y_ci = country_data['Carbon_Intensity'].values
                            model_ci = LinearRegression()
                            model_ci.fit(X, y_ci)
                            ci_pred = model_ci.predict([[2023]])[0]
                            
                            y_re = country_data['Renewable'].values
                            model_re = LinearRegression()
                            model_re.fit(X, y_re)
                            re_pred = model_re.predict([[2023]])[0]
                            
                            # 2021 → 2023 변화율 계산
                            ci_change_pct = ((ci_pred - ci_2021) / ci_2021) * 100 if ci_2021 != 0 else 0
                            re_change_pct = ((re_pred - re_2021) / re_2021) * 100 if re_2021 != 0 else 0
                            
                            pred_2023_results.append({
                                'country': country,
                                'ci_pred': ci_pred,
                                're_pred': re_pred,
                                'ci_2021': ci_2021,
                                're_2021': re_2021,
                                'ci_change_pct': ci_change_pct,
                                're_change_pct': re_change_pct
                            })

                    if pred_2023_results:
                        pred_col1, pred_col2 = st.columns(2)
                        
                        with pred_col1:
                            pred_html = '<div style="background: #f9f9f9; padding: 1.3rem; border-radius: 10px; border: 2px solid #ddd; box-shadow: 0 2px 8px rgba(0,0,0,0.15);">'
                            pred_html += '<div style="margin-bottom: 1rem; border-bottom: 2px solid #ddd; padding-bottom: 0.5rem;">'
                            pred_html += '<span style="font-size: 1.5rem; margin-right: 0.5rem;">🏭</span>'
                            pred_html += '<span style="font-size: 1.1rem; font-weight: bold; color: #333;">탄소집약도 예측</span>'
                            pred_html += '</div>'
                            pred_html += '<div style="font-size: 0.85rem; color: #333; margin-bottom: 1rem;">📅 2021→2023년 변화율 예측</div>'
                            
                            # 변화율로 정렬 (낮은 순 = 개선 순)
                            sorted_pred_ci = sorted(pred_2023_results, key=lambda x: x['ci_change_pct'])
                            for idx, pred_result in enumerate(sorted_pred_ci, 1):
                                country = pred_result['country']
                                ci_change_pct = pred_result['ci_change_pct']
                                ci_pred = pred_result['ci_pred']
                                
                                if ci_change_pct < 0:
                                    trend_direction = "개선 예상"
                                    emoji = "🟢"
                                else:
                                    trend_direction = "악화 예상"
                                    emoji = "🔴"
                                
                                pred_html += '<div style="padding: 0.8rem 0;">'
                                pred_html += '<div style="display: flex; justify-content: space-between; align-items: center;">'
                                pred_html += '<div>'
                                pred_html += '<span style="font-weight: bold; font-size: 1rem; color: #333;">' + str(idx) + '. ' + country + '</span>'
                                pred_html += '<span style="margin-left: 0.5rem; font-size: 1.2rem;">' + emoji + '</span>'
                                pred_html += '</div>'
                                pred_html += '<div style="text-align: right;">'
                                pred_html += '<div style="font-size: 1.1rem; font-weight: bold; color: #333;">' + f"{ci_change_pct:+.1f}%" + '</div>'
                                pred_html += '<div style="font-size: 0.85rem; color: #333;">' + trend_direction + '</div>'
                                pred_html += '</div>'
                                pred_html += '</div>'
                                pred_html += '</div>'
                            
                            pred_html += '</div>'
                            st.markdown(pred_html, unsafe_allow_html=True)
                        
                        with pred_col2:
                            pred_html = '<div style="background: #f9f9f9; padding: 1.3rem; border-radius: 10px; border: 2px solid #ddd; box-shadow: 0 2px 8px rgba(0,0,0,0.15);">'
                            pred_html += '<div style="margin-bottom: 1rem; border-bottom: 2px solid #ddd; padding-bottom: 0.5rem;">'
                            pred_html += '<span style="font-size: 1.5rem; margin-right: 0.5rem;">🌳</span>'
                            pred_html += '<span style="font-size: 1.1rem; font-weight: bold; color: #333;">재생에너지 예측</span>'
                            pred_html += '</div>'
                            pred_html += '<div style="font-size: 0.85rem; color: #333; margin-bottom: 1rem;">📅 2021→2023년 변화율 예측</div>'
                            
                            # 변화율로 정렬 (높은 순 = 성장 순)
                            sorted_pred_re = sorted(pred_2023_results, key=lambda x: x['re_change_pct'], reverse=True)
                            for idx, pred_result in enumerate(sorted_pred_re, 1):
                                country = pred_result['country']
                                re_change_pct = pred_result['re_change_pct']
                                re_pred = pred_result['re_pred']
                                
                                if re_change_pct > 0:
                                    trend_direction = "성장 예상"
                                    emoji = "🟢"
                                else:
                                    trend_direction = "정체/감소 예상"
                                    emoji = "🔴"
                                
                                pred_html += '<div style="padding: 0.8rem 0;">'
                                pred_html += '<div style="display: flex; justify-content: space-between; align-items: center;">'
                                pred_html += '<div>'
                                pred_html += '<span style="font-weight: bold; font-size: 1rem; color: #333;">' + str(idx) + '. ' + country + '</span>'
                                pred_html += '<span style="margin-left: 0.5rem; font-size: 1.2rem;">' + emoji + '</span>'
                                pred_html += '</div>'
                                pred_html += '<div style="text-align: right;">'
                                pred_html += '<div style="font-size: 1.1rem; font-weight: bold; color: #333;">' + f"{re_change_pct:+.1f}%" + '</div>'
                                pred_html += '<div style="font-size: 0.85rem; color: #333;">' + trend_direction + '</div>'
                                pred_html += '</div>'
                                pred_html += '</div>'
                                pred_html += '</div>'
                            
                            pred_html += '</div>'
                            st.markdown(pred_html, unsafe_allow_html=True)
                    else:
                        st.info("2023년 예측 데이터가 없습니다.")
            else:
                st.info("트렌드 분석을 위한 충분한 데이터가 없습니다.")
        
        # 상대 비교 섹션
        # 상대 비교 섹션
        elif st.session_state.get('insight_view') == 'comparison':
            st.markdown("#### 🆚 상대 비교")
            st.markdown("##### 선택 국가 간 환경 점수 비교 (전체 국가 기준)")
            
            # 🔥 전체 국가 데이터로 로그 변환 및 정규화
            merged_exp['CI_Log'] = np.log1p(merged_exp['Carbon_Intensity'])
            merged_exp['RE_Log'] = np.log1p(merged_exp['Renewable'])
            
            # 탄소집약도 점수 (전체 국가 기준으로 정규화, 낮을수록 좋음 → 반전)
            ci_log_min = merged_exp['CI_Log'].min()  # 전체 국가 중 최소
            ci_log_max = merged_exp['CI_Log'].max()  # 전체 국가 중 최대
            merged_exp['CI_Score'] = 100 - (
                (merged_exp['CI_Log'] - ci_log_min) / (ci_log_max - ci_log_min) * 100
            )
            
            # 재생에너지 점수 (전체 국가 기준으로 정규화, 높을수록 좋음)
            re_log_min = merged_exp['RE_Log'].min()  # 전체 국가 중 최소
            re_log_max = merged_exp['RE_Log'].max()  # 전체 국가 중 최대
            merged_exp['RE_Score'] = (
                (merged_exp['RE_Log'] - re_log_min) / (re_log_max - re_log_min) * 100
            )
            
            # 종합 점수 (50:50)
            merged_exp['Total_Score'] = (
                merged_exp['CI_Score'] + merged_exp['RE_Score']
            ) / 2
            
            # 선택한 국가만 필터링
            comparison_data = merged_exp[merged_exp['Country'].isin(selected_countries)].copy()
            
            # 종합 점수로 정렬 (높은 순)
            comparison_data = comparison_data.sort_values('Total_Score', ascending=False)
            
            if not comparison_data.empty:
                # 1. 종합 점수 순위 카드
                st.markdown("##### ♻️ 종합 환경 점수 순위")
                st.caption("- 점수는 전체 국가 대비 상대적 순위를 반영합니다 (0-100점)")
                st.caption("- 점수 계산식: 로그 변환 → Min-Max 정규화 → 종합 점수 = (탄소집약도 점수 × 0.5) + (재생에너지 점수 × 0.5)")
                st.caption("- 🟢 우수 - 상위 25% | 🟡 양호 - 25%~50% | 🟠 보통 - 50%~75% | 🔴 주의 - 하위 25%")


                # 국가 수에 따라 컬럼 생성
                num_countries = len(comparison_data)
                cols = st.columns(num_countries)

                for col_idx, (idx, row) in enumerate(comparison_data.iterrows()):
                    country = row['Country']
                    total_score = row['Total_Score']
                    ci_score = row['CI_Score']
                    re_score = row['RE_Score']
                    ci_value = row['Carbon_Intensity']
                    re_value = row['Renewable']
                    
                    # 전체 국가의 종합 점수 사분위수 계산
                    q25 = merged_exp['Total_Score'].quantile(0.25)  # 하위 25%
                    q50 = merged_exp['Total_Score'].quantile(0.50)  # 중앙값 50%
                    q75 = merged_exp['Total_Score'].quantile(0.75)  # 상위 25%

                    # 등급 결정
                    if total_score >= q75:
                        grade = "🟢 우수"
                        grade_color = "#27AE60"  # 상위 25%
                    elif total_score >= q50:
                        grade = "🟡 양호"
                        grade_color = "#F39C12"  # 상위 25~50%
                    elif total_score >= q25:
                        grade = "🟠 보통"
                        grade_color = "#E67E22"  # 하위 25~50%
                    else:
                        grade = "🔴 주의"
                        grade_color = "#E74C3C"  # 하위 25%
                    
                    rank = list(comparison_data['Country']).index(country) + 1

                    with cols[col_idx]:
                        # 국가별 카드 (가로 배치)
                        st.markdown(f"""
                        <div style="background: #f8f9fa; border: 2px solid {grade_color}; padding: 1rem; border-radius: 8px; height: 100%; box-shadow: 0 2px 8px rgba(0,0,0,0.1);">
                            <div style="text-align: center; margin-bottom: 0.5rem;">
                                <div style="font-size: 1.1rem; font-weight: bold; color: #2c3e50;">{rank}. {country}</div>
                                <div style="font-size: 1.3rem; margin-top: 0.3rem; font-weight: bold; color: {grade_color};">{grade}</div>
                            </div>
                            <div style="text-align: center; padding: 0.5rem 0; border-top: 2px solid #dee2e6; border-bottom: 2px solid #dee2e6; margin: 0.5rem 0;">
                                <div style="font-size: 1.5rem; font-weight: bold; color: {grade_color};">{total_score:.1f}점</div>
                                <div style="font-size: 0.75rem; color: #6c757d;">종합 점수</div>
                            </div>
                            <div style="margin-top: 0.5rem; text-align: center;">
                                <div style="padding: 0.3rem 0;">
                                    <div style="font-size: 0.75rem; color: #6c757d;">탄소집약도</div>
                                    <div style="font-size: 0.9rem; font-weight: bold; color: #E74C3C;">{ci_score:.1f}점</div>
                                    <div style="font-size: 0.7rem; color: #6c757d;">실제: {ci_value:.1f}</div>
                                </div>
                                <div style="padding: 0.3rem 0; margin-top: 0.5rem; border-top: 1px solid #dee2e6;">
                                    <div style="font-size: 0.75rem; color: #6c757d;">재생에너지</div>
                                    <div style="font-size: 0.9rem; font-weight: bold; color: #27AE60;">{re_score:.1f}점</div>
                                    <div style="font-size: 0.7rem; color: #6c757d;">실제: {re_value:.1f}%</div>
                                </div>
                            </div>
                        </div>
                        """, unsafe_allow_html=True)
                
                # 2. 점수 비교 차트
                st.markdown("<div style='margin-top: 2rem;'></div>", unsafe_allow_html=True)
                st.markdown("##### 📊 점수 비교 차트")
                
                col_chart1, col_chart2 = st.columns(2)
                
                with col_chart1:
                    # 종합 점수 막대 그래프
                    fig_total = px.bar(
                        comparison_data,
                        x='Country',
                        y='Total_Score',
                        title="종합 점수 비교",
                        color='Total_Score',
                        color_continuous_scale='RdYlGn',
                        height=400,
                        labels={'Total_Score': '종합 점수', 'Country': '국가'}
                    )
                    fig_total.update_traces(
                        texttemplate='%{y:.1f}점',
                        textposition='outside',
                        hovertemplate='<b>국가</b>: %{x}<br><b>종합 점수</b>: %{y:.1f}점<extra></extra>'
                    )
                    fig_total.update_layout(
                        showlegend=False,
                        xaxis_title="",
                        yaxis_title="점수 (0-100)",
                        yaxis_range=[0, 105],
                        hoverlabel=dict(
                            bgcolor="white",
                            font_size=13,
                            font_family="Arial",
                            font_color="black"
                        )
                    )
                    st.plotly_chart(fig_total, use_container_width=True)
                
                with col_chart2:
                    # 탄소집약도 vs 재생에너지 산점도
                    fig_scatter = px.scatter(
                        comparison_data,
                        x='CI_Score',
                        y='RE_Score',
                        size='Total_Score',
                        color='Total_Score',
                        text='Country',
                        title="탄소집약도 vs 재생에너지 점수",
                        color_continuous_scale='RdYlGn',
                        height=400,
                        labels={
                            'CI_Score': '탄소집약도 점수',
                            'RE_Score': '재생에너지 점수',
                            'Total_Score': '종합 점수'
                        }
                    )
                    fig_scatter.update_traces(
                        textposition='top center',
                        hovertemplate='<b>국가</b>: %{text}<br><b>탄소집약도 점수</b>: %{x:.1f}<br><b>재생에너지 점수</b>: %{y:.1f}<br><b>종합 점수</b>: %{marker.size:.1f}<extra></extra>'
                    )
                    fig_scatter.update_layout(
                        showlegend=False,
                        xaxis_title="탄소집약도 점수",
                        yaxis_title="재생에너지 점수",
                        xaxis_range=[0, 105],
                        yaxis_range=[0, 105],
                        hoverlabel=dict(
                            bgcolor="white",
                            font_size=13,
                            font_family="Arial",
                            font_color="black"
                        )
                    )
                    # 중앙선 추가 (50점 기준)
                    fig_scatter.add_hline(y=50, line_dash="dash", line_color="gray", opacity=0.5)
                    fig_scatter.add_vline(x=50, line_dash="dash", line_color="gray", opacity=0.5)
                    st.plotly_chart(fig_scatter, use_container_width=True)   
            else:
                st.info("비교할 데이터가 없습니다.")
        #
        # 분석 결과 섹션
        # 분석 결과 섹션
        elif st.session_state.get('insight_view') == 'summary':
            st.markdown("#### 📊 분석 결과")
            
            # 종합 점수 계산
            if 'Total_Score' not in merged_exp.columns:
                merged_exp['CI_Log'] = np.log1p(merged_exp['Carbon_Intensity'])
                merged_exp['RE_Log'] = np.log1p(merged_exp['Renewable'])
                
                ci_log_min = merged_exp['CI_Log'].min()
                ci_log_max = merged_exp['CI_Log'].max()
                merged_exp['CI_Score'] = 100 - (
                    (merged_exp['CI_Log'] - ci_log_min) / (ci_log_max - ci_log_min) * 100
                )
                
                re_log_min = merged_exp['RE_Log'].min()
                re_log_max = merged_exp['RE_Log'].max()
                merged_exp['RE_Score'] = (
                    (merged_exp['RE_Log'] - re_log_min) / (re_log_max - re_log_min) * 100
                )
                
                merged_exp['Total_Score'] = (
                    merged_exp['CI_Score'] + merged_exp['RE_Score']
                ) / 2
            
            comparison_data = merged_exp[merged_exp['Country'].isin(selected_countries)].copy()
            comparison_data = comparison_data.sort_values('Total_Score', ascending=False)
            
            # ✅ 트렌드 데이터 계산 (완전한 버전)
            trend_data = reco2_raw[
                (reco2_raw['Country'].isin(selected_countries)) & 
                (reco2_raw['Year'] <= 2021)
            ].copy()
            recent_5y = trend_data[trend_data['Year'] >= 2017].copy()
            
            trend_results = {}
            for country in selected_countries:
                country_data = recent_5y[recent_5y['Country'] == country].sort_values('Year')
                if len(country_data) >= 2:
                    first_year_data = country_data.iloc[0]
                    last_year_data = country_data.iloc[-1]
                    
                    ci_2017 = first_year_data['Carbon_Intensity']
                    ci_2021 = last_year_data['Carbon_Intensity']
                    ci_change = ((ci_2021 - ci_2017) / ci_2017) * 100 if ci_2017 != 0 else 0
                    
                    re_2017 = first_year_data['Renewable']
                    re_2021 = last_year_data['Renewable']
                    re_change = re_2021 - re_2017
                    
                    # ✅ 딕셔너리에 추가
                    trend_results[country] = {
                        'ci_change': ci_change,
                        're_change': re_change
                    }
            
            # ✅ 2023년 예측 결과도 추가로 계산
            pred_2023_results = {}
            for country in selected_countries:
                country_data = trend_data[trend_data['Country'] == country].copy()
                
                if len(country_data) >= 2:
                    # 2021년 실제값
                    data_2021 = country_data[country_data['Year'] == 2021]
                    if not data_2021.empty:
                        ci_2021 = data_2021.iloc[0]['Carbon_Intensity']
                        re_2021 = data_2021.iloc[0]['Renewable']
                    else:
                        ci_2021 = country_data.iloc[-1]['Carbon_Intensity']
                        re_2021 = country_data.iloc[-1]['Renewable']
                    
                    # 선형 회귀로 2023년 예측
                    X = country_data['Year'].values.reshape(-1, 1)
                    
                    y_ci = country_data['Carbon_Intensity'].values
                    model_ci = LinearRegression()
                    model_ci.fit(X, y_ci)
                    ci_pred = model_ci.predict([[2023]])[0]
                    
                    y_re = country_data['Renewable'].values
                    model_re = LinearRegression()
                    model_re.fit(X, y_re)
                    re_pred = model_re.predict([[2023]])[0]
                    
                    # 2021 → 2023 변화율 계산
                    ci_change_pct = ((ci_pred - ci_2021) / ci_2021) * 100 if ci_2021 != 0 else 0
                    re_change_pct = ((re_pred - re_2021) / re_2021) * 100 if re_2021 != 0 else 0
                    
                    pred_2023_results[country] = {
                        'ci_pred': ci_pred,
                        're_pred': re_pred,
                        'ci_change_pct': ci_change_pct,
                        're_change_pct': re_change_pct
                    }
            
            if not comparison_data.empty:

                # 종합 분석 데이터 준비
                best_country = comparison_data.iloc[0]['Country']
                best_score = comparison_data.iloc[0]['Total_Score']
                best_ci = comparison_data.iloc[0]['Carbon_Intensity']
                best_re = comparison_data.iloc[0]['Renewable']

                second_country = comparison_data.iloc[1]['Country'] if len(comparison_data) > 1 else None
                second_score = comparison_data.iloc[1]['Total_Score'] if len(comparison_data) > 1 else 0

                # 탄소집약도 최우수 국가
                best_ci_country = comparison_data.loc[comparison_data['Carbon_Intensity'].idxmin(), 'Country']
                best_ci_value = comparison_data['Carbon_Intensity'].min()

                # 재생에너지 최우수 국가
                best_re_country = comparison_data.loc[comparison_data['Renewable'].idxmax(), 'Country']
                best_re_value = comparison_data['Renewable'].max()

                # 트렌드 분석 - 가장 개선된 국가 찾기
                best_trend_country = None
                best_trend_improvement = float('-inf')
                for country, trend in trend_results.items():
                    # 탄소집약도 개선 + 재생에너지 증가를 종합 평가
                    improvement_score = -trend['ci_change'] + (trend['re_change'] * 0.5)
                    if improvement_score > best_trend_improvement:
                        best_trend_improvement = improvement_score
                        best_trend_country = country

                # 1순위 추천 - 완전한 HTML 문자열 생성
                reasons = []

                # 종합 점수 우수
                if best_score >= merged_exp['Total_Score'].quantile(0.75):
                    reasons.append(f"<li>종합 환경 점수 <strong>{best_score:.1f}점</strong>으로 <strong>전체 국가 중 상위 25%</strong>에 속함</li>")
                else:
                    reasons.append(f"<li>종합 환경 점수 <strong>{best_score:.1f}점</strong>으로 선택 국가 중 <strong>최고 점수</strong></li>")

                # 탄소집약도 분석
                if best_country == best_ci_country:
                    if best_ci < merged_exp['Carbon_Intensity'].quantile(0.25):
                        reasons.append(f"<li>탄소집약도 <strong>{best_ci:.1f}</strong>로 <strong>탄소 효율성이 전체 국가 중 상위 25%</strong></li>")
                    else:
                        reasons.append(f"<li>선택 국가 중 <strong>탄소집약도가 가장 낮아</strong> 환경 효율성이 우수함</li>")

                # 재생에너지 분석
                if best_country == best_re_country:
                    if best_re > merged_exp['Renewable'].quantile(0.75):
                        reasons.append(f"<li>재생에너지 비중 <strong>{best_re:.1f}%</strong>로 <strong>친환경 에너지 전환이 활발</strong>함 (상위 25%)</li>")
                    else:
                        reasons.append(f"<li>선택 국가 중 <strong>재생에너지 비중이 가장 높아</strong> 지속가능성이 우수함</li>")

                # ✅ 과거 트렌드 분석 (2017-2021)
                if best_country in trend_results:
                    ci_change = trend_results[best_country]['ci_change']
                    re_change = trend_results[best_country]['re_change']
                    if ci_change < 0:
                        reasons.append(f"<li>최근 5년간(2017-2021) 탄소집약도가 <strong>{abs(ci_change):.1f}% 개선</strong>되어 <strong>지속적인 환경 개선 추세</strong></li>")
                    if re_change > 5:
                        reasons.append(f"<li>최근 5년간 재생에너지 비중이 <strong>{re_change:.1f}%p 증가</strong>하여 <strong>친환경 정책이 효과적</strong>임</li>")

                # ✅ 미래 예측 분석 (2023년)
                if best_country in pred_2023_results:
                    ci_pred_change = pred_2023_results[best_country]['ci_change_pct']
                    re_pred_change = pred_2023_results[best_country]['re_change_pct']
                    
                    if ci_pred_change < 0:
                        reasons.append(f"<li>2023년까지 탄소집약도가 <strong>{abs(ci_pred_change):.1f}% 추가 개선될 것</strong>으로 예측되어 <strong>긍정적 전망</strong></li>")
                    if re_pred_change > 3:
                        reasons.append(f"<li>2023년까지 재생에너지가 <strong>{re_pred_change:.1f}% 증가할 것</strong>으로 예측되어 <strong>지속가능한 성장 기대</strong></li>")

                # 이유가 없으면 기본 메시지
                if not reasons:
                    reasons.append(f"<li>종합적으로 선택 국가 중 <strong>가장 균형잡힌 환경 성과</strong>를 보임</li>")
                #
                # 전체 HTML 문자열 생성 (한 번에)
                first_place_html = f"""
                <div style="background: rgba(39, 174, 96, 0.15); 
                            border: 3px solid #27AE60; 
                            padding: 1.5rem; 
                            margin: 1rem 0; 
                            border-radius: 12px;
                            box-shadow: 0 4px 15px rgba(0,0,0,0.1);">
                    <div style="color: #000;">
                        <div style="font-size: 1.3rem; font-weight: bold; margin-bottom: 1rem;">
                            🏆 1순위 추천: {best_country}
                        </div>
                        <div style="font-size: 1rem; line-height: 1.6; margin-bottom: 0.8rem;">
                            <strong>추천 이유:</strong>
                        </div>
                        <ul style="font-size: 0.95rem; line-height: 1.8; margin-left: 1.2rem; color: #000;">
                            {''.join(reasons)}
                        </ul>
                    </div>
                </div>
                """

                st.markdown(first_place_html, unsafe_allow_html=True)

                # 2순위 추천
                if second_country:
                    second_reasons = []
                    second_ci = comparison_data.iloc[1]['Carbon_Intensity']
                    second_re = comparison_data.iloc[1]['Renewable']
                    
                    second_reasons.append(f"<li>종합 점수 <strong>{second_score:.1f}점</strong>으로 <strong>2위</strong>를 기록</li>")
                    
                    if second_country == best_ci_country:
                        second_reasons.append(f"<li><strong>탄소집약도가 가장 낮아</strong> ({second_ci:.1f}) 환경 효율성이 우수함</li>")
                    
                    if second_country == best_re_country:
                        second_reasons.append(f"<li><strong>재생에너지 비중이 가장 높아</strong> ({second_re:.1f}%) 친환경 에너지 전환에 적극적</li>")
                    
                    # 트렌드 우수
                    if second_country in trend_results:
                        ci_change = trend_results[second_country]['ci_change']
                        re_change = trend_results[second_country]['re_change']
                        if ci_change < -5:
                            second_reasons.append(f"<li>최근 5년간 탄소집약도가 <strong>{abs(ci_change):.1f}% 개선</strong>되어 환경 개선 노력이 돋보임</li>")
                        if re_change > 5:
                            second_reasons.append(f"<li>재생에너지가 <strong>{re_change:.1f}%p 증가</strong>하여 지속가능한 성장 추세</li>")
                    
                    # 예측 우수
                    if second_country in pred_2023_results:
                        ci_pred_change = pred_2023_results[second_country]['ci_change_pct']
                        re_pred_change = pred_2023_results[second_country]['re_change_pct']
                        
                        if ci_pred_change < -3:
                            second_reasons.append(f"<li>2023년까지 탄소집약도 <strong>{abs(ci_pred_change):.1f}% 개선 예상</strong></li>")
                        if re_pred_change > 3:
                            second_reasons.append(f"<li>2023년까지 재생에너지 <strong>{re_pred_change:.1f}% 증가 예상</strong></li>")
                    
                    score_diff = best_score - second_score
                    if score_diff < 5:
                        second_reasons.append(f"<li>1순위와 점수 차이가 <strong>{score_diff:.1f}점</strong>으로 근소하여 <strong>경쟁력 있는 대안</strong></li>")
                    
                    if not second_reasons:
                        second_reasons.append(f"<li>종합적으로 <strong>안정적인 환경 성과</strong>를 보이는 국가</li>")
                    
                    second_place_html = f"""
                    <div style="background: rgba(243, 156, 18, 0.15); 
                                border: 3px solid #F39C12; 
                                padding: 1.5rem; 
                                margin: 1rem 0; 
                                border-radius: 12px;
                                box-shadow: 0 4px 15px rgba(0,0,0,0.1);">
                        <div style="color: #000;">
                            <div style="font-size: 1.2rem; font-weight: bold; margin-bottom: 1rem;">
                                🥈 차선책: {second_country}
                            </div>
                            <div style="font-size: 1rem; line-height: 1.6; margin-bottom: 0.8rem;">
                                <strong>추천 이유:</strong>
                            </div>
                            <ul style="font-size: 0.95rem; line-height: 1.8; margin-left: 1.2rem; color: #000;">
                                {''.join(second_reasons)}
                            </ul>
                        </div>
                    </div>
                    """
                    
                    st.markdown(second_place_html, unsafe_allow_html=True)

    elif len(selected_countries) == 1:
        st.info("비교를 위해 최소 2개 국가를 선택해주세요.")
    else:
        st.info("위에서 비교하고 싶은 국가들을 선택해주세요.")
    
    # 기업 리스트 (분석 인사이트 아래)
    if map_mode == "기업 수" and len(selected_countries) >= 2:
        # 구분선
        st.markdown("---")
        
        st.markdown(f"#### 🏢 국가별 HS CODE {sel_hs} 기업 리스트")
        for country in selected_countries:
            country_companies = exp_df[exp_df['Country'] == country].copy()
            if not country_companies.empty:
                with st.expander(f"🌍 {country} ({len(country_companies):,}개 기업)"):
                    display_df = country_companies[['Company name', 'City', 'Number of employees', 'Turnover (USD)', 'Website']].copy()
                    display_df = display_df.rename(columns={'Company name': '기업명', 'City': '도시', 'Number of employees': '직원 수', 'Turnover (USD)': '매출액 (USD)', 'Website': '웹사이트'})
                    display_df.reset_index(drop=True, inplace=True)
                    display_df.index = display_df.index + 1
                    st.dataframe(display_df, use_container_width=True, height=400)
                    csv = display_df.to_csv(index=False, encoding='utf-8-sig')
                    st.download_button(f"📥 {country} CSV 다운로드", csv, f"{country}_HS{sel_hs}.csv", "text/csv", key=f"dl_multi_{country}")

# Footer
st.markdown("---")
st.markdown("""
<div style="text-align: center; color: #7F8C8D; padding: 1rem;">
    <p>🌍 국가별 환경 리스크 분석 대시보드</p>
    <p style="font-size: 0.9rem;">활용 지표: 탄소집약도 | CO₂ 배출량 | GDP | 재생에너지 비중</p>
    <p style="font-size: 0.85rem; margin-top: 1rem; color: #95A5A6;">
        📊 데이터 출처: <strong>WORLD BANK GROUP</strong> | <strong>Our World in Data</strong>
    </p>
</div>
""", unsafe_allow_html=True)