import pandas as pd
import plotly.express as px
import streamlit as st
from postgrest.exceptions import APIError

from modules.db_supabase import get_stress_comfort_responses


SURVEY_SECTIONS = {
    "Ringkasan": [],
    "Jawaban terbuka": [],
    "B. Kondisi umum diri": [
        ("kenyamanan_pondok", "Kenyamanan selama di pondok", False),
        ("frekuensi_stres", "Frekuensi merasa stres", False),
    ],
    "C. Kegiatan dan jadwal": [],
    "D. Tahfidz dan pelajaran": [
        ("perasaan_tahfidz", "Perasaan terhadap target dan kegiatan tahfidz", False),
        ("kesulitan_tahfidz", "Kesulitan dalam tahfidz", True),
        ("perasaan_pelajaran", "Perasaan terhadap pelajaran", False),
        ("kesulitan_belajar", "Kesulitan dalam kegiatan belajar", True),
    ],
    "E. Tata tertib dan pembinaan": [
        ("perasaan_peraturan", "Perasaan terhadap peraturan", False),
        ("perasaan_saat_ditegur", "Perasaan saat mendapat teguran", False),
    ],
    "F. Hubungan pertemanan": [
        ("kondisi_pertemanan", "Kondisi pertemanan", False),
        ("pengalaman_pertemanan", "Pengalaman terkait pertemanan", True),
        ("kelompok_pertemanan_dominan", "Kelompok pertemanan tertutup/dominan", False),
        ("konflik_terbawa_ke_asrama", "Konflik kelas terbawa ke asrama", False),
        ("dampak_masalah_pertemanan", "Dampak masalah pertemanan", False),
    ],
    "G. Fasilitas asrama": [
        ("kondisi_fasilitas", "Kondisi fasilitas pondok", False),
        ("fasilitas_tidak_nyaman", "Fasilitas/kondisi yang tidak nyaman", True),
    ],
    "H. Pengalaman dan keluhan": [],
    "I. Evaluasi sistem asrama": [
        ("pilihan_sistem_asrama", "Sistem asrama yang dipilih", False),
        ("alasan_sistem_asrama", "Alasan memilih sistem asrama", True),
    ],
}

OPEN_RESPONSE_SECTIONS = {
    "C. Kegiatan dan jadwal": [
        ("perasaan_kegiatan_harian", "Perasaan terhadap kegiatan harian"),
        ("kegiatan_paling_melelahkan", "Kegiatan paling melelahkan"),
        ("alasan_kegiatan_berat", "Alasan kegiatan terasa berat"),
        ("kegiatan_disukai", "Kegiatan yang disukai"),
    ],
    "H. Pengalaman dan keluhan": [
        ("hal_paling_tidak_nyaman", "Hal paling tidak nyaman"),
        ("pengalaman_dan_frekuensi", "Pengalaman dan frekuensinya"),
        ("harapan_perbaikan", "Harapan perbaikan"),
    ],
}

OPEN_RESPONSE_FIELDS = [
    ("reaksi_saat_tertekan", "Yang dirasakan saat tertekan"),
    ("perasaan_kegiatan_harian", "Perasaan terhadap kegiatan harian"),
    ("kegiatan_paling_melelahkan", "Kegiatan paling melelahkan"),
    ("alasan_kegiatan_berat", "Alasan kegiatan terasa berat"),
    ("kegiatan_disukai", "Kegiatan yang disukai"),
    ("peraturan_sulit", "Peraturan yang paling sulit dijalani"),
    ("kesulitan_tahfidz_lainnya", "Kesulitan tahfidz lainnya"),
    ("kesulitan_belajar_lainnya", "Kesulitan belajar lainnya"),
    ("peraturan_sulit_lainnya", "Keterangan peraturan sulit (respons lama)"),
    ("fasilitas_lainnya", "Fasilitas/kondisi lainnya"),
    ("hal_paling_tidak_nyaman", "Hal paling tidak nyaman"),
    ("pengalaman_dan_frekuensi", "Pengalaman dan frekuensinya"),
    ("harapan_perbaikan", "Harapan perbaikan"),
    ("alasan_sistem_asrama_lainnya", "Alasan sistem asrama lainnya"),
    ("pengalaman_mendorong_perubahan", "Pengalaman yang mendorong perubahan"),
    ("masukan_untuk_pengasuh", "Masukan untuk pengasuh"),
]


def build_survey_dataframe(responses):
    rows = [
        response["data"]
        for response in responses
        if isinstance(response.get("data"), dict)
    ]
    return pd.DataFrame(rows)


def response_distribution(dataframe, field, multiple=False):
    empty = pd.DataFrame(columns=["Jawaban", "Jumlah", "Persentase"])
    if field not in dataframe.columns:
        return empty

    values = dataframe[field]
    if multiple:
        values = values.explode()
    values = values.dropna().astype(str).str.strip()
    values = values[~values.isin(["", "Pilih jawaban"])]
    if values.empty:
        return empty

    counts = values.value_counts().rename_axis("Jawaban").reset_index(name="Jumlah")
    counts["Persentase"] = (counts["Jumlah"] / len(dataframe) * 100).round(1)
    return counts


def selected_answer_stats(dataframe, field, answers):
    if field not in dataframe.columns or dataframe.empty:
        return 0, 0.0
    count = int(dataframe[field].isin(answers).sum())
    return count, round(count / len(dataframe) * 100, 1)


def format_open_answer(value):
    if isinstance(value, list):
        return ", ".join(str(item) for item in value)
    if value is None or value is pd.NA:
        return ""
    if pd.isna(value):
        return ""
    return str(value).strip()


