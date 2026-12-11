import streamlit as st
from postgrest.exceptions import APIError

from modules.db_supabase import save_stress_comfort_response


NO_FRIEND_EXPERIENCE = "Tidak mengalami hal-hal tersebut"


def validate_friend_experiences(selected):
    if NO_FRIEND_EXPERIENCE in selected and len(selected) > 1:
        return "Pilih 'Tidak mengalami hal-hal tersebut' saja, atau pilih pengalaman yang sesuai."
    return None


def unanswered_required_choices(answers):
    return [label for label, answer in answers.items() if answer == "Pilih jawaban"]


def render_stress_comfort_survey():
    if st.session_state.get("stress_comfort_survey_saved"):
        st.title("Survei berhasil dikirim")
        st.success("Jazakillahu khairan atas kejujuran dan masukanmu.")
        st.markdown(
            "Semoga Al-Buruj menjadi lingkungan yang aman, nyaman, penuh keberkahan, "
            "serta membantu setiap santriwati tumbuh dalam ilmu, Al-Qur'an, dan akhlak "
            "yang baik."
        )
        st.info("Respons tidak ditautkan ke akun. Kelas, lama tinggal, dan isi jawaban bebas tetap dapat memberi petunjuk tentang identitas, jadi hindari menuliskan nama.")
        if st.button("Isi survei lain"):
            del st.session_state["stress_comfort_survey_saved"]
            st.rerun()
        if st.button("Kembali ke portal peserta"):
            st.query_params["page"] = "survey"
            st.rerun()
        return

    st.title("Survei Tingkat Stres dan Kenyamanan Santriwati")
    st.subheader("Pondok Tahfidz Putri Al-Buruj")
    st.markdown(
        "Survei ini bertujuan memahami pengalaman santriwati selama tinggal di pondok "
        "dan menjadi masukan untuk perbaikan. Survei bukan untuk mencari kesalahan "
        "atau menghukum siapa pun."
    )
    st.markdown(
        "**Petunjuk pengisian**\n"
        "- Jawablah sesuai keadaan yang kamu rasakan selama 1 bulan terakhir.\n"
        "- Tidak ada jawaban benar atau salah.\n"
        "- Kamu boleh memilih lebih dari satu jawaban jika diperlukan.\n"
        "- Survei ini dapat diisi tanpa login dan respons tidak ditautkan ke akun.\n"
        "- Kelas, lama tinggal, atau cerita bebas dapat memberi petunjuk tentang identitas. "
        "Hindari menuliskan nama dirimu maupun orang lain."
    )

    with st.form("stress_comfort_survey_form"):
        st.subheader("A. Identitas")
        kelas = st.text_input("Kelas")
        lama_tinggal_bulan = st.number_input(
            "Lama tinggal di pondok (bulan)",
            min_value=0,
            max_value=600,
            value=0,
            step=1,
        )

        st.subheader("B. Kondisi Umum Diri")
        kenyamanan = st.selectbox(
            "Bagaimana tingkat kenyamananmu selama tinggal di pondok?",
            ["Pilih jawaban", "Sangat nyaman", "Nyaman", "Cukup nyaman", "Kurang nyaman", "Sangat tidak nyaman"],
        )
        frekuensi_stres = st.selectbox(
            "Seberapa sering kamu merasa stres, tertekan, atau terbebani selama di pondok?",
            ["Pilih jawaban", "Tidak pernah", "Jarang", "Kadang-kadang", "Sering", "Sangat sering"],
        )
        reaksi_tertekan = st.text_area("Apa yang biasanya kamu rasakan ketika sedang tertekan?")

        st.subheader("C. Kegiatan dan Jadwal Pondok")
        perasaan_kegiatan = st.text_area("Bagaimana perasaanmu terhadap kegiatan harian pondok?")
        kegiatan_melelahkan = st.text_area("Kegiatan apa yang paling membuatmu lelah atau tertekan?")
        alasan_kegiatan_berat = st.text_area("Apa yang membuat kegiatan tersebut terasa berat?")
        kegiatan_disukai = st.text_area("Kegiatan apa yang paling kamu sukai dan ingin dipertahankan?")

        st.subheader("D. Tahfidz dan Pelajaran")
        perasaan_tahfidz = st.selectbox(
            "Bagaimana perasaanmu terhadap target dan kegiatan tahfidz?",
            ["Pilih jawaban", "Sangat senang", "Senang", "Biasa saja", "Terbebani", "Sangat tertekan"],
        )
        kesulitan_tahfidz = st.multiselect(
            "Apa yang paling membuatmu kesulitan dalam tahfidz?",
            [
                "Target ziyadah",
                "Murajaah",
                "Setoran dan tasmi'",
                "Ujian hafalan",
                "Hafalan sulit lancar",
                "Takut tidak mencapai target",
                "Takut dimarahi atau mengecewakan ustadzah",
                "Kurang motivasi",
                "Lainnya",
            ],
        )
        kesulitan_tahfidz_lainnya = st.text_input("Jika memilih Lainnya, jelaskan kesulitan tahfidz")
        perasaan_pelajaran = st.selectbox(
            "Bagaimana perasaanmu terhadap pelajaran sekolah dan diniyah?",
            ["Pilih jawaban", "Sangat nyaman", "Nyaman", "Cukup nyaman", "Kurang nyaman", "Sangat tidak nyaman"],
        )
        kesulitan_belajar = st.multiselect(
            "Apa yang paling menyulitkan dalam kegiatan belajar?",
            [
                "Materi sulit dipahami",
                "Tugas terlalu banyak",
                "Waktu belajar kurang",
                "Jadwal bertabrakan dengan kegiatan lain",
                "Takut nilai rendah atau ujian",
                "Cara mengajar kurang sesuai",
                "Lainnya",
            ],
        )
        kesulitan_belajar_lainnya = st.text_input("Jika memilih Lainnya, jelaskan kesulitan belajar")

        st.subheader("E. Tata Tertib dan Pembinaan")
        perasaan_peraturan = st.selectbox(
            "Bagaimana perasaanmu terhadap peraturan pondok?",
            ["Pilih jawaban", "Sangat nyaman", "Nyaman", "Cukup nyaman", "Kurang nyaman", "Sangat tidak nyaman"],
        )
        peraturan_sulit = st.multiselect(
            "Peraturan apa yang paling sulit kamu jalani?",
            [
                "Ketentuan tidur dan bangun",
                "Ketentuan waktu luang",
                "Kebersihan dan piket",
                "Perizinan",
                "Komunikasi dengan keluarga",
                "Penggunaan barang pribadi",
                "Ketentuan belajar dan tahfidz",
                "Lainnya",
            ],
        )
        peraturan_sulit_lainnya = st.text_input("Jika memilih Lainnya, jelaskan peraturan tersebut")
        perasaan_teguran = st.selectbox(
            "Bagaimana perasaanmu ketika mendapat teguran atau konsekuensi dari ustadzah?",
            [
                "Pilih jawaban",
                "Merasa dibimbing",
                "Bisa menerima dan memahami",
                "Biasa saja",
                "Merasa takut atau tertekan",
                "Merasa dipermalukan atau tidak dipahami",
            ],
        )

        st.subheader("F. Hubungan Pertemanan")
        kondisi_pertemanan = st.selectbox(
            "Bagaimana kondisi pertemananmu di pondok?",
            ["Pilih jawaban", "Sangat baik dan nyaman", "Baik", "Cukup baik", "Kurang baik", "Tidak nyaman"],
        )
        pengalaman_teman = st.multiselect(
            "Apakah kamu pernah mengalami hal berikut?",
            [
                "Dikucilkan atau tidak diajak bergabung",
                "Dibicarakan atau digosipkan",
                "Diejek atau disindir",
                "Cerita pribadi disebarkan",
                "Teman mengajak orang lain menjauhi seseorang",
                "Teman mengatur dengan siapa saya boleh berteman",
                "Merasa harus mengikuti kemauan kelompok agar diterima",
                "Konflik kecil berkembang menjadi konflik kelompok",
                "Takut atau tidak nyaman terhadap teman tertentu",
                NO_FRIEND_EXPERIENCE,
            ],
        )
        kelompok_dominan = st.selectbox(
            "Apakah terdapat kelompok pertemanan yang tertutup atau terlalu dominan di kelas/asrama?",
            ["Pilih jawaban", "Tidak ada", "Ada, tetapi tidak mengganggu", "Ada dan terkadang menimbulkan masalah", "Ada dan sering membuat orang lain tidak nyaman"],
        )
        konflik_asrama = st.selectbox(
            "Apakah konflik pertemanan di kelas terbawa sampai ke kamar/asrama?",
            ["Pilih jawaban", "Tidak pernah", "Jarang", "Kadang-kadang", "Sering"],
        )
        dampak_pertemanan = st.selectbox(
            "Seberapa besar masalah pertemanan memengaruhi kenyamananmu di pondok?",
            ["Pilih jawaban", "Tidak berpengaruh", "Sedikit berpengaruh", "Cukup berpengaruh", "Sangat berpengaruh"],
        )

        st.subheader("G. Fasilitas dan Kenyamanan Asrama")
        kondisi_fasilitas = st.selectbox(
            "Bagaimana kondisi fasilitas pondok menurutmu?",
            ["Pilih jawaban", "Sangat baik", "Baik", "Cukup", "Kurang", "Sangat kurang"],
        )
        fasilitas_tidak_nyaman = st.multiselect(
            "Fasilitas atau kondisi apa yang paling membuatmu tidak nyaman?",
            [
                "Kamar tidur",
                "Kamar mandi",
                "Tempat wudhu",
                "Ruang belajar",
                "Ruang tahfidz",
                "Makanan",
                "Air dan kebersihan",
                "Kurangnya privasi atau ruang pribadi",
                "Lainnya",
            ],
        )
        fasilitas_lainnya = st.text_input("Jika memilih Lainnya, jelaskan fasilitas atau kondisi tersebut")

        st.subheader("H. Pengalaman dan Keluhan")
        hal_tidak_nyaman = st.text_area("Apa hal yang PALING membuatmu tidak nyaman atau tertekan selama tinggal di Al-Buruj?")
        pengalaman_detail = st.text_area(
            "Apa yang sebenarnya terjadi sehingga kamu merasa tidak nyaman? Jika berulang, seberapa sering hal tersebut terjadi?"
        )
        harapan_pondok = st.text_area("Apa yang paling kamu harapkan agar kehidupan di pondok menjadi lebih nyaman dan menyenangkan?")

        st.subheader("I. Evaluasi Sistem Asrama")
        sistem_asrama = st.selectbox(
            "Menurutmu, sistem asrama yang paling nyaman adalah:",
            [
                "Pilih jawaban",
                "Per kelas: tinggal bersama teman satu kelas.",
                "Campur kelas: tinggal bersama santriwati dari kelas berbeda.",
                "Semi-campur: kelas tertentu digabung dengan kelas lain yang sesuai.",
            ],
        )
        alasan_sistem = st.multiselect(
            "Apa alasan pilihanmu?",
            [
                "Lebih mudah akrab dengan teman.",
                "Lebih nyaman karena usia dan tingkat perkembangan berdekatan.",
                "Agar konflik kelas tidak terus terbawa ke kamar.",
                "Agar memiliki lingkungan pertemanan yang lebih luas.",
                "Agar tidak terus berada dalam kelompok pertemanan yang sama.",
                "Lebih mudah mendapatkan teman dan dukungan.",
                "Lainnya",
            ],
        )
        alasan_sistem_lainnya = st.text_input("Jika memilih Lainnya, jelaskan alasanmu")
        pengalaman_perubahan = st.text_area("Apakah ada kondisi atau pengalaman tertentu yang membuatmu menginginkan perubahan sistem asrama?")
        masukan_mudir = st.text_area("Jika ada kesempatan menyampaikan satu masukan kepada mudir atau pengasuh, apa yang ingin kamu sampaikan?")

        submitted = st.form_submit_button("Kirim Survei", type="primary")

    if submitted:
        missing_answers = unanswered_required_choices({
            "tingkat kenyamanan selama di pondok": kenyamanan,
            "frekuensi merasa stres": frekuensi_stres,
            "perasaan terhadap target tahfidz": perasaan_tahfidz,
            "perasaan terhadap pelajaran": perasaan_pelajaran,
            "perasaan terhadap peraturan": perasaan_peraturan,
            "perasaan terhadap teguran": perasaan_teguran,
            "kondisi pertemanan": kondisi_pertemanan,
            "kelompok pertemanan": kelompok_dominan,
            "konflik yang terbawa ke asrama": konflik_asrama,
            "dampak masalah pertemanan": dampak_pertemanan,
            "kondisi fasilitas": kondisi_fasilitas,
            "sistem asrama yang paling nyaman": sistem_asrama,
        })
        if missing_answers:
            st.error("Mohon pilih jawaban untuk: " + ", ".join(missing_answers) + ".")
            return

        validation_error = validate_friend_experiences(pengalaman_teman)
        if validation_error:
            st.error(validation_error)
            return

        response = {
            "survey_type": "stress_comfort_al_buruj",
            "survey_version": 1,
            "kelas": kelas.strip(),
            "lama_tinggal_bulan": lama_tinggal_bulan,
            "kenyamanan_pondok": kenyamanan,
            "frekuensi_stres": frekuensi_stres,
            "reaksi_saat_tertekan": reaksi_tertekan.strip(),
            "perasaan_kegiatan_harian": perasaan_kegiatan.strip(),
            "kegiatan_paling_melelahkan": kegiatan_melelahkan.strip(),
            "alasan_kegiatan_berat": alasan_kegiatan_berat.strip(),
            "kegiatan_disukai": kegiatan_disukai.strip(),
            "perasaan_tahfidz": perasaan_tahfidz,
            "kesulitan_tahfidz": kesulitan_tahfidz,
            "kesulitan_tahfidz_lainnya": kesulitan_tahfidz_lainnya.strip(),
            "perasaan_pelajaran": perasaan_pelajaran,
            "kesulitan_belajar": kesulitan_belajar,
            "kesulitan_belajar_lainnya": kesulitan_belajar_lainnya.strip(),
            "perasaan_peraturan": perasaan_peraturan,
            "peraturan_sulit": peraturan_sulit,
            "peraturan_sulit_lainnya": peraturan_sulit_lainnya.strip(),
            "perasaan_saat_ditegur": perasaan_teguran,
            "kondisi_pertemanan": kondisi_pertemanan,
            "pengalaman_pertemanan": pengalaman_teman,
            "kelompok_pertemanan_dominan": kelompok_dominan,
            "konflik_terbawa_ke_asrama": konflik_asrama,
            "dampak_masalah_pertemanan": dampak_pertemanan,
            "kondisi_fasilitas": kondisi_fasilitas,
            "fasilitas_tidak_nyaman": fasilitas_tidak_nyaman,
            "fasilitas_lainnya": fasilitas_lainnya.strip(),
            "hal_paling_tidak_nyaman": hal_tidak_nyaman.strip(),
            "pengalaman_dan_frekuensi": pengalaman_detail.strip(),
            "harapan_perbaikan": harapan_pondok.strip(),
            "pilihan_sistem_asrama": sistem_asrama,
            "alasan_sistem_asrama": alasan_sistem,
            "alasan_sistem_asrama_lainnya": alasan_sistem_lainnya.strip(),
            "pengalaman_mendorong_perubahan": pengalaman_perubahan.strip(),
            "masukan_untuk_pengasuh": masukan_mudir.strip(),
        }

        try:
            save_stress_comfort_response(response)
        except APIError as exc:
            st.error("Respons belum berhasil disimpan. Silakan coba lagi beberapa saat.")
            st.caption(str(exc))
            return

        st.session_state["stress_comfort_survey_saved"] = True
        st.rerun()
