"""TenSEAL yordamida gomomorfik shifrlash bo'yicha o'quv tajribalari.

Buyruqlar:
    python homomorphic_lab.py demo
    python homomorphic_lab.py prepare --exchange-dir exchange
    python homomorphic_lab.py decrypt --exchange-dir exchange

Skript ishlab chiqarish tizimi uchun emas. U BFV va CKKS sxemalarining
asosiy imkoniyatlarini hamda maxfiy kalitni hisoblash tomonidan ajratishni
ko'rsatish uchun mo'ljallangan.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from time import perf_counter
from typing import Any

import tenseal as ts


DEFAULT_EXCHANGE_DIR = Path("exchange")


def create_bfv_context() -> ts.Context:
    """BFV sxemasi uchun o'quv kontekstini yaratadi."""
    context = ts.context(
        ts.SCHEME_TYPE.BFV,
        poly_modulus_degree=4096,
        plain_modulus=1_032_193,
    )
    context.generate_galois_keys()
    return context


def create_ckks_context() -> ts.Context:
    """CKKS sxemasi uchun o'quv kontekstini yaratadi."""
    context = ts.context(
        ts.SCHEME_TYPE.CKKS,
        poly_modulus_degree=8192,
        coeff_mod_bit_sizes=[60, 40, 40, 60],
    )
    context.global_scale = 2**40
    context.generate_galois_keys()
    return context


def public_copy(owner_context: ts.Context) -> ts.Context:
    """Maxfiy kalitsiz, hisoblash uchun yaroqli kontekst nusxasini qaytaradi."""
    public_context = owner_context.copy()
    public_context.make_context_public()
    if public_context.has_secret_key():
        raise RuntimeError("Ochiq kontekstda maxfiy kalit qolib ketdi")
    return public_context


def run_bfv_demo() -> dict[str, Any]:
    """BFV yordamida butun sonli aniq vektor hisobini bajaradi."""
    values = [18, 22, 25, 20]
    bonuses = [2, 3, 0, 5]

    started = perf_counter()
    owner_context = create_bfv_context()
    secret_key = owner_context.secret_key()
    server_context = public_copy(owner_context)

    encrypted_values = ts.bfv_vector(server_context, values)
    encrypted_result = encrypted_values + bonuses
    decrypted_result = encrypted_result.decrypt(secret_key)
    elapsed_ms = (perf_counter() - started) * 1000

    expected = [value + bonus for value, bonus in zip(values, bonuses)]
    return {
        "sxema": "BFV",
        "kirish": values,
        "ochiq_qoshimcha": bonuses,
        "kutilgan_natija": expected,
        "ochilgan_natija": decrypted_result,
        "aniq_moslik": decrypted_result == expected,
        "ochiq_kontekstda_maxfiy_kalit": server_context.has_secret_key(),
        "bajarilish_vaqti_ms": round(elapsed_ms, 3),
    }


def run_ckks_demo() -> dict[str, Any]:
    """CKKS yordamida shifrlangan vektorning vaznli yig'indisini hisoblaydi."""
    values = [1.5, 2.25, 3.75, 4.5]
    weights = [0.2, 0.3, 0.1, 0.4]
    bias = 0.75

    started = perf_counter()
    owner_context = create_ckks_context()
    secret_key = owner_context.secret_key()
    server_context = public_copy(owner_context)

    encrypted_values = ts.ckks_vector(server_context, values)
    encrypted_result = encrypted_values.dot(weights) + bias
    decrypted_result = encrypted_result.decrypt(secret_key)[0]
    elapsed_ms = (perf_counter() - started) * 1000

    expected = sum(value * weight for value, weight in zip(values, weights)) + bias
    absolute_error = abs(decrypted_result - expected)
    return {
        "sxema": "CKKS",
        "kirish": values,
        "ochiq_vaznlar": weights,
        "ochiq_ozod_had": bias,
        "kutilgan_natija": expected,
        "ochilgan_natija": decrypted_result,
        "mutlaq_xato": absolute_error,
        "ruxsat_etilgan_xato": 1e-3,
        "xato_chegarasida": absolute_error < 1e-3,
        "ochiq_kontekstda_maxfiy_kalit": server_context.has_secret_key(),
        "bajarilish_vaqti_ms": round(elapsed_ms, 3),
    }


