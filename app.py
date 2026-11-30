import streamlit as st
import pandas as pd
import os
import tempfile
from core.analysis import analyze_dtwl, analyze_fluctuation
from core.charts import plot_dtwl_chart, plot_fluctuation_chart
from core.spatial_map import generate_spatial_map
from core.docx_builder import build_bulletin_docx

st.set_page_config(page_title="CGWB Ground Water Bulletin Generator", layout="wide")
st.title("💧 CGWB Ground Water Level Bulletin Generator (Offline)")
st.markdown("Upload your master water level Excel file, select columns dynamically, customize interpolation & bar charts, and export the complete `.docx` report.")

# --- SIDEBAR: GLOBAL SETTINGS ---
st.sidebar.header("1. Report Metadata")
season_title = st.sidebar.text_input("Bulletin Period / Season", value="November 2026")
annual_label = st.sidebar.text_input("Annual Comparison Label", value="Nov 2025 to Nov 2026")
decadal_label = st.sidebar.text_input("Decadal Comparison Label", value="Decadal Mean Nov (2016–2025) to Nov 2026")
rise_sign = st.sidebar.radio("Fluctuation Sign Convention in Excel", ["Positive (+) = Rise", "Negative (-) = Rise"])
rise_is_positive = (rise_sign == "Positive (+) = Rise")

st.sidebar.header("2. Optional GIS Shapefiles")
india_shp = st.sidebar.file_uploader("India / State Boundary Shapefile (.zip or .shp)", type=["zip", "shp"])
hilly_shp = st.sidebar.file_uploader("Hilly / No-Data Mask Shapefile (.zip or .shp)", type=["zip", "shp"])

# --- MAIN TABS ---
tab_data, tab_viz, tab_sec14, tab_export = st.tabs([
    "📂 Step 1: Data & Column Selection",
    "📊 Step 2: Maps & Bar Charts Styling",
    "🗺️ Step 3: Sections 1–4 Assets (Optional)",
    "📄 Step 4: Generate & Download Bulletin"
])

with tab_data:
    wl_file = st.file_uploader("Upload Master Water Level Excel / CSV", type=["xlsx", "xls", "csv"])
    if wl_file:
        if wl_file.name.endswith('.csv'):
            df = pd.read_csv(wl_file)
        else:
            xl = pd.ExcelFile(wl_file)
            sheet = st.selectbox("Select Excel Sheet", xl.sheet_names)
            df = xl.parse(sheet)
        st.success(f"Loaded {len(df):,} rows and {len(df.columns)} columns.")
        st.dataframe(df.head(5), use_container_width=True)
        
        cols = df.columns.tolist()
        c1, c2, c3 = st.columns(3)
        with c1:
            state_col = st.selectbox("State / UT Column", cols, index=0)
            lat_col = st.selectbox("Latitude Column", cols, index=min(1, len(cols)-1))
            lon_col = st.selectbox("Longitude Column", cols, index=min(2, len(cols)-1))
        with c2:
            dtwl_col = st.selectbox("Depth to Water Level Column (Nov 2026)", cols, index=min(3, len(cols)-1))
            ann_col = st.selectbox("Annual Fluctuation Column", cols, index=min(4, len(cols)-1))
        with c3:
            dec_col = st.selectbox("Decadal Fluctuation Column", cols, index=min(5, len(cols)-1))
            
        st.session_state['df'] = df
        st.session_state['col_map'] = {
            'state': state_col, 'lat': lat_col, 'lon': lon_col,
            'dtwl': dtwl_col, 'ann': ann_col, 'dec': dec_col
        }

