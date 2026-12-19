# 3-amaliy ish. Gomomorfik shifrlash kutubxonalaridan foydalanish

"Zamonaviy kriptografiya" fanidan amaliy ish uchun dastur kodi. TenSEAL kutubxonasida BFV va CKKS sxemalari yordamida shifrlangan ma’lumot ustida hisoblash bajariladi.

## Fayllar

| Fayl | Vazifasi |
|---|---|
| `homomorphic_lab.py` | BFV va CKKS tajribalari, ma’lumot egasining amallari |
| `homomorphic_server.py` | Maxfiy kalitsiz hisoblash tomoni |
| `test_homomorphic_lab.py` | To‘rtta avtomatik test |
| `requirements_homomorphic.txt` | Kerakli kutubxona |

## O‘rnatish va ishga tushirish

64 bitli Python 3.11 tavsiya etiladi. Windows PowerShell:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements_homomorphic.txt

# Avtomatik testlar
python -m unittest -v test_homomorphic_lab.py

# BFV va CKKS tajribalari
python homomorphic_lab.py demo

# Kalitlar ajratilgan hisoblash
python homomorphic_lab.py prepare --exchange-dir exchange
python homomorphic_server.py --exchange-dir exchange
python homomorphic_lab.py decrypt --exchange-dir exchange
```

## Muhim

`exchange/owner_context.bin` faylida maxfiy kalit saqlanadi. Uni hech kimga yubormang, repozitoriyga qo‘shmang va tajribadan keyin o‘chiring. Parametrlar faqat o‘quv tajribasi uchun tanlangan.