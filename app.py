import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(
    page_title="RM Assessment KPI Dashboard",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Raw Material (RM) Assessment KPI Dashboard")
st.caption("Dashboard interaktif berbasis web dari Master RM Assessment")

# 1. Sumber Data (bisa upload file baru kapan saja atau baca file default)
uploaded_file = st.sidebar.file_uploader(
    "Update Data Excel (.xlsx)", type=["xlsx"]
)
file_source = uploaded_file if uploaded_file else "Master_RM_Assessment_Dashboard-for kpi.xlsx"

@st.cache_data
def load_data(source):
    df = pd.read_excel(source, sheet_name="Data")
    df.columns = [str(c).strip() for c in df.columns]
    df = df[df["STATUS"].notna()].copy()

    # Normalisasi penulisan teks agar konsisten
    for col in ["STATUS", "STAGE", "GROUP RM", "ORIGIN", "SPEC", "FP", "Halal", "MSDS", "ALLERGEN", "Room"]:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip()
            df.loc[df[col].isin(["nan", "None", ""]), col] = "Tidak Diisi"

    df["Room"] = df["Room"].replace({"Cool room": "Cool Room"})
    df["FP"] = df["FP"].replace({"pending": "Pending"})
    df["STATUS"] = df["STATUS"].replace({"pending": "Pending"})
    return df

try:
    df = load_data(file_source)
except Exception as e:
    st.error(f"Gagal membaca file Excel: {e}")
    st.stop()

# 2. Sidebar Filter (Pengganti Slicer Excel)
st.sidebar.header("🔍 Filter Data (Slicer)")

status_opt = st.sidebar.multiselect("Status Material", sorted(df["STATUS"].unique()), default=sorted(df["STATUS"].unique()))
stage_opt = st.sidebar.multiselect("Stage", sorted(df["STAGE"].unique()), default=sorted(df["STAGE"].unique()))
group_opt = st.sidebar.multiselect("Group RM", sorted(df["GROUP RM"].unique()))
origin_opt = st.sidebar.multiselect("Origin Country", sorted(df["ORIGIN"].unique()))
allergen_opt = st.sidebar.multiselect("Allergen", sorted(df["ALLERGEN"].unique()), default=sorted(df["ALLERGEN"].unique()))
search_query = st.sidebar.text_input("Cari Material / Supplier / MID")

# Terapkan Filter
filtered = df[
    df["STATUS"].isin(status_opt) &
    df["STAGE"].isin(stage_opt) &
    df["ALLERGEN"].isin(allergen_opt)
]
if group_opt:
    filtered = filtered[filtered["GROUP RM"].isin(group_opt)]
if origin_opt:
    filtered = filtered[filtered["ORIGIN"].isin(origin_opt)]
if search_query:
    mask = (
        filtered["MATERIAL NAME"].astype(str).str.contains(search_query, case=False, na=False) |
        filtered["SUPPLIER"].astype(str).str.contains(search_query, case=False, na=False) |
        filtered["MID"].astype(str).str.contains(search_query, case=False, na=False)
    )
    filtered = filtered[mask]

# 3. KPI Summary Cards
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Total Record RM", f"{len(filtered):,}")
c2.metric("Material Unik", f"{filtered['MATERIAL NAME'].nunique():,}")
c3.metric("Supplier Unik", f"{filtered['SUPPLIER'].nunique():,}")

spec_ok = (filtered["SPEC"].str.lower() == "received").mean() * 100 if len(filtered) else 0
halal_ok = (filtered["Halal"].isin(["received", "Bahan tidak kritis"])).mean() * 100 if len(filtered) else 0
c4.metric("SPEC Received", f"{spec_ok:.1f}%")
c5.metric("Halal Valid", f"{halal_ok:.1f}%")

st.divider()

# 4. Navigasi Tab (Mencerminkan sheet-sheet di Excel)
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📦 Group RM & Origin",
    "📄 Status & Dokumen",
    "🛡️ RM Safety & Halal",
    "🏭 Storage & Packaging",
    "📋 Master Data & Export"
])

