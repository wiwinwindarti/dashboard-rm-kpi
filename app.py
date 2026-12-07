import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(
    page_title="Master RM Assessment KPI Dashboard",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Master Raw Material (RM) Assessment KPI Dashboard")
st.caption("Dashboard lengkap: Group RM, Origin, Dokumen, Mikrobiologi, Logam Berat, Allergen & Storage")

uploaded_file = st.sidebar.file_uploader(
    "Update Data Excel (.xlsx)", type=["xlsx"]
)
file_source = uploaded_file if uploaded_file else "Master_RM_Assessment_Dashboard-for kpi.xlsx"

@st.cache_data
def load_all_data(source):
    # 1. Baca Sheet Data Utama
    df = pd.read_excel(source, sheet_name="Data")
    df.columns = [str(c).strip() for c in df.columns]
    df = df[df["STATUS"].notna()].copy()

    # Normalisasi kolom kategori utama agar 100% string bersih
    text_cols = [
        "STATUS", "STAGE", "GROUP RM", "ORIGIN", "SPEC", "FP", "Halal", "MSDS",
        "ALLERGEN", "Room", "HALAL _BODIES", "Logo Halal", "GMO/ NON GMO",
        "ETO", "PHO-FHO", "Irradiation/ Ionisation", "PACKAGING"
    ]
    for col in text_cols:
        if col in df.columns:
            df[col] = df[col].fillna("Tidak Diisi").astype(str).str.strip()
            df.loc[df[col].isin(["nan", "None", ""]), col] = "Tidak Diisi"

    df["Room"] = df["Room"].replace({"Cool room": "Cool Room"})
    df["FP"] = df["FP"].replace({"pending": "Pending"})
    df["STATUS"] = df["STATUS"].replace({"pending": "Pending"})

    # 2. Baca Sheet Analyze untuk detail Type Of Allergen & Total Allergen
    df_an = pd.read_excel(source, sheet_name="Analyze")
    allergen_detail = pd.DataFrame()
    if {"STATUS", "MATERIAL NAME", "MANUFACTURE", "Type Of Allergen"}.issubset(df_an.columns):
        sub_an = df_an[["STATUS", "MATERIAL NAME", "MANUFACTURE", "Type Of Allergen", "Total Allergen", "Type Of Allergen2"]].copy()
        sub_an = sub_an[sub_an["STATUS"].notna()].copy()
        for c in sub_an.columns:
            sub_an[c] = sub_an[c].fillna("-").astype(str).str.strip()
        allergen_detail = sub_an

    return df, allergen_detail

try:
    df, df_allergen = load_all_data(file_source)
except Exception as e:
    st.error(f"Gagal membaca file Excel: {e}")
    st.stop()

# Helper aman untuk mengurutkan opsi filter tanpa TypeError
def get_options(series):
    return sorted([str(x) for x in series.dropna().astype(str).unique()])

# Helper konversi aman untuk Plotly
def to_count_df(series, label_col, top_n=None, exclude_dash=False):
    s = series.fillna("Tidak Diisi").astype(str).str.strip()
    if exclude_dash:
        s = s[~s.isin(["-", "nan", "None", "", "Tidak Diisi"])]
    vc = s.value_counts()
    if top_n:
        vc = vc.head(top_n)
    return pd.DataFrame({
        label_col: [str(k) for k in vc.index],
        "Jumlah": [int(v) for v in vc.values]
    })

# ================= SIDEBAR FILTER (SLICER) =================
st.sidebar.header("🔍 Filter Data (Slicer)")

status_opt = st.sidebar.multiselect("Status Material", get_options(df["STATUS"]), default=get_options(df["STATUS"]))
stage_opt = st.sidebar.multiselect("Stage", get_options(df["STAGE"]), default=get_options(df["STAGE"]))
group_opt = st.sidebar.multiselect("Group RM", get_options(df["GROUP RM"]))
origin_opt = st.sidebar.multiselect("Origin Country", get_options(df["ORIGIN"]))
allergen_opt = st.sidebar.multiselect("Status Allergen", get_options(df["ALLERGEN"]), default=get_options(df["ALLERGEN"]))
room_opt = st.sidebar.multiselect("Storage Room", get_options(df["Room"]))
search_query = st.sidebar.text_input("Cari Material / Supplier / MID")

filtered = df[
    df["STATUS"].isin(status_opt) &
    df["STAGE"].isin(stage_opt) &
    df["ALLERGEN"].isin(allergen_opt)
]
if group_opt:
    filtered = filtered[filtered["GROUP RM"].isin(group_opt)]
if origin_opt:
    filtered = filtered[filtered["ORIGIN"].isin(origin_opt)]
if room_opt:
    filtered = filtered[filtered["Room"].isin(room_opt)]
if search_query:
    mask = (
        filtered["MATERIAL NAME"].astype(str).str.contains(search_query, case=False, na=False) |
        filtered["SUPPLIER"].astype(str).str.contains(search_query, case=False, na=False) |
        filtered["MANUFACTURE"].astype(str).str.contains(search_query, case=False, na=False) |
        filtered["MID"].astype(str).str.contains(search_query, case=False, na=False)
    )
    filtered = filtered[mask]

# ================= KPI SUMMARY CARDS =================
c1, c2, c3, c4, c5, c6 = st.columns(6)
c1.metric("Total Record RM", f"{len(filtered):,}")
c2.metric("Material Unik", f"{filtered['MATERIAL NAME'].nunique():,}")
c3.metric("Supplier Unik", f"{filtered['SUPPLIER'].nunique():,}")

spec_ok = (filtered["SPEC"].str.lower() == "received").mean() * 100 if len(filtered) else 0
halal_ok = (filtered["Halal"].isin(["received", "Bahan tidak kritis"])).mean() * 100 if len(filtered) else 0
allergen_pct = (filtered["ALLERGEN"] == "Allergen").mean() * 100 if len(filtered) else 0

c4.metric("SPEC Received", f"{spec_ok:.1f}%")
c5.metric("Halal Valid", f"{halal_ok:.1f}%")
c6.metric("Mengandung Allergen", f"{allergen_pct:.1f}%")

st.divider()

if filtered.empty:
    st.warning("Tidak ada data yang cocok dengan filter yang dipilih.")
    st.stop()

# ================= TABS DASHBOARD LENGKAP =================
tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
    "📦 Group RM & Origin",
    "📄 Status & Dokumen",
    "🦠 Spec Mikrobiologi",
    "⚗️ Spec Logam Berat",
    "⚠️ Allergen & RM Safety",
    "🏭 Storage & Packaging",
    "📋 Master Data & Export"
])

