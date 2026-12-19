"""Maxfiy kalitsiz gomomorfik hisoblash tomonini taqlid qiluvchi skript."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from time import perf_counter
from typing import Any

import tenseal as ts


def process_exchange(exchange_dir: Path) -> dict[str, Any]:
    """Ochiq kontekst va shifrlangan kirish ustida vaznli yig'indi hisoblaydi."""
    context_path = exchange_dir / "public_context.bin"
    input_path = exchange_dir / "encrypted_input.bin"
    task_path = exchange_dir / "task.json"

    for path in (context_path, input_path, task_path):
        if not path.is_file():
            raise FileNotFoundError(f"Kerakli fayl topilmadi: {path}")

    public_context = ts.context_from(context_path.read_bytes())
    if public_context.has_secret_key():
        raise RuntimeError("Hisoblash tomoniga maxfiy kalit berilmasligi kerak")

    encrypted_input = ts.ckks_vector_from(public_context, input_path.read_bytes())
    task = json.loads(task_path.read_text(encoding="utf-8"))
    if task.get("amal") != "vaznli_yigindi":
        raise ValueError("Qo'llab-quvvatlanmaydigan amal")

    weights = task.get("weights")
    bias = task.get("bias")
    if not isinstance(weights, list) or not all(
        isinstance(value, (int, float)) for value in weights
    ):
        raise ValueError("weights sonlardan iborat ro'yxat bo'lishi kerak")
    if not isinstance(bias, (int, float)):
        raise ValueError("bias son bo'lishi kerak")

    started = perf_counter()
    encrypted_result = encrypted_input.dot(weights) + bias
    elapsed_ms = (perf_counter() - started) * 1000

    result_path = exchange_dir / "encrypted_result.bin"
    result_path.write_bytes(encrypted_result.serialize())
    return {
        "holat": "Shifrlangan natija yaratildi",
        "natija_fayli": str(result_path.resolve()),
        "maxfiy_kalit_mavjud": public_context.has_secret_key(),
        "hisoblash_vaqti_ms": round(elapsed_ms, 3),
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="TenSEAL bilan maxfiy kalitsiz hisoblash tomoni"
    )
    parser.add_argument("--exchange-dir", type=Path, default=Path("exchange"))
    args = parser.parse_args()
    print(json.dumps(process_exchange(args.exchange_dir), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