with tab1:
    col_a, col_b = st.columns(2)
    with col_a:
        grp_counts = filtered["GROUP RM"].value_counts().head(15).reset_index()
        grp_counts.columns = ["Group RM", "Jumlah"]
        fig_grp = px.bar(grp_counts, x="Jumlah", y="Group RM", orientation="h", title="Top 15 Group RM", text="Jumlah")
        fig_grp.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig_grp, use_container_width=True)

    with col_b:
        org_counts = filtered["ORIGIN"].value_counts().head(15).reset_index()
        org_counts.columns = ["Origin Country", "Jumlah"]
        fig_org = px.bar(org_counts, x="Jumlah", y="Origin Country", orientation="h", title="Top 15 Origin Country", text="Jumlah", color_discrete_sequence=["#2E86AB"])
        fig_org.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig_org, use_container_width=True)

with tab2:
    col1, col2 = st.columns(2)
    with col1:
        st_counts = filtered["STATUS"].value_counts().reset_index()
        st_counts.columns = ["Status", "Jumlah"]
        fig_st = px.pie(st_counts, names="Status", values="Jumlah", title="Proporsi Status Material", hole=0.4)
        st.plotly_chart(fig_st, use_container_width=True)

    with col2:
        doc_cols = ["SPEC", "FP", "Halal", "MSDS"]
        doc_summary = []
        for dc in doc_cols:
            for val, cnt in filtered[dc].value_counts().items():
                doc_summary.append({"Dokumen": dc, "Status": val, "Jumlah": cnt})
        df_doc = pd.DataFrame(doc_summary)
        fig_doc = px.bar(df_doc, x="Dokumen", y="Jumlah", color="Status", barmode="group", title="Kelengkapan Dokumen (SPEC, FP, Halal, MSDS)", text="Jumlah")
        st.plotly_chart(fig_doc, use_container_width=True)

with tab3:
    col1, col2 = st.columns(2)
    with col1:
        al_counts = filtered["ALLERGEN"].value_counts().reset_index()
        al_counts.columns = ["Status Allergen", "Jumlah"]
        fig_al = px.pie(al_counts, names="Status Allergen", values="Jumlah", title="Status Allergen vs Non-Allergen", hole=0.4)
        st.plotly_chart(fig_al, use_container_width=True)

    with col2:
        hb_counts = filtered["HALAL _BODIES"].astype(str).str.strip().value_counts().head(10).reset_index()
        hb_counts.columns = ["Lembaga Halal", "Jumlah"]
        fig_hb = px.bar(hb_counts, x="Jumlah", y="Lembaga Halal", orientation="h", title="Sertifikasi Berdasarkan Lembaga Halal", text="Jumlah", color_discrete_sequence=["#28A745"])
        fig_hb.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig_hb, use_container_width=True)

with tab4:
    col1, col2 = st.columns(2)
    with col1:
        rm_counts = filtered["Room"].value_counts().reset_index()
        rm_counts.columns = ["Ruang Penyimpanan", "Jumlah"]
        fig_rm = px.pie(rm_counts, names="Ruang Penyimpanan", values="Jumlah", title="Distribusi Storage Room", hole=0.4)
        st.plotly_chart(fig_rm, use_container_width=True)

    with col2:
        pkg_counts = filtered["PACKAGING"].astype(str).str.strip().value_counts().head(10).reset_index()
        pkg_counts.columns = ["Jenis Kemasan", "Jumlah"]
        fig_pkg = px.bar(pkg_counts, x="Jumlah", y="Jenis Kemasan", orientation="h", title="Top 10 Packaging", text="Jumlah", color_discrete_sequence=["#F18F01"])
        fig_pkg.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig_pkg, use_container_width=True)

with tab5:
    st.subheader("Data Terfilter")
    cols_to_show = ["NO", "STATUS", "STAGE", "MID", "MATERIAL NAME", "GROUP RM", "SUPPLIER", "MANUFACTURE", "ORIGIN", "SPEC", "FP", "Halal", "MSDS", "HALAL _BODIES", "ALLERGEN", "Room"]
    st.dataframe(filtered[cols_to_show], use_container_width=True)

    csv_data = filtered.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="⬇️ Download Data Terfilter (CSV)",
        data=csv_data,
        file_name="Filtered_RM_Assessment.csv",
        mime="text/csv"
    )