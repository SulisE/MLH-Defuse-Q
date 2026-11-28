# 💣 DEFUSE THE Q!

**Game Defusal Bom Kooperatif Fisik-Digital untuk Arduino UNO Q (Tanpa Memerlukan Perangkat Keras Tambahan!)**

> Dibuat untuk **Hack Days di Pekanbaru** — memanfaatkan **Arsitektur Dual-Brain Arduino UNO Q** (`Linux MPU` + `STM32 MCU` melalui `Arduino_RouterBridge`) dan **Google Gemini 2.5 Flash**.

Satu pemain (**Defuser**) melihat perangkat **Arduino UNO Q** secara langsung di atas meja (termasuk **Matriks LED 8×13** dan **LED RGB LED3/LED4**) lalu menjelaskan apa yang dilihatnya dengan suara lantang.

Sementara itu, 1–4 rekan tim/juri lainnya (**Experts**) membuka **Manual Penjinakan Rahasia** melalui ponsel mereka untuk menganalisis petunjuk dan menentukan kabel mana yang harus dipotong, PIN apa yang harus dimasukkan, atau frekuensi mana yang harus ditekan sebelum waktu mencapai `00:00`!

---

## 🏗️ Arsitektur Dual-Brain

```mermaid
flowchart LR
    Phones["📱 Browser Pemain / Juri\n(Defuser • Manual Expert • Juri)"] <-->|HTTP Polling :8000| MPU["🧠 Qualcomm Linux MPU\npython/main.py"]
    MPU <-->|REST JSON| Gemini["✨ Google Gemini 2.5 Flash\nMisi • Teka-teki • Evaluasi"]
    MPU -->|Arduino_RouterBridge RPC| MCU["⚡ STM32U585 Real-Time MCU\nsketch/sketch.ino"]
    MCU --> Matrix["🟦 Matriks LED Bawaan 8×13\nSimbol + Kedipan + Piksel Serangan"]
    MCU --> RGB["🌈 LED RGB Bawaan\nLED3 & LED4 (Active Low)"]
```

---

## ✨ Mengapa Game Ini Secara Khusus Membutuhkan Arduino UNO Q (Tanpa 0 Sensor Tambahan)?

- **Tidak membutuhkan breadboard, kabel, atau modul tambahan** — hanya menggunakan komponen bawaan UNO Q, yaitu **Matriks LED 8×13**, **LED RGB LED3 & LED4**, **Wi-Fi 5**, dan **Linux MPU**.
- **Pembagian Tugas Dual-Brain yang Sesungguhnya:** Linux MPU menjalankan antarmuka web multiplayer dan memanggil **Gemini API**, sedangkan STM32 MCU mengendalikan kecepatan kedipan secara presisi (`STEADY` vs `FAST_PULSE` vs `STRIKE_FLASH`) serta simbol matriks melalui `Arduino_RouterBridge`.
- **Fallback Simulator Otomatis:** Ketika dijalankan di laptop tanpa perangkat keras UNO Q, `python/main.py` akan mengaktifkan **Hardware Mirror Matriks 8×13 + RGB** secara langsung di browser. Dengan demikian, kamu tetap bisa mengembangkan, menguji, dan mendemonstrasikan game ini di mana saja.

---

## 🚀 Panduan Memulai dengan Cepat

### Opsi 1: Jalankan di Arduino UNO Q (Arduino App Lab / Linux MPU)

1. Salin seluruh folder proyek ini ke Arduino UNO Q (atau buka sebagai aplikasi di **Arduino App Lab**).
2. *(Opsional)* Atur API Key Gemini melalui environment variable atau masukkan langsung melalui jendela **⚙️ Gemini Key** di dalam aplikasi:

   ```bash
   export GEMINI_API_KEY="your-google-ai-studio-key"
   ```

3. Jalankan melalui **Arduino App Lab** (secara otomatis mengompilasi `sketch/sketch.ino` ke STM32 MCU dan menjalankan `python/main.py` pada Linux MPU).
4. Pastikan semua pemain terhubung ke jaringan Wi-Fi yang sama, lalu buka alamat berikut melalui browser ponsel:

   ```text
   http://<UNO_Q_IP>:8000
   ```

   - **Defuser** memilih `🔧 DEFUSER` (dan dapat mencentang **Hide Mirror** untuk menggunakan papan UNO Q fisik secara langsung!).
   - **Experts** memilih `📖 EXPERT MANUAL`.

### Opsi 2: Pengujian / Pratinjau Lokal di Laptop

Hanya membutuhkan **Python 3** (tanpa memerlukan paket pihak ketiga melalui pip):

```bash
python python/main.py
```

Kemudian buka alamat berikut di browser:

```text
http://127.0.0.1:8000
```

Pilih mode **`👁️ JUDGE / ALL`** untuk melihat Hardware Mirror, Konsol Defuser, dan Manual Expert secara berdampingan.

---

## 🎮 Modul yang Tersedia

1. **Wire Matrix (Matriks Kabel):** Potong kabel `RED`, `BLUE`, `GREEN`, atau `YELLOW` berdasarkan simbol Matriks LED, warna `LED3`, dan kecepatan kedipannya.
2. **Cipher Keypad (Keypad Sandi):** Masukkan PIN override 3 digit yang diperoleh dengan menerjemahkan simbol Matriks LED, kecepatan kedipan, dan warna `LED4`.
3. **Resonance Sync (Sinkronisasi Resonansi):** Cocokkan pasangan warna `LED3 + LED4`, lalu tekan `ALPHA / BETA / GAMMA / OMEGA` pada detik timer yang **GENAP (EVEN)** atau **GANJIL (ODD)**.
4. **Gemini AI Lock (Kunci AI Gemini):** Pecahkan teka-teki dinamis yang dihasilkan oleh **Google Gemini 2.5 Flash** berdasarkan kondisi papan secara langsung.

---

## 🧪 Menjalankan Pengujian

Gunakan perintah berikut untuk menjalankan seluruh pengujian:

```bash
python -m unittest discover -s tests -v
```

---

## 📄 Lisensi

MIT License — lihat file [LICENSE](LICENSE).
