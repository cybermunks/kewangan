import streamlit as st
import pandas as pd
import plotly.express as px
import os
from fpdf import FPDF

# 1. KONFIGURASI ASAS
DATA_FILE = 'rekod_kewangan.csv'
WARNA_JENIS = {"Pendapatan": "#2ECC71", "Perbelanjaan": "#E74C3C"}

def muat_data():
    if os.path.exists(DATA_FILE):
        try:
            df_temp = pd.read_csv(DATA_FILE)
            df_temp['Tarikh'] = pd.to_datetime(df_temp['Tarikh']).dt.date
            return df_temp
        except:
            return pd.DataFrame(columns=['Tarikh', 'Kategori', 'Jenis', 'Amaun'])
    return pd.DataFrame(columns=['Tarikh', 'Kategori', 'Jenis', 'Amaun'])

# Fungsi Bina PDF
def buat_pdf(df_filtered, bulan, tahun, in_amt, out_amt, baki):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", 'B', 16)
    pdf.cell(190, 10, f"LAPORAN KEWANGAN: {bulan.upper()} {tahun}", ln=True, align='C')
    pdf.ln(10)
    
    pdf.set_font("Arial", 'B', 12)
    pdf.cell(100, 10, f"Ringkasan Kewangan:", ln=True)
    pdf.set_font("Arial", '', 12)
    pdf.cell(100, 8, f"- Total Pendapatan: RM {in_amt:,.2f}", ln=True)
    pdf.cell(100, 8, f"- Total Perbelanjaan: RM {out_amt:,.2f}", ln=True)
    pdf.cell(100, 8, f"- Baki Bersih: RM {baki:,.2f}", ln=True)
    pdf.ln(10)
    
    pdf.set_font("Arial", 'B', 10)
    pdf.cell(30, 10, "Tarikh", 1)
    pdf.cell(60, 10, "Kategori", 1)
    pdf.cell(40, 10, "Jenis", 1)
    pdf.cell(40, 10, "Amaun (RM)", 1)
    pdf.ln()
    
    pdf.set_font("Arial", size=10)
    for _, row in df_filtered.iterrows():
        pdf.cell(30, 10, str(row['Tarikh']), 1)
        pdf.cell(60, 10, str(row['Kategori']), 1)
        pdf.cell(40, 10, str(row['Jenis']), 1)
        pdf.cell(40, 10, f"{row['Amaun']:,.2f}", 1)
        pdf.ln()
    return pdf.output(dest='S').encode('latin-1')

# 2. UI UTAMA
st.set_page_config(page_title="Sistem Kewangan Pro", layout="wide")
st.title("💰 Pengurus Kewangan Peribadi (Versi Penuh)")

df = muat_data()

# 3. SIDEBAR
with st.sidebar:
    st.header("📥 Masukkan Data")
    tarikh_in = st.date_input("Tarikh")
    jenis_in = st.selectbox("Jenis", ["Pendapatan", "Perbelanjaan"])
    kat_in = st.selectbox("Kategori", ["Gaji", "Bonus", "Makanan", "Sewa", "Transport", "Hiburan", "Bil & Utiliti", "Lain-lain"])
    amaun_in = st.number_input("Amaun (RM)", min_value=0.0, step=10.0)
    
    if st.button("Simpan Transaksi", use_container_width=True):
        new_row = pd.DataFrame([[tarikh_in, kat_in, jenis_in, amaun_in]], columns=['Tarikh', 'Kategori', 'Jenis', 'Amaun'])
        df = pd.concat([df, new_row], ignore_index=True)
        df.to_csv(DATA_FILE, index=False)
        st.success("Berjaya Disimpan!")
        st.rerun()

    st.divider()
    st.header("🎯 Target Bajet")
    target_bajet = st.number_input("Had Belanja Bulanan (RM)", min_value=0.0, value=2000.0)

    st.divider()
    st.header("⚙️ Kawalan Data")
    if not df.empty:
        csv_dl = df.to_csv(index=False).encode('utf-8')
        st.download_button("📥 Export CSV", data=csv_dl, file_name='data_kewangan.csv', use_container_width=True)
    
    confirm_reset = st.checkbox("Sahkan untuk padam semua data")
    if st.button("🗑️ Reset Semua", type="primary", use_container_width=True, disabled=not confirm_reset):
        if os.path.exists(DATA_FILE):
            os.remove(DATA_FILE)
            st.rerun()