# --- TAB 1: GROUP RM & ORIGIN ---
with tab1:
    col1, col2 = st.columns(2)
    with col1:
        grp_df = to_count_df(filtered["GROUP RM"], "Group RM", top_n=15)
        fig_grp = px.bar(grp_df, x="Jumlah", y="Group RM", orientation="h", title="Top 15 Kategori Raw Material (Group RM)", text="Jumlah", height=430)
        fig_grp.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig_grp, use_container_width=True)

    with col2:
        org_df = to_count_df(filtered["ORIGIN"], "Origin Country", top_n=15)
        fig_org = px.bar(org_df, x="Jumlah", y="Origin Country", orientation="h", title="Top 15 Negara Asal (Origin Country)", text="Jumlah", height=430, color_discrete_sequence=["#2E86AB"])
        fig_org.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig_org, use_container_width=True)

# --- TAB 2: STATUS & DOKUMEN ---
with tab2:
    col1, col2 = st.columns(2)
    with col1:
        st_df = to_count_df(filtered["STATUS"], "Status")
        fig_st = px.bar(st_df, x="Status", y="Jumlah", color="Status", title="Proporsi Status Material", text="Jumlah", height=400)
        st.plotly_chart(fig_st, use_container_width=True)

    with col2:
        doc_cols = ["SPEC", "FP", "Halal", "MSDS"]
        doc_summary = []
        for dc in doc_cols:
            vc = filtered[dc].astype(str).str.strip().value_counts()
            for val, cnt in vc.items():
                doc_summary.append({"Dokumen": str(dc), "Status": str(val), "Jumlah": int(cnt)})
        df_doc = pd.DataFrame(doc_summary)
        fig_doc = px.bar(df_doc, x="Dokumen", y="Jumlah", color="Status", barmode="group", title="Kelengkapan Dokumen (SPEC, FP, Halal, MSDS)", text="Jumlah", height=400)
        st.plotly_chart(fig_doc, use_container_width=True)

    col3, col4 = st.columns(2)
    with col3:
        hb_df = to_count_df(filtered["HALAL _BODIES"], "Lembaga Halal", top_n=10)
        fig_hb = px.bar(hb_df, x="Jumlah", y="Lembaga Halal", orientation="h", title="Sertifikasi Berdasarkan Lembaga Halal", text="Jumlah", height=380, color_discrete_sequence=["#28A745"])
        fig_hb.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig_hb, use_container_width=True)

    with col4:
        lh_df = to_count_df(filtered["Logo Halal"], "Logo Halal", top_n=10)
        fig_lh = px.bar(lh_df, x="Jumlah", y="Logo Halal", orientation="h", title="Status Logo Halal Kemasan", text="Jumlah", height=380, color_discrete_sequence=["#17A2B8"])
        fig_lh.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig_lh, use_container_width=True)