with tab_viz:
    st.subheader("Spatial Map & Interpolation Settings")
    m1, m2, m3 = st.columns(3)
    with m1:
        interp_method = st.selectbox(
            "Spatial Interpolation Method",
            ["IDW (Inverse Distance Weighting)", "Ordinary Kriging", "Linear TIN", "Nearest Neighbor", "None (Station Points Only)"]
        )
    with m2:
        grid_res = st.slider("Interpolation Grid Resolution", 100, 500, 250, step=50)
    with m3:
        idw_power = st.slider("IDW Power Parameter", 1.0, 4.0, 2.0, step=0.5)
        
    st.markdown("**Custom Map Color Palette (DTWL Ranges)**")
    mc = st.columns(6)
    c_0_2 = mc[0].color_picker("0–2 m", "#005CE6")
    c_2_5 = mc[1].color_picker("2–5 m", "#38A800")
    c_5_10 = mc[2].color_picker("5–10 m", "#FFFF73")
    c_10_20 = mc[3].color_picker("10–20 m", "#FFAA00")
    c_20_40 = mc[4].color_picker("20–40 m", "#E60000")
    c_gt_40 = mc[5].color_picker(">40 m", "#730000")
    dtwl_map_colors = [c_0_2, c_2_5, c_5_10, c_10_20, c_20_40, c_gt_40]
    
    st.divider()
    st.subheader("Bar Diagram Customization")
    b1, b2, b3, b4 = st.columns(4)
    with b1:
        dtwl_chart_type = st.selectbox("DTWL Chart Type", ["Vertical Bar", "Horizontal Bar"])
    with b2:
        fluc_chart_type = st.selectbox("Fluctuation Chart Type", ["Clustered Bar", "Stacked Bar"])
    with b3:
        dtwl_bar_color = st.color_picker("DTWL Bar Color", "#2F5597")
        rise_bar_color = st.color_picker("Rise Bar Color", "#4472C4")
    with b4:
        fall_bar_color = st.color_picker("Fall Bar Color", "#ED7D31")
        show_bar_labels = st.checkbox("Show Value Labels on Bars", value=True)

with tab_sec14:
    st.info("Upload your pre-prepared files for Sections 1–4. Anything left blank will have a clean placeholder in the Word document.")
    s1, s2 = st.columns(2)
    with s1:
        station_table_file = st.file_uploader("Table 2: Total Monitoring Stations (Excel/CSV)", type=["xlsx", "csv"])
        rainfall_table_file = st.file_uploader("Table 3: State-wise IMD Rainfall (Excel/CSV)", type=["xlsx", "csv"])
    with s2:
        aquifer_map_img = st.file_uploader("Figure 1: Major Aquifers Map (PNG/JPG)", type=["png", "jpg", "jpeg"])
        station_map_img = st.file_uploader("Figure 2: Monitoring Stations Map (PNG/JPG)", type=["png", "jpg", "jpeg"])
        rainfall_map_img = st.file_uploader("Figure 3: IMD Rainfall Map (PNG/JPG)", type=["png", "jpg", "jpeg"])