# 4. DASHBOARD
if not df.empty:
    df_proc = df.copy()
    df_proc['Tarikh'] = pd.to_datetime(df_proc['Tarikh'])
    df_proc['Tahun'] = df_proc['Tarikh'].dt.year
    df_proc['Bulan_No'] = df_proc['Tarikh'].dt.month
    df_proc['Bulan'] = df_proc['Tarikh'].dt.strftime('%B')

    st.subheader("🔍 Penapis Laporan")
    c1, c2 = st.columns(2)
    tahun_pilih = c1.selectbox("Tahun", sorted(df_proc['Tahun'].unique(), reverse=True))
    bulan_pilih = c2.selectbox("Bulan", df_proc[df_proc['Tahun']==tahun_pilih]['Bulan'].unique())

    df_filtered = df_proc[(df_proc['Tahun'] == tahun_pilih) & (df_proc['Bulan'] == bulan_pilih)]

    if not df_filtered.empty:
        in_amt = df_filtered[df_filtered['Jenis'] == 'Pendapatan']['Amaun'].sum()
        out_amt = df_filtered[df_filtered['Jenis'] == 'Perbelanjaan']['Amaun'].sum()
        baki = in_amt - out_amt

        # Status Bajet
        st.write(f"**Status Bajet {bulan_pilih}:** RM {out_amt:,.2f} / RM {target_bajet:,.2f}")
        peratus = min(out_amt / target_bajet, 1.0) if target_bajet > 0 else 0
        st.progress(peratus)
        if out_amt > target_bajet: st.error(f"⚠️ Melebihi bajet sebanyak RM {out_amt-target_bajet:,.2f}!")

        # Metrik & PDF
        col_m, col_p = st.columns([4, 1])
        with col_m:
            m1, m2, m3 = st.columns(3)
            m1.metric("Pendapatan", f"RM {in_amt:,.2f}")
            m2.metric("Perbelanjaan", f"RM {out_amt:,.2f}")
            m3.metric("Baki", f"RM {baki:,.2f}")
        with col_p:
            pdf_out = buat_pdf(df_filtered.sort_values('Tarikh'), bulan_pilih, tahun_pilih, in_amt, out_amt, baki)
            st.download_button("📄 Laporan PDF", data=pdf_out, file_name=f'Laporan_{bulan_pilih}.pdf', mime='application/pdf', use_container_width=True)

        st.divider()
        g1, g2 = st.columns(2)
        with g1:
            fig_pie = px.pie(df_filtered[df_filtered['Jenis'] == 'Perbelanjaan'], values='Amaun', names='Kategori', title="Pecahan Belanja", hole=0.4)
            st.plotly_chart(fig_pie, use_container_width=True)
        with g2:
            fig_bar = px.bar(df_filtered, x='Tarikh', y='Amaun', color='Jenis', barmode='group', title="Aliran Harian", color_discrete_map=WARNA_JENIS)
            st.plotly_chart(fig_bar, use_container_width=True)

        # Trend Tahunan
        st.subheader(f"📈 Trend Tahunan {tahun_pilih}")
        df_trend = df_proc[df_proc['Tahun'] == tahun_pilih].groupby(['Bulan_No', 'Bulan', 'Jenis'])['Amaun'].sum().reset_index().sort_values('Bulan_No')
        fig_line = px.line(df_trend, x='Bulan', y='Amaun', color='Jenis', markers=True, title="Aliran Tunai", line_shape="spline", color_discrete_map=WARNA_JENIS)
        fig_line.update_traces(line=dict(width=3))
        st.plotly_chart(fig_line, use_container_width=True)

        with st.expander("Senarai Transaksi"):
            st.dataframe(df_filtered[['Tarikh', 'Kategori', 'Jenis', 'Amaun']].sort_values('Tarikh', ascending=False), use_container_width=True)
else:
    st.info("Tiada data ditemui.")