# --- TAB 3: SPEC MIKROBIOLOGI (TPC, YM, E.COLI, SALMONELLA, COLIFORM) ---
with tab3:
    st.subheader("Standar Spesifikasi Mikrobiologi Bahan Baku")
    include_dash_micro = st.checkbox("Tampilkan item tanpa persyaratan mikrobiologi ('-')", value=False)

    m_col1, m_col2, m_col3 = st.columns(3)
    with m_col1:
        tpc_df = to_count_df(filtered["TPC"], "Batas TPC", top_n=12, exclude_dash=not include_dash_micro)
        fig_tpc = px.bar(tpc_df, x="Jumlah", y="Batas TPC", orientation="h", title="TPC (Total Plate Count)", text="Jumlah", height=360, color_discrete_sequence=["#0077B6"])
        fig_tpc.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig_tpc, use_container_width=True)

    with m_col2:
        ym_df = to_count_df(filtered["YM"], "Batas YM", top_n=12, exclude_dash=not include_dash_micro)
        fig_ym = px.bar(ym_df, x="Jumlah", y="Batas YM", orientation="h", title="YM (Yeast & Mold)", text="Jumlah", height=360, color_discrete_sequence=["#0096C7"])
        fig_ym.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig_ym, use_container_width=True)

    with m_col3:
        col_df = to_count_df(filtered["Coliform"], "Batas Coliform", top_n=12, exclude_dash=not include_dash_micro)
        fig_col = px.bar(col_df, x="Jumlah", y="Batas Coliform", orientation="h", title="Coliform", text="Jumlah", height=360, color_discrete_sequence=["#00B4D8"])
        fig_col.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig_col, use_container_width=True)

    m_col4, m_col5 = st.columns(2)
    with m_col4:
        sal_df = to_count_df(filtered["Salmonella"], "Batas Salmonella", top_n=10, exclude_dash=not include_dash_micro)
        fig_sal = px.bar(sal_df, x="Batas Salmonella", y="Jumlah", color="Batas Salmonella", title="Salmonella", text="Jumlah", height=350)
        st.plotly_chart(fig_sal, use_container_width=True)

    with m_col5:
        ecoli_df = to_count_df(filtered["E#coli"], "Batas E.coli", top_n=12, exclude_dash=not include_dash_micro)
        fig_ecoli = px.bar(ecoli_df, x="Jumlah", y="Batas E.coli", orientation="h", title="E.coli", text="Jumlah", height=350, color_discrete_sequence=["#48CAE4"])
        fig_ecoli.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig_ecoli, use_container_width=True)

    st.markdown("**Tabel Detail Parameter Mikrobiologi per Material**")
    micro_cols = ["MID", "MATERIAL NAME", "GROUP RM", "MANUFACTURE", "TPC", "YM", "Yeast", "Mold", "Coliform", "Enterobactericeae", "Salmonella", "E#coli", "B#cereus", "S# Aureus"]
    avail_micro = [c for c in micro_cols if c in filtered.columns]
    st.dataframe(filtered[avail_micro], use_container_width=True)

