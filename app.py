import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from scipy import stats

st.set_page_config(page_title="화장품 안정성 테스트 대시보드", layout="wide")

st.title("화장품 시제품 안정성 테스트 대시보드")

# ── 파일 업로드 ──
uploaded_file = st.file_uploader("엑셀 파일을 업로드하세요", type=["xlsx", "xls"])

if uploaded_file is None:
    st.info("엑셀 파일을 업로드하면 대시보드가 표시됩니다.")
    st.stop()

# ── 데이터 로드 ──
xls = pd.ExcelFile(uploaded_file)
df_product = pd.read_excel(xls, sheet_name="시제품정보")
df_test = pd.read_excel(xls, sheet_name="안정성테스트결과")

# 날짜 변환
df_product["작성일"] = pd.to_datetime(df_product["작성일"])
df_test["측정일"] = pd.to_datetime(df_test["측정일"])

# 병합
df_merged = df_test.merge(df_product, on="시제품코드", how="left")

# ── 사이드바 필터 (토글 방식) ──
st.sidebar.header("필터")

# session_state 초기화
for key, values in [
    ("제품유형", list(df_product["제품유형"].unique())),
    ("개발단계", list(df_product["개발단계"].unique())),
    ("판정결과", list(df_test["판정결과"].unique())),
]:
    for v in values:
        sk = f"filter_{key}_{v}"
        if sk not in st.session_state:
            st.session_state[sk] = True


def toggle_all(category, values, state):
    for v in values:
        st.session_state[f"filter_{category}_{v}"] = state


def render_filter(label, category, values):
    st.sidebar.subheader(label)
    btn_left, btn_right = st.sidebar.columns(2)
    btn_left.button(
        "전체선택", key=f"all_{category}",
        on_click=toggle_all, args=(category, values, True),
        use_container_width=True,
    )
    btn_right.button(
        "전체초기화", key=f"clear_{category}",
        on_click=toggle_all, args=(category, values, False),
        use_container_width=True,
    )
    selected = []
    for v in values:
        sk = f"filter_{category}_{v}"
        if st.sidebar.toggle(v, value=st.session_state[sk], key=sk):
            selected.append(v)
    return selected


product_type_opts = list(df_product["제품유형"].unique())
stage_opts = list(df_product["개발단계"].unique())
result_opts = list(df_test["판정결과"].unique())

sel_product_type = render_filter("제품유형", "제품유형", product_type_opts)
st.sidebar.markdown("---")
sel_stage = render_filter("개발단계", "개발단계", stage_opts)
st.sidebar.markdown("---")
sel_result = render_filter("판정결과", "판정결과", result_opts)

# 필터 적용
mask = (
    df_merged["제품유형"].isin(sel_product_type)
    & df_merged["개발단계"].isin(sel_stage)
    & df_merged["판정결과"].isin(sel_result)
)
df = df_merged[mask]

color_map = {"적합": "#2ecc71", "경미변화": "#f39c12", "재검토": "#e74c3c"}

# ══════════════════════════════════════════════
# 메인 탭 구성
# ══════════════════════════════════════════════
main_tab1, main_tab2, main_tab3, main_tab4, main_tab5 = st.tabs([
    "📊 개요 대시보드",
    "🔬 시제품별 심층분석",
    "📈 상관관계 & 통계분석",
    "⚠️ 리스크 분석",
    "📋 데이터 탐색",
])