def _render_distribution(dataframe, field, title, multiple=False):
    counts = response_distribution(dataframe, field, multiple)
    st.markdown(f"#### {title}")
    if counts.empty:
        st.info("Belum ada jawaban untuk pertanyaan ini.")
        return

    figure = px.bar(
        counts,
        x="Jumlah",
        y="Jawaban",
        orientation="h",
        text="Jumlah",
        labels={"Jumlah": "Jumlah respons", "Jawaban": ""},
    )
    figure.update_layout(
        height=max(300, len(counts) * 42),
        yaxis={"categoryorder": "total ascending"},
        margin={"l": 10, "r": 10, "t": 10, "b": 10},
    )
    st.plotly_chart(figure, use_container_width=True, key=f"stress_survey_{field}")
    st.dataframe(counts, use_container_width=True, hide_index=True)


def _render_summary(dataframe):
    total = len(dataframe)
    summaries = [
        (
            "Sering merasa stres",
            "frekuensi_stres",
            {"Sering", "Sangat sering"},
        ),
        (
            "Terbebani oleh tahfidz",
            "perasaan_tahfidz",
            {"Terbebani", "Sangat tertekan"},
        ),
        (
            "Pertemanan cukup/sangat memengaruhi kenyamanan",
            "dampak_masalah_pertemanan",
            {"Cukup berpengaruh", "Sangat berpengaruh"},
        ),
        (
            "Merasa takut/tertekan atau dipermalukan saat ditegur",
            "perasaan_saat_ditegur",
            {"Merasa takut atau tertekan", "Merasa dipermalukan atau tidak dipahami"},
        ),
    ]
    columns = st.columns(len(summaries))
    for column, (label, field, answers) in zip(columns, summaries):
        count, percentage = selected_answer_stats(dataframe, field, answers)
        column.metric(label, f"{count} ({percentage}%)")

    st.caption(
        f"Persentase dihitung dari seluruh {total} respons. Ini ringkasan deskriptif, "
        "bukan diagnosis atau penilaian terhadap individu."
    )
    summary_fields = [
        ("frekuensi_stres", "Frekuensi merasa stres", False),
        ("perasaan_tahfidz", "Perasaan terhadap tahfidz", False),
        ("dampak_masalah_pertemanan", "Dampak masalah pertemanan", False),
        ("perasaan_saat_ditegur", "Perasaan saat mendapat teguran", False),
    ]
    columns = st.columns(2)
    for index, (field, title, multiple) in enumerate(summary_fields):
        with columns[index % 2]:
            _render_distribution(dataframe, field, title, multiple)


def _render_selected_section(dataframe, section):
    questions = SURVEY_SECTIONS[section]
    if section == "Ringkasan":
        _render_summary(dataframe)
        return

    if section == "Jawaban terbuka":
        _render_open_responses(dataframe)
        return

    if section in OPEN_RESPONSE_SECTIONS:
        _render_open_responses(dataframe, fields=OPEN_RESPONSE_SECTIONS[section])
        return

    columns = st.columns(2)
    for index, (field, title, multiple) in enumerate(questions):
        with columns[index % 2]:
            _render_distribution(dataframe, field, title, multiple)

def _render_open_responses(dataframe, fields=None):
    st.subheader("Jawaban Terbuka")
    st.caption(
        "Respons tidak ditautkan ke akun, tetapi kelas, lama tinggal, dan isi jawaban "
        "dapat memberi petunjuk identitas. Jaga kerahasiaan data ini."
    )
    selected_fields = fields or OPEN_RESPONSE_FIELDS
    available_fields = [
        (field, label)
        for field, label in selected_fields
        if field in dataframe.columns
    ]
    columns = [
        field for field in ("kelas", "lama_tinggal_bulan")
        if field in dataframe.columns
    ] + [field for field, _ in available_fields]
    if not columns:
        st.info("Belum ada jawaban terbuka.")
        return

    text_fields = [field for field, _ in available_fields]
    answers = dataframe[columns].copy()
    for field in text_fields:
        answers[field] = answers[field].apply(format_open_answer)
    if text_fields:
        answers = answers[answers[text_fields].ne("").any(axis=1)]
    if answers.empty:
        st.info("Belum ada jawaban terbuka.")
        return

    labels = {
        "kelas": "Kelas",
        "lama_tinggal_bulan": "Lama tinggal (bulan)",
        **dict(available_fields),
    }
    st.dataframe(
        answers.rename(columns=labels),
        use_container_width=True,
        hide_index=True,
    )


def show_stress_comfort_dashboard():
    st.subheader("Hasil Survei Stres dan Kenyamanan")
    st.caption("Analisis ini merangkum respons survei secara agregat dan bukan diagnosis.")

    if "SUPABASE_SERVICE_ROLE_KEY" not in st.secrets:
        st.error(
            "Untuk membaca respons secara privat, tambahkan SUPABASE_SERVICE_ROLE_KEY "
            "ke Streamlit Secrets/server. Jangan gunakan atau tampilkan kunci ini di frontend."
        )
        return

    try:
        responses = get_stress_comfort_responses()
    except APIError as exc:
        st.error("Gagal memuat respons survei dari Supabase.")
        st.caption(str(exc))
        return

    dataframe = build_survey_dataframe(responses)
    if dataframe.empty:
        st.info("Belum ada respons survei yang masuk.")
        return

    st.metric("Total respons", len(dataframe))
    st.warning(
        "Survei tidak menyimpan user ID atau username. Namun, jawaban kelas dan narasi "
        "dapat mengidentifikasi pengisi; perlakukan hasil sebagai data rahasia."
    )

    section = st.selectbox(
        "Pilih bagian analisis",
        list(SURVEY_SECTIONS),
        key="stress_comfort_analysis_section",
    )
    _render_selected_section(dataframe, section)
