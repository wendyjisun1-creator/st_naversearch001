import streamlit as st
import pandas as pd
import data_manager_universal as dmu
import visualization as viz
import plotly.express as px

# 페이지 설정
st.set_page_config(page_title="Universal Naver API Dashboard", layout="wide")

# 스타일링 (CSS)
st.markdown("""
    <style>
    .main { background-color: #0e1117; }
    .stMetric { background-color: #1e2130; padding: 15px; border-radius: 10px; border: 1px solid #3e4150; }
    </style>
    """, unsafe_allow_html=True)

# 사이드바: 검색어 입력 및 설정
st.sidebar.title("🚀 범용 분석 설정")
user_input = st.sidebar.text_input("분석할 키워드를 입력하세요 (쉼표로 구분)", value="런닝화, 스마트워치")
keywords = [k.strip() for k in user_input.split(",") if k.strip()]

st.sidebar.markdown("---")
st.sidebar.subheader("📅 기간 설정 (트렌드)")
start_date = st.sidebar.date_input("시작일", pd.to_datetime("2025-01-01"))
end_date = st.sidebar.date_input("종료일", pd.to_datetime("2025-12-31"))

# 메인 타이틀
st.title("🌐 범용 네이버 API 분석 대시보드")
st.markdown("입력하신 키워드에 대해 실시간 네이버 API 데이터를 수집하여 분석합니다.")

if not keywords:
    st.warning("분석할 키워드를 입력해 주세요.")
else:
    # 데이터 수집 (실시간)
    with st.spinner('네이버 서버에서 데이터를 가져오고 있습니다...'):
        all_trends = []
        for kw in keywords:
            df_t = dmu.fetch_shopping_trend(kw, start_date.strftime("%Y-%m-%d"), end_date.strftime("%Y-%m-%d"))
            if not df_t.empty:
                all_trends.append(df_t)
        
        trend_df = pd.concat(all_trends, ignore_index=True) if all_trends else pd.DataFrame()
        
        # 상세 분석을 위한 첫 번째 키워드 선정
        main_kw = keywords[0]
        shop_df = dmu.fetch_shopping_search(main_kw)
        blog_df = dmu.fetch_blog_search(main_kw)

    # 상단 지표 영역
    if not trend_df.empty:
        cols = st.columns(len(keywords))
        for i, kw in enumerate(keywords):
            kw_data = trend_df[trend_df['keyword'] == kw]
            if not kw_data.empty:
                val = kw_data.iloc[-1]['ratio']
                diff = val - kw_data.iloc[-2]['ratio'] if len(kw_data) > 1 else 0
                cols[i].metric(f"{kw} 트렌드 지수", f"{val:.1f}", f"{diff:.2f}")

    # 탭 메뉴 구성
    tab1, tab2, tab3 = st.tabs(["📊 시장 트렌드 비교", "🛒 쇼핑 & 마켓 데이터", "📱 블로그 및 소셜 반응"])

    # --- Tab 1: 시장 트렌드 ---
    with tab1:
        st.subheader("실시간 검색 추이")
        if not trend_df.empty:
            fig_trend = viz.plot_trend_comparison(trend_df)
            st.plotly_chart(fig_trend, use_container_width=True)
            
            st.markdown("#### 키워드별 통계 요약 (Table 1/5)")
            stats = trend_df.groupby('keyword')['ratio'].agg(['mean', 'max', 'min']).reset_index()
            stats.columns = ['키워드', '평균 지수', '최고 지수', '최저 지수']
            st.table(stats.style.background_gradient(cmap='Blues'))
        else:
            st.error("트렌드 데이터를 불러오지 못했습니다. (API 한도 초과 또는 잘못된 요청)")

    # --- Tab 2: 쇼핑 & 마켓 데이터 ---
    with tab2:
        st.subheader(f"[{main_kw}] 상세 마켓 분석")
        if not shop_df.empty:
            c1, c2 = st.columns(2)
            with c1:
                st.plotly_chart(viz.plot_price_distribution(shop_df, main_kw), use_container_width=True)
                st.plotly_chart(viz.plot_category_share(shop_df, main_kw), use_container_width=True)
            with c2:
                st.plotly_chart(viz.plot_brand_share(shop_df, main_kw), use_container_width=True)
                st.plotly_chart(viz.plot_brand_price_box(shop_df, main_kw), use_container_width=True)
            
            st.markdown("---")
            cc1, cc2 = st.columns(2)
            with cc1:
                st.markdown("#### 최저가 검색 결과 TOP 10 (Table 2/5)")
                st.dataframe(shop_df.sort_values('lprice').head(10)[['title', 'lprice', 'mallName']], use_container_width=True, hide_index=True)
                
                st.markdown("#### 카테고리별 브랜드 수 (Table 4/5)")
                brand_cnt = shop_df.groupby('category3')['brand'].nunique().reset_index()
                st.dataframe(brand_cnt, use_container_width=True, hide_index=True)
            with cc2:
                st.markdown("#### 카테고리별 상품 가격 통계 (Table 5/5)")
                cat_prc = shop_df.groupby('category3')['lprice'].agg(['count', 'mean', 'min']).reset_index()
                st.dataframe(cat_prc, use_container_width=True, hide_index=True)
        else:
            st.warning("쇼핑 데이터가 존재하지 않습니다.")

    # --- Tab 3: 소셜 반응 ---
    with tab3:
        st.subheader(f"[{main_kw}] 블로그 분석")
        if not blog_df.empty:
            st.markdown("#### 최신 소셜 피드백 리스트 (Table 3/5)")
            disp_blog = blog_df[['title', 'description', 'bloggername', 'postdate']].copy()
            disp_blog['title'] = disp_blog['title'].str.replace('<b>', '').str.replace('</b>', '')
            st.dataframe(disp_blog, use_container_width=True, hide_index=True)
            
            # 검색량 빈도 분석 (보너스 시각화)
            st.markdown("---")
            blog_df['postdate'] = pd.to_datetime(blog_df['postdate'], format='%Y%m%d', errors='coerce')
            blog_counts = blog_df['postdate'].value_counts().reset_index().sort_values('postdate')
            fig_social = px.area(blog_counts, x='postdate', y='count', title="시점별 포스팅 빈도 분석", template='plotly_dark')
            st.plotly_chart(fig_social, use_container_width=True)
        else:
            st.warning("블로그 리뷰 데이터가 없습니다.")

# 푸터 레이아웃
st.sidebar.markdown("---")
st.sidebar.caption("Antigravity Universal Dashboard v1.0")
st.sidebar.caption("Powered by Naver Open API")