# --- TAB 4: SPEC LOGAM BERAT ---
with tab4:
    st.subheader("Standar Spesifikasi Logam Berat (Pb, Hg, As, Cd)")
    include_dash_hm = st.checkbox("Tampilkan item tanpa batas logam berat ('-')", value=False)

    hm1, hm2 = st.columns(2)
    with hm1:
        pb_df = to_count_df(filtered["Pb"], "Batas Pb", top_n=12, exclude_dash=not include_dash_hm)
        fig_pb = px.bar(pb_df, x="Jumlah", y="Batas Pb", orientation="h", title="Timbal (Pb)", text="Jumlah", height=350, color_discrete_sequence=["#6C757D"])
        fig_pb.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig_pb, use_container_width=True)

    with hm2:
        as_df = to_count_df(filtered["As"], "Batas As", top_n=12, exclude_dash=not include_dash_hm)
        fig_as = px.bar(as_df, x="Jumlah", y="Batas As", orientation="h", title="Arsen (As)", text="Jumlah", height=350, color_discrete_sequence=["#495057"])
        fig_as.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig_as, use_container_width=True)

    hm3, hm4 = st.columns(2)
    with hm3:
        hg_df = to_count_df(filtered["Hg"], "Batas Hg", top_n=12, exclude_dash=not include_dash_hm)
        fig_hg = px.bar(hg_df, x="Jumlah", y="Batas Hg", orientation="h", title="Merkuri (Hg)", text="Jumlah", height=350, color_discrete_sequence=["#ADB5BD"])
        fig_hg.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig_hg, use_container_width=True)

    with hm4:
        cd_df = to_count_df(filtered["Cd"], "Batas Cd", top_n=12, exclude_dash=not include_dash_hm)
        fig_cd = px.bar(cd_df, x="Jumlah", y="Batas Cd", orientation="h", title="Kadmium (Cd)", text="Jumlah", height=350, color_discrete_sequence=["#343A40"])
        fig_cd.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig_cd, use_container_width=True)

    hm_cols = ["MID", "MATERIAL NAME", "GROUP RM", "MANUFACTURE", "Pb", "Hg", "As", "Cd", "Sn", "Fe", "Cu", "Zn"]
    avail_hm = [c for c in hm_cols if c in filtered.columns]
    st.dataframe(filtered[avail_hm], use_container_width=True)

