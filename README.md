<h1 align="center">
  <picture>
    <source media="(max-width: 720px) and (prefers-color-scheme: dark)" srcset="assets/banner-dark-mobile.svg">
    <source media="(max-width: 720px)" srcset="assets/banner-light-mobile.svg">
    <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg">
    <img src="assets/banner-light.svg" alt="Humanizer ID — penyuntingan bahasa Indonesia untuk karya akademik dan profesional. Contoh suntingan meliputi Kwalitas → Kualitas, melakukan analisis → menganalisis, dan obyektif → objektif." width="100%">
  </picture>
</h1>

<div align="center">

<!-- stats:start -->

[**1.118** kaidah](data/kalke-indonesia.json) · [**233** istilah](data/glosarium-lintas-bidang.json) · [**21** preset](#preset-kampus)

<!-- stats:end -->

[Panduan fork](FORK.md) · [Pemeliharaan data](tools/README.md) · [Korpus uji](corpus/README.md) · [Proyek asli](https://github.com/apissaj/humanizer-id)

Untuk memasang versi ini, jalankan `python -m pip install .` dari direktori utama fork. Paket di PyPI berasal dari proyek asli.

[Instalasi](#instalasi) · [Arsitektur](#arsitektur-skill) · [Mode Kerja](#mode-kerja) · [Sebelum & Sesudah](#sebelum--sesudah) · [Cheat Sheet](#lembar-sontekan-diksi--kalke) · [FAQ](#faq) · [Changelog](CHANGELOG.md)

[![CI](https://github.com/kxgcayh/humanizer-id/actions/workflows/ci.yml/badge.svg)](https://github.com/kxgcayh/humanizer-id/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-f4c430?style=flat-square)](LICENSE)

</div>

---

**Humanizer ID** membantu penulis dan agen AI menyunting naskah bahasa Indonesia. Pemeriksa baris perintah menandai ejaan, pilihan kata, dan susunan kalimat yang perlu ditinjau. Tinjau saran perbaikan dan pastikan makna, data, serta sumber tetap akurat.

## Sebelum & Sesudah

<p align="center">
  <picture>
    <source media="(max-width: 720px) and (prefers-color-scheme: dark)" srcset="assets/compare/before-after-dark-mobile.svg">
    <source media="(max-width: 720px)" srcset="assets/compare/before-after-light-mobile.svg">
    <source media="(prefers-color-scheme: dark)" srcset="assets/compare/before-after-dark.svg">
    <img src="assets/compare/before-after-light.svg" alt="Tim kami melakukan analisis terhadap kwalitas air sungai. Setelah disunting, kalimatnya menjadi “Tim kami menganalisis kualitas air sungai.”" width="100%">
  </picture>
</p>

Contoh penyuntingan abstrak penelitian teknik (studi kasus lengkap di [examples/](examples/)):

| **Sebelum: draf mentah AI** | **Sesudah: Humanizer ID** |
|:--|:--|
| *Di era digital saat ini, optimasi basis data merupakan hal yang sangat krusial. Dalam penelitian ini melakukan analisis terhadap performa indeks B-Tree yang mengalami peningkatan kecepatan sebesar 35%. Meskipun cepat, bukan berarti indeks ini tanpa cela. Tulisan ini membahas bagaimana implementasi partisi tabel memberikan pengaruh terhadap throughput transaksi yang mana sangat penting untuk sistem.* | *Optimasi basis data menjadi penentu efisiensi sistem berskala besar. Penelitian ini menganalisis performa indeks B-Tree yang mencatatkan peningkatan kecepatan hingga 35%. Kendati demikian, karakteristik beban kerja tetap memunculkan tantangan komputasi tersendiri. Pada penelitian ini dibahas implementasi partisi tabel untuk meningkatkan throughput transaksi secara berkelanjutan.* |

Yang dibersihkan: nominalisasi bertumpuk (*melakukan analisis terhadap*), kalimat tanpa subjek (*Dalam penelitian ini melakukan*), penyangkalan antisipatif (*Meskipun cepat, bukan berarti*), pronomina relatif salah (*yang mana*), personifikasi dokumen (*Tulisan ini membahas*).

## Mengapa Naskah AI Bahasa Indonesia Terasa Kaku?

Kekakuan jarang disebabkan kesalahan tata bahasa. Penyebab utamanya:

1. **Nominalisasi menumpuk & verba ringan** — *melakukan pengujian terhadap* alih-alih *menguji*.
2. **Kalke (*calque*) terjemahan mesin** — model berpikir dalam Inggris lalu menerjemahkan klausa demi klausa (*respecting boundaries* menjadi *menghormati batas*).
3. **Penyangkalan antisipatif** — *Meskipun X, bukan berarti Y...* yang menyangkal hal yang tak ditanyakan pembaca.
4. **Fragmentasi kalimat monoton** — kalimat pendek satu klausa berderet patah-patah (*staccato*).
5. **Monotoni pembuka antar-paragraf** — *Selain itu,... Lebih lanjut,... Oleh karena itu,...* berulang di tiap paragraf.
6. **Transisi kopong** — *Dengan demikian, hal ini membuktikan...* tanpa premis data yang cukup.

## Arsitektur Skill

Sejak v2.1.0 panduan editorial dipecah agar hemat konteks agen: induk dimuat dulu, sub-kaidah hanya yang relevan dengan naskah.

| Skill | Cakupan | Muat untuk |
|-------|---------|------------|
| **`SKILL.md`** (induk) | Aturan integritas ilmiah, pengecualian dokumen, 4 mode eksekusi, eliminasi penyakit AI leksikal, tabel rute, Delivery Gate | Semua naskah. Selalu dimuat |
| [skills/humanizer-id-sintaksis](skills/humanizer-id-sintaksis/SKILL.md) | 24 blok: kesejajaran, korelatif, kalimat efektif, kalimat partisipial, morfofonemik verba | Naskah berkalimat cacat |
| [skills/humanizer-id-wacana-retorika](skills/humanizer-id-wacana-retorika/SKILL.md) | 19 blok: kohesi paragraf, sitasi terajut, hedging epistemik, tanda tulisan AI (`WP:AISIGNS`) | Naskah alur lemah |
| [skills/humanizer-id-ejaan-morfologi](skills/humanizer-id-ejaan-morfologi/SKILL.md) | 22 blok: EYD V lengkap, PUEBI, peluluhan fonem, gabungan kata, unsur serapan | Naskah ejaan/imbuhan |
| [skills/humanizer-id-diksi-istilah](skills/humanizer-id-diksi-istilah/SKILL.md) | 14 blok: pilihan kata, peristilahan PUPI, padanan lintas bidang | Naskah istilah teknis |
| [skills/humanizer-id-naskah-resmi](skills/humanizer-id-naskah-resmi/SKILL.md) | 6 blok: bahasa pewara, surat dinas, metadata jurnal | Naskah resmi/dinas |
| [skills/humanizer-id-skripsi-kampus](skills/humanizer-id-skripsi-kampus/SKILL.md) | 3 blok: peta preset kampus, kesalahan empiris skripsi, Simpulan vs Saran | Skripsi/tesis/proposal |
| [skills/humanizer-id-bisnis-korporat](skills/humanizer-id-bisnis-korporat/SKILL.md) | 4 blok: prinsip KISS, surat 5W1H, siaran pers piramida terbalik, jargon bisnis | Memo/proposal/bisnis |
| [skills/humanizer-id-jurnalistik-media](skills/humanizer-id-jurnalistik-media/SKILL.md) | 4 blok: 7 sifat pers, ekonomi kata Tempo, batas <=20 kata/kalimat, artikel opini | Berita/opini/rilis |
| [skills/humanizer-id-hukum-regulasi](skills/humanizer-id-hukum-regulasi/SKILL.md) | 3 blok: zona terlarang kontrak/pasal, anti-multimakna, klaim produk realistis | Hukum/regulasi/klaim |
| [skills/humanizer-id-surat-dinas](skills/humanizer-id-surat-dinas/SKILL.md) | 3 blok: TND 2025, alamat `Yth.`, pasif diri, penutup resmi, `NIP`/`a.n.`, frasa pewara | Surat dinas/protokol |
| [skills/humanizer-id-teknis-it](skills/humanizer-id-teknis-it/SKILL.md) | 4 blok: zona kode & satuan EYD V, 68 istilah PASTI TI, safeguard serapan, prosedur | Dokumentasi/paper TI |
| [skills/humanizer-id-terjemahan-lokalisasi](skills/humanizer-id-terjemahan-lokalisasi/SKILL.md) | 4 blok: eliminasi kalke `KLK-*`, urutan padanan PUPI, lokalisasi UI/UX & safeguard | Terjemahan/lokalisasi |
| [skills/humanizer-id-pendidikan-ajar](skills/humanizer-id-pendidikan-ajar/SKILL.md) | 4 blok: instruksi modul/LKPD, ejaan soal & satuan, KTI/PTK guru, penjenjangan BIPA | Bahan ajar/modul/BIPA |
| [skills/humanizer-id-esai-konten-digital](skills/humanizer-id-esai-konten-digital/SKILL.md) | 4 blok: anti-klise blog/LinkedIn AI, suara penulis & ritme, salindia & copy web | Esai/blog/presentasi |
| [jurnal/](jurnal/SKILL.md) | Modul jurnal bereputasi: IMRaD, checklist 28 poin, template abstrak/cover letter | Naskah Scopus/SINTA |

Arsip provenance sesi bedah tersimpan di [references/log-integrasi-kaidah.md](references/log-integrasi-kaidah.md) (bukan aturan operasional). Setiap entri kaidah berformat **Pola → Perbaikan → Sebab** dengan catatan sumber jika tersedia.

## Mode Kerja

Humanizer ID berjalan dua cara:

- **During** — membimbing penyuntingan selagi naskah dikerjakan, ditutup laporan Delivery Gate (PASS/FAIL).
- **After** — mengaudit naskah yang sudah ada: daftar temuan bernomor, kamu setujui nomor mana yang dieksekusi, lalu laporan susulan.

```bash
# Audit bernomor tanpa menyunting naskah
python scripts/audit.py naskah.md --report
```

Laporan tersimpan di `humanizer/audit-001-YYYY-MM-DD.md` (nomor naik otomatis, tak pernah menimpa). Tiap temuan memuat prioritas **HIGH** (kalke/verba ringan/klise AI), **MEDIUM** (istilah tak baku), **LOW** (gaya/domain), kutipan, saran, dan catatan kaidah.

## Instalasi

### Python 3.10+

```bash
git clone https://github.com/kxgcayh/humanizer-id.git
cd humanizer-id
python -m pip install .
```

```bash
# Audit naskah langsung
humanizer-id naskah.md

# Perbaikan otomatis (autofix) leksikal deterministik
humanizer-id naskah.md --fix            # ke layar
humanizer-id naskah.md --fix --write    # in-place ke berkas asli

# Preset domain spesifik
humanizer-id naskah.md --preset akademik
humanizer-id surat.md --preset dinas

# Teks demo bawaan
humanizer-id --demo
```

Sebagai modul Python:

```python
from humanizer_id.audit import load_default_data, audit_text

kalke, glos = load_default_data()
findings = audit_text("Naskah yang ingin diperiksa...", kalke, glos)
for f in findings:
    print(f["id"], "-", f["pola"])
```

### AI Coding Agents

#### Installer paket

Bila paket Python sudah terpasang, satu perintah memasang skill ke semua agen AI terdeteksi (Hermes Agent, Claude Code, Google Antigravity):

```bash
humanizer-id install
```

Opsi: `--target hermes|claude|antigravity` (pilih satu), `--with-references` (sertakan ekstrak buku), atau argumen path repo sendiri. Perintah ini menyalin `SKILL.md`, `skills/`, `scripts/`, `humanizer_id/`, dan `data/` — lengkap agar mode AFTER (`--report`) langsung jalan.

#### Manual

<details>
<summary>Klik untuk langkah salin manual per agen</summary>

```bash
# Hermes Agent
mkdir -p ~/.hermes/skills/creative/humanizer-id
git clone https://github.com/kxgcayh/humanizer-id.git /tmp/humanizer-id
cp /tmp/humanizer-id/SKILL.md ~/.hermes/skills/creative/humanizer-id/
cp -r /tmp/humanizer-id/skills/ ~/.hermes/skills/creative/humanizer-id/skills/
cp -r /tmp/humanizer-id/scripts/ /tmp/humanizer-id/humanizer_id/ /tmp/humanizer-id/data/ ~/.hermes/skills/creative/humanizer-id/

# Claude Code
git clone https://github.com/kxgcayh/humanizer-id.git ~/.claude/skills/humanizer-id

# Google Antigravity (global)
git clone https://github.com/kxgcayh/humanizer-id.git ~/.gemini/config/skills/humanizer-id
```

</details>

### Antarmuka Web (ChatGPT, Claude, Gemini)

Tanpa coding agent: salin [PROMPT.md](PROMPT.md) ke Custom Instructions (ChatGPT) atau Project System Prompt (Claude). Untuk skripsi & jurnal ilmiah (SINTA/Scopus), pakai [PROMPT-AKADEMIK.md](PROMPT-AKADEMIK.md) agar tone padat leksikal, berstruktur hipotaktis, dan impersonal murni.

### CLI Auditor Mandiri

Tanpa dependensi eksternal (100% pustaka standar Python):

```bash
python scripts/audit.py --demo
python scripts/audit.py path/ke/naskah.md
python scripts/audit.py naskah.md --preset akademik

# Mode Hemat Token (untuk agen AI & pratinjau cepat)
python scripts/audit.py naskah.md --compact --only high,medium --top 15
python scripts/audit.py naskah.md --extract
python scripts/audit.py naskah.md --fix --diff

# Audit langsung berkas Word (.docx) & LaTeX (.tex) tanpa dependensi tambahan
python scripts/audit.py bab1-skripsi.docx --compact --preset akademik
python scripts/audit.py artikel-jurnal.tex --compact --only high,medium

# Audit konsistensi sitasi, cetak miring istilah Inggris, & Skor Kesiapan Akademik
python scripts/audit.py naskah.docx --cek-sitasi --cek-miring --score
python scripts/audit.py naskah.md --cek-sitasi --cek-miring --score --json
```

**Mode Hemat Token (`Patch-Only` sebagai default di `SKILL.md` & `PROMPT.md`):**
- Secara default, agen AI mengeluarkan hanya kalimat/klausa yang berubah, poin konfirmasi (jika ada), dan 1 baris `GATE: PASS [...]` tanpa mengulang paragraf yang sudah bersih.
- Minta `Clean-Only` (naskah bersih saja) atau `Lengkap` (naskah + tabel diff beranotasi + gate 6 butir) jika membutuhkan keluaran penuh.

## Sumber Resmi

Catatan di [references/](references/) memuat sumber dan contoh pemakaian. Sebagian kaidah lama masih memerlukan pemeriksaan sumber.

| Sumber | Kontribusi |
|--------|-----------|
| *Cerdas Cergas Berbahasa dan Bersastra Indonesia* Kelas XI & XII (Kemendikbudristek, 2024) | Ragam ilmiah denotatif-objektif, kalimat efektif, kaidah surat resmi (hlm. 210-215, 29-34) |
| *Bahasa Indonesia untuk Perguruan Tinggi* (Suyatno dkk., UIN Jakarta, 2017) | Enam syarat keefektifan kalimat akademik (hlm. 100-107) |
| *Tata Bahasa Baku Bahasa Indonesia* Edisi IV (Alwi dkk., 2017) | Kesejajaran predikat, korelatif, pronomina/tanya, `para`, `Tetapi` awal kalimat, diatesis (`TBB-001..036`) |
| Baharman (UNM) & Jurnal Empiris Skripsi/BIPA (Khair 2018; UNNES 2021; UMK 2018) | Adaptasi serapan, urutan padanan Indonesia-asing, salah eja skripsi, preposisi `di`/`ke`, fragmen sintaksis |
| EYD Edisi V (SK No. 0424/I/BS.00.01/2022) & PUEBI | Peluluhan KTSP, bentuk terikat, gabungan kata |
| *Tata Istilah* (Pusat Bahasa 1978; Qodratillah 2019) | Paradigma imbuhan peristilahan, PUPI, padanan lintas bidang |
| *Bentuk dan Pilihan Kata* (Mustakim 2014, 2019) | Anti-pleonasme, diksi preskriptif, pembedaan dll./dsb./dst. |
| Seri Penyuluhan Badan Bahasa: *Kalimat*, *Paragraf* (2019) | Struktur kalimat efektif, kohesi paragraf |
| *Bahasa Indonesia untuk Pejabat Pemerintah* (Mullyana 2019); *Pedoman Surat-Menyurat* (1991) | Naskah dinas & surat resmi |
| *Bahasa Indonesia untuk Pewara* (Kurniawan dkk. 2019) | Naskah acara & penyapaan formal |
| Jurnal kebahasaan (Widyaparwa 2020, Genre UAD 2021, JPLED Unimal 2024, Ar-Rumman 2024) | Pleonasme skripsi, kontaminasi kuantor, korelatif takbaku |
| Kobak et al., *Science Advances* (2025, DOI: 10.1126/sciadv.adt3813) | Bukti frekuensi kalke verba AI: delve 28x, underscore 13,8x, showcase 10,7x |

Dataset terbuka di [data/](data/):

- [data/kalke-indonesia.json](data/kalke-indonesia.json) - leksikon kalke, verba ringan, pola antisipatif & *WP:AISIGNS*, kaidah morfologi EYD V.
- [data/glosarium-lintas-bidang.json](data/glosarium-lintas-bidang.json) - padanan istilah baku untuk bidang teknologi, bisnis, linguistik, jurnalistik, dan hukum.
- [data/pedoman-kampus.json](data/pedoman-kampus.json) - preset untuk perguruan tinggi dan jurnal nasional.

## Preset Kampus

[UNSIA preset guide](references/universities/unsia.md) · `unsia` · `unsia-ta` · `unsia-tugas`

Konvensi tugas akhir/skripsi spesifik (panduan lengkap: [references/panduan-preset-kampus.md](references/panduan-preset-kampus.md)). Cara pakai: sebutkan nama kampus saat memberi naskah, misalnya *Sunting abstrak skripsi ini dengan preset ugm*.

| Preset | Perguruan Tinggi | Sitasi Bawaan | Kaidah Khusus |
|--------|------------------|---------------|---------------|
| `ui` | Universitas Indonesia | APA / IEEE | Abstrak dwibahasa; penomoran tabel per bab (Tabel 1.1) |
| `itb` | Institut Teknologi Bandung | IEEE / Harvard | Rujukan persamaan (1.1); sampul minimalis |
| `ugm` | Universitas Gadjah Mada | IEEE / APA | Format Persamaan (nomor); Simpulan vs Saran terpisah tegas |
| `its` | Institut Teknologi Sepuluh Nopember | IEEE | Tinjauan pustaka state-of-the-art 5 tahun; margin 3-2.5-3-2 cm |
| `ipb` | IPB University | Name-Year | Sub-bab tanpa titik akhir (1.1 Latar Belakang); nama ilmiah miring |
| `undip` | Universitas Diponegoro | IEEE / APA | Judul bab kapital tebal di tengah; pasif metodologi |
| `unpad` | Universitas Padjadjaran | APA / Chicago | Abstrak maks 250 kata, satu paragraf spasi tunggal |
| `unair` | Universitas Airlangga | Vancouver / APA | Sitasi bernomor biomedis vs sosial-humaniora |
| `ub` | Universitas Brawijaya | IEEE / APA | Larangan konjungsi awal kalimat; paragraf min 2 kalimat |
| `telkom` | Telkom University | IEEE | Format artikel IEEE; sitasi GitHub & dataset publik |
| `udinus` | Universitas Dian Nuswantoro | IEEE / APA | Black-box testing & pengujian pengguna; kode monospace |
| `unsia` | Universitas Siber Asia | Otomatis | Tinjauan bahasa akademik dan istilah teknis |
| `unsia-ta` | UNSIA, tugas akhir | IEEE | Abstrak dwibahasa, sitasi bernomor dan tata letak DOCX |
| `unsia-tugas` | UNSIA, tugas kuliah | Instruksi dosen | Tugas, UTS dan UAS mengikuti templat masing-masing |
| `uns` | Universitas Sebelas Maret | APA / IEEE | Bab romawi, sub-bab desimal; abstrak dwibahasa 200-250 kata |
| `unnes` | Universitas Negeri Semarang | APA 7th | Desimal tanpa titik akhir sub-bab; kutipan >40 kata indent 1.2 cm |
| `upi` | Universitas Pendidikan Indonesia | APA 7th | Analisis Data & Pembahasan terpisah dari Temuan |
| `unhas` | Universitas Hasanuddin | Harvard / Vancouver / IEEE | Nomor halaman bab di tengah bawah; wajib terjemahan kutipan asing |
| `unand` | Universitas Andalas | APA / Harvard | Abstrak satu paragraf tanpa indent; rujukan persamaan (1.1) |
| `jurnal-dikbud` | Jurnal Pendidikan & Kebudayaan Kemendikbud | Nama-tahun | Verdana 9 spasi 1; judul maks 14 kata; abstrak 150-200 kata |
| `jurnal-jipp` | Jurnal Inovasi & Perekayasa Pendidikan | Alfabetis-Kronologis | Abstrak dwibahasa 100-150 kata; 5 kata kunci; 15-20 hlm kuarto |

## Lembar Sontekan Diksi & Kalke

Padanan cepat membersihkan tulisan AI dan birokratis:

| Pola AI / Kaku | Bentuk Luwes & Lugas | Jenis Masalah |
|---|---|---|
| melakukan pengukuran terhadap | mengukur | Verba ringan |
| melakukan analisis terhadap | menganalisis | Verba ringan |
| memberikan pengaruh terhadap | memengaruhi | Verba ringan |
| mengalami peningkatan sebesar | meningkat / naik sebesar | Nominalisasi |
| menghormati batas sistem | selaras dengan batas sistem | Kalke (respecting boundaries) |
| menghapus limbah | meniadakan / meminimalkan limbah | Kalke (eliminate waste) |
| tidak datang tanpa harga | bukan tanpa konsekuensi / kendala | Kalke (not without a price) |
| Makalah ini membahas... | Pada makalah ini dibahas... | Personifikasi dokumen |
| ...yang mana sangat penting | ...yang penting / sehingga penting | Pronomina relatif salah |
| X, bukan berarti Y | Kendati X, tantangan Y tetap... | Penyangkalan antisipatif |

## Prinsip Integritas Ilmiah

- **Nol fabrikasi data** - tidak menambah angka, parameter uji, atau sitasi baru yang tak ada di draf asli.
- **Safeguard pasif ilmiah** - kalimat pasif pada Metodologi dan Hasil adalah konvensi resmi sains Indonesia; tidak diubah agresif.
- **Zona terlarang disunting** - instrumen tervalidasi (kuesioner/Likert), dokumen kontrak, dan paten hukum tak disentuh.
- **Bukan alat bypass deteksi** - fokus pada keterbacaan manusia; kelancaran tata bahasa bukan jaminan skor detektor AI statistik.

## FAQ

**Apakah ini alat bypass detektor AI?**
Bukan. Humanizer ID membersihkan pola tulisan AI agar terbaca manusiawi dan profesional; ia tidak menargetkan skor detektor statistik.

**Apakah bisa dipakai offline?**
Ya. CLI auditor 100% pustaka standar Python tanpa dependensi; seluruh kaidah tersimpan lokal di data/ dan references/.

**Apa bedanya dengan alat penyunting naskah AI generik?**
Anda dapat menelusuri kode temuan leksikal di [leksikon](data/kalke-indonesia.json) untuk melihat alasan dan contoh perbaikannya.

**Apa itu sub-kaidah (skill)?**
Folder berisi SKILL.md yang memperdalam satu ranah (ejaan, sintaksis, diksi, wacana, naskah resmi). Sub-kaidah merujuk kaidah induk lewat ID (mis. TBB-021) dan tidak pernah menduplikasinya - menambah satu tak mengubah induk.

**Agen apa saja yang didukung?**
Semua agen pembaca SKILL.md: Hermes Agent, Claude Code, Google Antigravity, dan antarmuka web via PROMPT.md.

## Lisensi

MIT: [LICENSE](LICENSE) © 2026 [Hafizh Muzani](https://github.com/apissaj) · Riwayat perubahan: [CHANGELOG.md](CHANGELOG.md)