# ══════════════════════════════════════════════
# 탭 1: 개요 대시보드 (기존)
# ══════════════════════════════════════════════
with main_tab1:
    # KPI 카드
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("총 시제품 수", df["시제품코드"].nunique())
    c2.metric("총 테스트 수", len(df))
    c3.metric("적합 비율", f"{(df['판정결과'] == '적합').mean() * 100:.1f}%")
    c4.metric("평균 pH", f"{df['pH'].mean():.2f}")
    c5.metric("평균 점도(cP)", f"{df['점도_cP'].mean():,.0f}")

    st.markdown("---")
    row1_left, row1_right = st.columns(2)
    with row1_left:
        st.subheader("판정결과 분포")
        result_counts = df["판정결과"].value_counts().reset_index()
        result_counts.columns = ["판정결과", "건수"]
        fig = px.pie(result_counts, names="판정결과", values="건수",
                     color="판정결과", color_discrete_map=color_map, hole=0.4)
        fig.update_layout(margin=dict(t=20, b=20, l=20, r=20))
        st.plotly_chart(fig, use_container_width=True)
    with row1_right:
        st.subheader("제품유형별 판정결과")
        cross = pd.crosstab(df["제품유형"], df["판정결과"])
        fig = px.bar(
            cross.reset_index().melt(id_vars="제품유형", var_name="판정결과", value_name="건수"),
            x="제품유형", y="건수", color="판정결과",
            color_discrete_map=color_map, barmode="group")
        fig.update_layout(margin=dict(t=20, b=20))
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")
    row2_left, row2_right = st.columns(2)
    with row2_left:
        st.subheader("판정결과별 pH 분포")
        fig = px.box(df, x="판정결과", y="pH", color="판정결과", color_discrete_map=color_map)
        fig.update_layout(showlegend=False, margin=dict(t=20, b=20))
        st.plotly_chart(fig, use_container_width=True)
    with row2_right:
        st.subheader("판정결과별 점도 분포")
        fig = px.box(df, x="판정결과", y="점도_cP", color="판정결과", color_discrete_map=color_map)
        fig.update_layout(showlegend=False, margin=dict(t=20, b=20))
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")
    row3_left, row3_right = st.columns(2)
    with row3_left:
        st.subheader("보관온도 vs pH (판정결과별)")
        fig = px.scatter(df, x="보관온도", y="pH", color="판정결과",
                         size="점도_cP", hover_data=["시제품코드", "보관기간_주"],
                         color_discrete_map=color_map)
        fig.update_layout(margin=dict(t=20, b=20))
        st.plotly_chart(fig, use_container_width=True)
    with row3_right:
        st.subheader("시제품별 평균 색상변화등급")
        heatmap_data = df.pivot_table(index="시제품코드", columns="테스트조건",
                                      values="색상변화등급", aggfunc="mean")
        fig = px.imshow(heatmap_data, text_auto=".1f", aspect="auto",
                        color_continuous_scale="YlOrRd", labels=dict(color="색상변화등급"))
        fig.update_layout(margin=dict(t=20, b=20))
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")
    row4_left, row4_right = st.columns(2)
    with row4_left:
        st.subheader("향변화 / 분리현상 발생률")
        rates = pd.DataFrame({
            "항목": ["향변화", "분리현상"],
            "발생률(%)": [
                (df["향변화여부"] == "Y").mean() * 100,
                (df["분리현상여부"] == "Y").mean() * 100,
            ]
        })
        fig = px.bar(rates, x="항목", y="발생률(%)", color="항목", text_auto=".1f")
        fig.update_layout(showlegend=False, margin=dict(t=20, b=20), yaxis_range=[0, 100])
        st.plotly_chart(fig, use_container_width=True)
    with row4_right:
        st.subheader("개발단계별 적합률")
        stage_result = df.groupby("개발단계").apply(
            lambda x: (x["판정결과"] == "적합").mean() * 100
        ).reset_index(name="적합률(%)")
        stage_order = ["초기", "중간", "최종검토"]
        stage_result["개발단계"] = pd.Categorical(stage_result["개발단계"], categories=stage_order, ordered=True)
        stage_result = stage_result.sort_values("개발단계")
        fig = px.bar(stage_result, x="개발단계", y="적합률(%)", text_auto=".1f", color="적합률(%)",
                     color_continuous_scale="Greens")
        fig.update_layout(margin=dict(t=20, b=20), yaxis_range=[0, 100])
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")
    st.subheader("보관기간(주)별 평균 점도 추이")
    trend = df.groupby(["보관기간_주", "제품유형"])["점도_cP"].mean().reset_index()
    fig = px.line(trend, x="보관기간_주", y="점도_cP", color="제품유형",
                  markers=True, labels={"점도_cP": "평균 점도(cP)", "보관기간_주": "보관기간(주)"})
    fig.update_layout(margin=dict(t=20, b=20))
    st.plotly_chart(fig, use_container_width=True)