with tab_export:
    if 'df' not in st.session_state:
        st.warning("Please upload your Master Water Level Excel/CSV file in Step 1 first.")
    else:
        if st.button("🚀 Run Analysis & Generate Complete Bulletin (.docx)", type="primary"):
            with st.spinner("Running statistical categorization, generating charts & maps, and assembling Word report..."):
                tmpdir = tempfile.mkdtemp()
                df = st.session_state['df']
                cmap_cols = st.session_state['col_map']
                
                # Save uploaded shapefiles/images temporarily
                def save_temp(uploaded):
                    if uploaded is None:
                        return None
                    p = os.path.join(tmpdir, uploaded.name)
                    with open(p, "wb") as f:
                        f.write(uploaded.getbuffer())
                    return p
                    
                india_shp_path = save_temp(india_shp)
                hilly_shp_path = save_temp(hilly_shp)
                aq_img_path = save_temp(aquifer_map_img)
                st_img_path = save_temp(station_map_img)
                rf_img_path = save_temp(rainfall_map_img)
                
                st_df = pd.read_excel(station_table_file) if (station_table_file and station_table_file.name.endswith('xlsx')) else (pd.read_csv(station_table_file) if station_table_file else None)
                rf_df = pd.read_excel(rainfall_table_file) if (rainfall_table_file and rainfall_table_file.name.endswith('xlsx')) else (pd.read_csv(rainfall_table_file) if rainfall_table_file else None)
                
                # 1. Run Analysis
                dtwl_res = analyze_dtwl(df, cmap_cols['dtwl'], cmap_cols['state'])
                ann_res = analyze_fluctuation(df, cmap_cols['ann'], cmap_cols['state'], rise_is_positive)
                dec_res = analyze_fluctuation(df, cmap_cols['dec'], cmap_cols['state'], rise_is_positive)
                
                # 2. Generate Bar Charts
                dtwl_chart_path = plot_dtwl_chart(
                    dtwl_res['summary_df'],
                    title=f"% of wells showing depth to water level (mbgl) in different ranges, {season_title}, India",
                    chart_type=dtwl_chart_type,
                    bar_color=dtwl_bar_color,
                    show_labels=show_bar_labels,
                    output_path=os.path.join(tmpdir, "fig_dtwl_chart.png")
                )
                ann_chart_path = plot_fluctuation_chart(
                    ann_res['summary_df'],
                    title=f"Annual Water Level Fluctuation ({annual_label}) in unconfined aquifer, India",
                    chart_type=fluc_chart_type,
                    rise_color=rise_bar_color,
                    fall_color=fall_bar_color,
                    show_labels=show_bar_labels,
                    output_path=os.path.join(tmpdir, "fig_ann_chart.png")
                )
                dec_chart_path = plot_fluctuation_chart(
                    dec_res['summary_df'],
                    title=f"Decadal Water Level Fluctuation ({decadal_label}) in unconfined aquifer, India",
                    chart_type=fluc_chart_type,
                    rise_color=rise_bar_color,
                    fall_color=fall_bar_color,
                    show_labels=show_bar_labels,
                    output_path=os.path.join(tmpdir, "fig_dec_chart.png")
                )
                
                # 3. Generate Spatial Maps
                dtwl_map_path = generate_spatial_map(
                    df, cmap_cols['lat'], cmap_cols['lon'], cmap_cols['dtwl'],
                    map_mode='DTWL', interp_method=interp_method, grid_res=grid_res, idw_power=idw_power,
                    shapefile_path=india_shp_path, hilly_shapefile_path=hilly_shp_path,
                    custom_colors=dtwl_map_colors,
                    title=f"Depth to Water Level Map ({season_title})",
                    output_path=os.path.join(tmpdir, "map_dtwl.png")
                )
                ann_map_path = generate_spatial_map(
                    df, cmap_cols['lat'], cmap_cols['lon'], cmap_cols['ann'],
                    map_mode='FLUCTUATION', interp_method=interp_method, grid_res=grid_res, idw_power=idw_power,
                    shapefile_path=india_shp_path, hilly_shapefile_path=hilly_shp_path,
                    title=f"Water Level Fluctuation ({annual_label})",
                    output_path=os.path.join(tmpdir, "map_ann.png")
                )
                dec_map_path = generate_spatial_map(
                    df, cmap_cols['lat'], cmap_cols['lon'], cmap_cols['dec'],
                    map_mode='FLUCTUATION', interp_method=interp_method, grid_res=grid_res, idw_power=idw_power,
                    shapefile_path=india_shp_path, hilly_shapefile_path=hilly_shp_path,
                    title=f"Water Level Fluctuation ({decadal_label})",
                    output_path=os.path.join(tmpdir, "map_dec.png")
                )
                
                fig_paths = {
                    'dtwl_chart': dtwl_chart_path,
                    'ann_chart': ann_chart_path,
                    'dec_chart': dec_chart_path,
                    'dtwl_map': dtwl_map_path,
                    'ann_map': ann_map_path,
                    'dec_map': dec_map_path
                }
                
                # 4. Build Word Document
                out_docx = os.path.join(tmpdir, f"CGWB_Bulletin_{season_title.replace(' ', '_')}.docx")
                build_bulletin_docx(
                    season_title=season_title,
                    dtwl_res=dtwl_res,
                    annual_res=ann_res,
                    decadal_res=dec_res,
                    annual_period_label=annual_label,
                    decadal_period_label=decadal_label,
                    fig_paths=fig_paths,
                    station_df=st_df,
                    rainfall_df=rf_df,
                    aquifer_map_path=aq_img_path,
                    station_map_path=st_img_path,
                    rainfall_map_path=rf_img_path,
                    output_docx_path=out_docx
                )
                
                st.success("✅ Bulletin Generated Successfully!")
                c_p1, c_p2, c_p3 = st.columns(3)
                c_p1.image(dtwl_map_path, caption="Generated DTWL Map")
                c_p2.image(ann_map_path, caption="Generated Annual Fluctuation Map")
                c_p3.image(dec_map_path, caption="Generated Decadal Fluctuation Map")
                
                with open(out_docx, "rb") as f_doc:
                    st.download_button(
                        label="⬇️ Download Complete Word Report (.docx)",
                        data=f_doc,
                        file_name=os.path.basename(out_docx),
                        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                    )
