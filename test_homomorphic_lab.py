"""Gomomorfik shifrlash o'quv skriptlari uchun avtomatik sinovlar."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import tenseal as ts

from homomorphic_lab import (
    create_ckks_context,
    decrypt_exchange_result,
    prepare_exchange,
    public_copy,
    run_bfv_demo,
    run_ckks_demo,
)
from homomorphic_server import process_exchange


class HomomorphicLabTests(unittest.TestCase):
    def test_bfv_result_is_exact(self) -> None:
        result = run_bfv_demo()
        self.assertTrue(result["aniq_moslik"])
        self.assertEqual(result["ochilgan_natija"], [20, 25, 25, 25])

    def test_ckks_result_is_approximate(self) -> None:
        result = run_ckks_demo()
        self.assertTrue(result["xato_chegarasida"])
        self.assertLess(result["mutlaq_xato"], 1e-3)

    def test_public_context_has_no_secret_key(self) -> None:
        owner_context = create_ckks_context()
        server_context = public_copy(owner_context)
        self.assertTrue(owner_context.has_secret_key())
        self.assertFalse(server_context.has_secret_key())
        with self.assertRaises(ValueError):
            ts.ckks_vector(server_context, [1.0]).decrypt()

    def test_separated_workflow(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            exchange_dir = Path(temp_dir)
            prepared = prepare_exchange(exchange_dir)
            processed = process_exchange(exchange_dir)
            decrypted = decrypt_exchange_result(exchange_dir)

            self.assertFalse(prepared["ochiq_kontekstda_maxfiy_kalit"])
            self.assertFalse(processed["maxfiy_kalit_mavjud"])
            self.assertAlmostEqual(
                decrypted["ochilgan_natija"], 3.90, delta=1e-3
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