# ══════════════════════════════════════════════
# 탭 2: 시제품별 심층분석
# ══════════════════════════════════════════════
with main_tab2:
    st.subheader("시제품별 심층분석")
    sel_code = st.selectbox("시제품 선택", sorted(df["시제품코드"].unique()))
    df_sel = df[df["시제품코드"] == sel_code]

    # 시제품 기본정보 카드
    info = df_sel.iloc[0]
    ic1, ic2, ic3, ic4 = st.columns(4)
    ic1.metric("제품유형", info.get("제품유형", "-"))
    ic2.metric("제형", info.get("제형", "-"))
    ic3.metric("개발단계", info.get("개발단계", "-"))
    ic4.metric("목표피부타입", info.get("목표피부타입", "-"))

    st.markdown("---")

    # 시간에 따른 pH / 점도 추이 (듀얼 Y축)
    st.subheader("보관기간별 pH & 점도 추이")
    df_trend = df_sel.sort_values("보관기간_주")
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Scatter(x=df_trend["보관기간_주"], y=df_trend["pH"],
                   mode="lines+markers", name="pH", line=dict(color="#3498db")),
        secondary_y=False)
    fig.add_trace(
        go.Scatter(x=df_trend["보관기간_주"], y=df_trend["점도_cP"],
                   mode="lines+markers", name="점도(cP)", line=dict(color="#e67e22")),
        secondary_y=True)
    fig.update_xaxes(title_text="보관기간(주)")
    fig.update_yaxes(title_text="pH", secondary_y=False)
    fig.update_yaxes(title_text="점도(cP)", secondary_y=True)
    fig.update_layout(margin=dict(t=20, b=20))
    st.plotly_chart(fig, use_container_width=True)

    # 테스트 조건별 레이더 차트
    st.subheader("테스트 조건별 품질 레이더")
    radar_data = df_sel.groupby("테스트조건").agg(
        pH_mean=("pH", "mean"),
        점도_정규화=("점도_cP", lambda x: x.mean() / df["점도_cP"].max() * 10),
        색상변화=("색상변화등급", "mean"),
        향변화율=("향변화여부", lambda x: (x == "Y").mean() * 10),
        분리현상율=("분리현상여부", lambda x: (x == "Y").mean() * 10),
    ).reset_index()

    categories = ["pH(평균)", "점도(정규화)", "색상변화", "향변화율", "분리현상율"]
    fig = go.Figure()
    for _, row in radar_data.iterrows():
        fig.add_trace(go.Scatterpolar(
            r=[row["pH_mean"], row["점도_정규화"], row["색상변화"], row["향변화율"], row["분리현상율"]],
            theta=categories, fill="toself", name=row["테스트조건"]
        ))
    fig.update_layout(polar=dict(radialaxis=dict(visible=True)), margin=dict(t=30, b=30))
    st.plotly_chart(fig, use_container_width=True)

    # 해당 시제품 테스트 결과 테이블
    st.subheader("테스트 결과 상세")
    st.dataframe(
        df_sel[["테스트ID", "테스트조건", "보관온도", "보관기간_주", "점도_cP", "pH",
                "색상변화등급", "향변화여부", "분리현상여부", "판정결과"]].reset_index(drop=True),
        use_container_width=True,
    )