# --- TAB 5: ALLERGEN & RM SAFETY ---
with tab5:
    st.subheader("Profil Allergen & Keamanan Bahan Baku (RM Safety)")
    a1, a2 = st.columns(2)
    with a1:
        al_df = to_count_df(filtered["ALLERGEN"], "Status Allergen")
        fig_al = px.bar(al_df, x="Status Allergen", y="Jumlah", color="Status Allergen", title="Proporsi Allergen vs Non-Allergen", text="Jumlah", height=380)
        st.plotly_chart(fig_al, use_container_width=True)

    with a2:
        if not df_allergen.empty:
            valid_mats = set(filtered["MATERIAL NAME"].astype(str).str.strip())
            sub_al = df_allergen[df_allergen["MATERIAL NAME"].isin(valid_mats)]
            tot_al_df = to_count_df(sub_al["Total Allergen"], "Kategori Kombinasi", exclude_dash=True)
            fig_tot_al = px.bar(tot_al_df, x="Jumlah", y="Kategori Kombinasi", orientation="h", title="Allergen Tunggal vs Kombinasi", text="Jumlah", height=380, color_discrete_sequence=["#E63946"])
            fig_tot_al.update_layout(yaxis={"categoryorder": "total ascending"})
            st.plotly_chart(fig_tot_al, use_container_width=True)

    if not df_allergen.empty:
        valid_mats = set(filtered["MATERIAL NAME"].astype(str).str.strip())
        sub_al = df_allergen[df_allergen["MATERIAL NAME"].isin(valid_mats)]
        type_al_df = to_count_df(sub_al["Type Of Allergen"], "Jenis Allergen", top_n=15, exclude_dash=True)
        fig_type_al = px.bar(type_al_df, x="Jumlah", y="Jenis Allergen", orientation="h", title="Top 15 Jenis Allergen (Type Of Allergen)", text="Jumlah", height=450, color_discrete_sequence=["#D62828"])
        fig_type_al.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig_type_al, use_container_width=True)

        with st.expander("Lihat Daftar Material Berdasarkan Jenis Allergen"):
            st.dataframe(sub_al[sub_al["Type Of Allergen"].notna() & (~sub_al["Type Of Allergen"].isin(["nan", "-", ""]))], use_container_width=True)

    st.markdown("**Parameter RM Safety Lainnya (GMO, ETO, PHO-FHO, Irradiation)**")
    s1, s2, s3, s4 = st.columns(4)
    with s1:
        st.plotly_chart(px.bar(to_count_df(filtered["GMO/ NON GMO"], "GMO"), x="GMO", y="Jumlah", title="Status GMO", text="Jumlah", height=300), use_container_width=True)
    with s2:
        st.plotly_chart(px.bar(to_count_df(filtered["ETO"], "ETO"), x="ETO", y="Jumlah", title="Status ETO", text="Jumlah", height=300), use_container_width=True)
    with s3:
        st.plotly_chart(px.bar(to_count_df(filtered["PHO-FHO"], "PHO-FHO"), x="PHO-FHO", y="Jumlah", title="Status PHO-FHO", text="Jumlah", height=300), use_container_width=True)
    with s4:
        st.plotly_chart(px.bar(to_count_df(filtered["Irradiation/ Ionisation"], "Irradiation"), x="Irradiation", y="Jumlah", title="Irradiation", text="Jumlah", height=300), use_container_width=True)

# --- TAB 6: STORAGE & PACKAGING ---
with tab6:
    col1, col2 = st.columns(2)
    with col1:
        rm_df = to_count_df(filtered["Room"], "Ruang Penyimpanan")
        fig_rm = px.bar(rm_df, x="Ruang Penyimpanan", y="Jumlah", color="Ruang Penyimpanan", title="Distribusi Storage Room", text="Jumlah", height=400)
        st.plotly_chart(fig_rm, use_container_width=True)

    with col2:
        pkg_df = to_count_df(filtered["PACKAGING"], "Jenis Kemasan", top_n=12)
        fig_pkg = px.bar(pkg_df, x="Jumlah", y="Jenis Kemasan", orientation="h", title="Top 12 Jenis Packaging", text="Jumlah", height=400, color_discrete_sequence=["#F18F01"])
        fig_pkg.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig_pkg, use_container_width=True)

    st.markdown("**Detail Kondisi Penyimpanan (Room, RH %, Suhu °C)**")
    st_cols = ["MID", "MATERIAL NAME", "GROUP RM", "MANUFACTURE", "Room", "RH  (%)", "T (◦C)", "EXP# (m)", "PACKAGING"]
    avail_st = [c for c in st_cols if c in filtered.columns]
    st.dataframe(filtered[avail_st], use_container_width=True)

# --- TAB 7: MASTER DATA & EXPORT ---
with tab7:
    st.subheader("Seluruh Data Terfilter")
    st.dataframe(filtered, use_container_width=True)

    csv_data = filtered.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="⬇️ Download Data Terfilter (CSV)",
        data=csv_data,
        file_name="Filtered_RM_Assessment_Lengkap.csv",
        mime="text/csv"
    )
