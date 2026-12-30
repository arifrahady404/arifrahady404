# Cara memasang

1. Buat repository **public** bernama `arifrahady404` (sama persis dengan username).
2. Ekstrak ZIP, lalu unggah **isinya** (bukan folder pembungkusnya) ke branch `main`.
   Pastikan folder `.github` ikut terunggah. Jika repository sudah punya README, cek dulu isinya sebelum ditimpa.
3. Buka tab **Actions → Update profile data → Run workflow**.
4. Buka `github.com/arifrahady404` di desktop dan ponsel.

Dengan Git:

    git clone https://github.com/arifrahady404/arifrahady404.git
    # salin isi ZIP ke folder itu
    git add . && git commit -m "feat: Nocturne Data Lab profile" && git push

## Membangun ulang di komputer sendiri

    pip install -r requirements.txt
    python scripts/generate_visualizations.py
    python scripts/generate_animations.py
    python scripts/generate_metrics.py --force
    python scripts/optimize_assets.py

## Catatan

- Email dan GitHub sudah ada di README. Media sosial belum ditambahkan.
- Badge "visitors" memakai layanan pihak ketiga (komarev.com) dan menghitung tampilan, bukan orang unik.
- Daftar proyek terisi otomatis dari repository public (kecuali fork dan repository profil).
- `assets/backgrounds/avatar.jpg` adalah avatar asli Anda. Jika diganti gambar lain,
  sesuaikan posisi mata (`EYES`) di `generate_animations.py`.
- GitHub dapat menonaktifkan jadwal workflow di repository public yang lama tidak aktif.
  Aktifkan kembali dari tab Actions.
- Font: Space Grotesk dan JetBrains Mono (OFL). Ikon: Devicon (MIT). Logo tetap milik pemiliknya.