# ══════════════════════════════════════════════
# 탭 3: 상관관계 & 통계분석
# ══════════════════════════════════════════════
with main_tab3:
    st.subheader("상관관계 & 통계분석")

    # 상관관계 히트맵
    st.markdown("#### 수치 변수 상관관계 매트릭스")
    num_cols = ["보관온도", "보관기간_주", "점도_cP", "pH", "색상변화등급"]
    corr = df[num_cols].corr()
    fig = px.imshow(corr, text_auto=".2f", aspect="auto",
                    color_continuous_scale="RdBu_r", zmin=-1, zmax=1)
    fig.update_layout(margin=dict(t=20, b=20))
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")

    # 사용자 선택 산점도 + 회귀선
    st.markdown("#### 변수간 산점도 & 회귀분석")
    sc1, sc2 = st.columns(2)
    x_var = sc1.selectbox("X축 변수", num_cols, index=0)
    y_var = sc2.selectbox("Y축 변수", num_cols, index=2)

    fig = px.scatter(df, x=x_var, y=y_var, color="판정결과",
                     color_discrete_map=color_map, trendline="ols",
                     hover_data=["시제품코드"])
    fig.update_layout(margin=dict(t=20, b=20))
    st.plotly_chart(fig, use_container_width=True)

    # 회귀 통계 요약
    slope, intercept, r_value, p_value, std_err = stats.linregress(df[x_var], df[y_var])
    stat_c1, stat_c2, stat_c3, stat_c4 = st.columns(4)
    stat_c1.metric("R²", f"{r_value**2:.4f}")
    stat_c2.metric("기울기", f"{slope:.4f}")
    stat_c3.metric("p-value", f"{p_value:.4f}")
    stat_c4.metric("표준오차", f"{std_err:.4f}")

    st.markdown("---")

    # ANOVA: 판정결과별 수치 차이 검정
    st.markdown("#### 판정결과별 수치 차이 검정 (ANOVA)")
    anova_var = st.selectbox("검정 변수 선택", num_cols, index=2, key="anova_var")
    groups = [g[anova_var].dropna().values for _, g in df.groupby("판정결과")]
    if len(groups) >= 2 and all(len(g) >= 2 for g in groups):
        f_stat, p_val = stats.f_oneway(*groups)
        av1, av2 = st.columns(2)
        av1.metric("F-통계량", f"{f_stat:.3f}")
        av2.metric("p-value", f"{p_val:.4f}")
        if p_val < 0.05:
            st.success(f"p-value < 0.05 → 판정결과 그룹 간 '{anova_var}'에 통계적으로 유의미한 차이가 있습니다.")
        else:
            st.info(f"p-value >= 0.05 → 판정결과 그룹 간 '{anova_var}'에 유의미한 차이가 없습니다.")

        fig = px.violin(df, x="판정결과", y=anova_var, color="판정결과",
                        color_discrete_map=color_map, box=True, points="all")
        fig.update_layout(showlegend=False, margin=dict(t=20, b=20))
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.warning("검정을 수행하기에 데이터가 부족합니다.")

    st.markdown("---")

    # 기술통계 요약
    st.markdown("#### 판정결과별 기술통계 요약")
    desc = df.groupby("판정결과")[num_cols].describe().round(2)
    st.dataframe(desc, use_container_width=True)