def run_demo() -> dict[str, Any]:
    """Ikki sxema bo'yicha umumiy tajribani bajaradi."""
    return {
        "kutubxona": "TenSEAL",
        "talqin": ts.__version__,
        "bfv": run_bfv_demo(),
        "ckks": run_ckks_demo(),
    }


def prepare_exchange(exchange_dir: Path) -> dict[str, Any]:
    """Hisoblash tomoni uchun ochiq kontekst va shifrlangan kirishni tayyorlaydi."""
    exchange_dir.mkdir(parents=True, exist_ok=True)

    values = [1.5, 2.25, 3.75, 4.5]
    task = {
        "amal": "vaznli_yigindi",
        "weights": [0.2, 0.3, 0.1, 0.4],
        "bias": 0.75,
    }

    owner_context = create_ckks_context()
    server_context = public_copy(owner_context)
    encrypted_input = ts.ckks_vector(server_context, values)

    # owner_context.bin maxfiy kalitni saqlaydi va faqat ma'lumot egasida qoladi.
    (exchange_dir / "owner_context.bin").write_bytes(
        owner_context.serialize(
            save_public_key=True,
            save_secret_key=True,
            save_galois_keys=True,
            save_relin_keys=True,
        )
    )
    (exchange_dir / "public_context.bin").write_bytes(
        server_context.serialize(
            save_public_key=True,
            save_secret_key=False,
            save_galois_keys=True,
            save_relin_keys=True,
        )
    )
    (exchange_dir / "encrypted_input.bin").write_bytes(encrypted_input.serialize())
    (exchange_dir / "task.json").write_text(
        json.dumps(task, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    return {
        "holat": "Hisoblash uchun fayllar tayyorlandi",
        "papka": str(exchange_dir.resolve()),
        "serverga_beriladi": [
            "public_context.bin",
            "encrypted_input.bin",
            "task.json",
        ],
        "egada_qoladi": "owner_context.bin",
        "ochiq_kontekstda_maxfiy_kalit": server_context.has_secret_key(),
    }


def decrypt_exchange_result(exchange_dir: Path) -> dict[str, Any]:
    """Hisoblash tomoni qaytargan shifrlangan natijani ochadi."""
    owner_path = exchange_dir / "owner_context.bin"
    result_path = exchange_dir / "encrypted_result.bin"
    task_path = exchange_dir / "task.json"

    for path in (owner_path, result_path, task_path):
        if not path.is_file():
            raise FileNotFoundError(f"Kerakli fayl topilmadi: {path}")

    owner_context = ts.context_from(owner_path.read_bytes())
    if not owner_context.has_secret_key():
        raise RuntimeError("Ma'lumot egasi kontekstida maxfiy kalit yo'q")

    encrypted_result = ts.ckks_vector_from(owner_context, result_path.read_bytes())
    value = encrypted_result.decrypt()[0]
    task = json.loads(task_path.read_text(encoding="utf-8"))

    return {
        "holat": "Natija ma'lumot egasi tomonidan ochildi",
        "amal": task["amal"],
        "ochilgan_natija": value,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="TenSEAL yordamida gomomorfik shifrlash tajribasi"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("demo", help="BFV va CKKS tajribalarini bajaradi")

    prepare_parser = subparsers.add_parser(
        "prepare", help="Ajratilgan hisoblash tajribasi fayllarini tayyorlaydi"
    )
    prepare_parser.add_argument(
        "--exchange-dir", type=Path, default=DEFAULT_EXCHANGE_DIR
    )

    decrypt_parser = subparsers.add_parser(
        "decrypt", help="Shifrlangan hisoblash natijasini ochadi"
    )
    decrypt_parser.add_argument(
        "--exchange-dir", type=Path, default=DEFAULT_EXCHANGE_DIR
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    if args.command == "demo":
        result = run_demo()
    elif args.command == "prepare":
        result = prepare_exchange(args.exchange_dir)
    else:
        result = decrypt_exchange_result(args.exchange_dir)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
