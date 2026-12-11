# Agenda Rapat

Aplikasi pribadi untuk jadwal rapat, pengingat lewat kalender HP, tab notulen, recap, dan tindak lanjut. Satu file: `index.html`.

## Penting

Di claude.ai, data tersimpan di akun dan recap otomatis tersedia.
Terjemahan otomatis memakai Claude di claude.ai, dan penerjemah bawaan Chrome (desktop) di tempat lain.
Di tempat lain (Vercel, GitHub Pages, file lokal), data hanya tersimpan di browser itu, tidak tersinkron, dan tanpa recap otomatis.

## Tes

    pip install playwright && playwright install chromium
    python test/t.py

Tes memakai tiruan untuk penyimpanan dan recap.