# ══════════════════════════════════════════════
# 탭 4: 리스크 분석
# ══════════════════════════════════════════════
with main_tab4:
    st.subheader("리스크 분석")

    # 종합 리스크 스코어 계산
    df_risk = df.copy()
    # 각 항목 0~1 스코어로 정규화 후 합산
    df_risk["s_color"] = df_risk["색상변화등급"] / df_risk["색상변화등급"].max() if df_risk["색상변화등급"].max() > 0 else 0
    df_risk["s_scent"] = (df_risk["향변화여부"] == "Y").astype(int)
    df_risk["s_separation"] = (df_risk["분리현상여부"] == "Y").astype(int)
    # pH 편차 (6.0 기준)
    df_risk["s_ph_dev"] = (df_risk["pH"] - 6.0).abs() / df_risk["pH"].max()
    # 판정결과 점수
    result_score = {"적합": 0, "경미변화": 0.5, "재검토": 1.0}
    df_risk["s_result"] = df_risk["판정결과"].map(result_score)
    df_risk["리스크점수"] = (
        df_risk["s_color"] * 20
        + df_risk["s_scent"] * 20
        + df_risk["s_separation"] * 20
        + df_risk["s_ph_dev"] * 20
        + df_risk["s_result"] * 20
    ).round(1)

    # 시제품별 평균 리스크
    risk_by_product = df_risk.groupby("시제품코드").agg(
        평균리스크=("리스크점수", "mean"),
        최대리스크=("리스크점수", "max"),
        테스트수=("테스트ID", "count"),
        부적합수=("판정결과", lambda x: (x == "재검토").sum()),
    ).round(1).sort_values("평균리스크", ascending=False).reset_index()

    # KPI
    high_risk_count = (risk_by_product["평균리스크"] >= 50).sum()
    rc1, rc2, rc3 = st.columns(3)
    rc1.metric("고위험 시제품 수 (≥50점)", high_risk_count)
    rc2.metric("전체 평균 리스크", f"{risk_by_product['평균리스크'].mean():.1f}")
    rc3.metric("최대 리스크 시제품", risk_by_product.iloc[0]["시제품코드"] if len(risk_by_product) > 0 else "-")

    st.markdown("---")

    # 리스크 랭킹 바 차트
    st.markdown("#### 시제품별 리스크 랭킹")
    fig = px.bar(risk_by_product, x="시제품코드", y="평균리스크",
                 color="평균리스크", color_continuous_scale="YlOrRd",
                 text_auto=".1f", hover_data=["최대리스크", "부적합수"])
    fig.add_hline(y=50, line_dash="dash", line_color="red", annotation_text="고위험 기준선(50)")
    fig.update_layout(margin=dict(t=30, b=20))
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")

    # 리스크 요인 분해 (스택바)
    st.markdown("#### 리스크 요인 분해")
    risk_factors = df_risk.groupby("시제품코드").agg(
        색상변화=(("s_color"), lambda x: (x * 20).mean()),
        향변화=(("s_scent"), lambda x: (x * 20).mean()),
        분리현상=(("s_separation"), lambda x: (x * 20).mean()),
        pH편차=(("s_ph_dev"), lambda x: (x * 20).mean()),
        판정결과=(("s_result"), lambda x: (x * 20).mean()),
    ).round(1).reset_index()
    risk_melted = risk_factors.melt(id_vars="시제품코드", var_name="리스크요인", value_name="점수")
    fig = px.bar(risk_melted, x="시제품코드", y="점수", color="리스크요인",
                 barmode="stack", color_discrete_sequence=px.colors.qualitative.Set2)
    fig.update_layout(margin=dict(t=20, b=20))
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")

    # 보관조건별 리스크 히트맵
    st.markdown("#### 보관조건별 리스크 히트맵")
    risk_heatmap = df_risk.pivot_table(index="시제품코드", columns="보관온도",
                                       values="리스크점수", aggfunc="mean")
    fig = px.imshow(risk_heatmap, text_auto=".1f", aspect="auto",
                    color_continuous_scale="YlOrRd", labels=dict(x="보관온도(°C)", color="리스크점수"))
    fig.update_layout(margin=dict(t=20, b=20))
    st.plotly_chart(fig, use_container_width=True)

    # 리스크 상세 테이블
    st.markdown("#### 리스크 상세 테이블")
    st.dataframe(risk_by_product, use_container_width=True)

# ══════════════════════════════════════════════
# 탭 5: 데이터 탐색
# ══════════════════════════════════════════════
with main_tab5:
    st.subheader("데이터 탐색")
    dtab1, dtab2, dtab3 = st.tabs(["병합 데이터", "시제품정보", "안정성테스트결과"])
    with dtab1:
        st.dataframe(df, use_container_width=True)
        st.download_button("CSV 다운로드", df.to_csv(index=False).encode("utf-8-sig"),
                           "merged_data.csv", "text/csv")
    with dtab2:
        st.dataframe(df_product, use_container_width=True)
        st.download_button("CSV 다운로드", df_product.to_csv(index=False).encode("utf-8-sig"),
                           "product_info.csv", "text/csv", key="dl_product")
    with dtab3:
        st.dataframe(df_test, use_container_width=True)
        st.download_button("CSV 다운로드", df_test.to_csv(index=False).encode("utf-8-sig"),
                           "test_result.csv", "text/csv", key="dl_test")
