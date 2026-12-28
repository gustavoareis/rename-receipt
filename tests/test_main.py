import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from pypdf import PdfReader, PdfWriter

import main


class ExtracaoTest(unittest.TestCase):
    def test_declaracao_com_pontuacao_variavel(self):
        for final in (", AGENTE", " » AGENTE", " PORTADORA", "; CPF", ", RG"):
            with self.subTest(final=final):
                texto = "Eu, Márcia de\nSouza" + final
                self.assertEqual(main.extrair_nome(texto), "MÁRCIA DE SOUZA")

    def test_nome_parcial_confirmado_na_assinatura(self):
        texto = (
            "EU, JOAO DA SEGURANÇA ALIMENTAR DA USPR: CASA\n"
            "EXEMPLO PORTADOR (A)\nASSINATURA\n\nJOÃO DA SILVA\nCPF: ...\nDATA"
        )
        self.assertEqual(main.extrair_nome(texto), "JOÃO DA SILVA")

    def test_assinatura_com_cpf_sem_cabecalho(self):
        self.assertEqual(
            main.extrair_nome("ASSINATURA\nANA LIMA\nCPF: ..."), "ANA LIMA"
        )

    def test_prioriza_declaracao_completa(self):
        texto = "EU, ANA PEREIRA, AGENTE\nASSINATURA\nANA PERERA\nCPF: ..."
        self.assertEqual(main.extrair_nome(texto), "ANA PEREIRA")

    def test_nao_inventa_nome(self):
        for texto in (
            "EU, ANA DA SEGURANÇA ALIMENTAR DA USPR PORTADOR",
            "EU, ANA DA AGENTE",
            "EU, ANA ...\nASSINATURA\nMARIA LIMA\nCPF: ...",
            "EU, ANA ...\nASSINATURA\nANA LIMA\nDATA",
            "ASSINATURA\nDO RESPONSÁVEL\nCPF: ...",
            "ASSINATURA\nANA LIMA\nDATA",
        ):
            with self.subTest(texto=texto):
                self.assertIsNone(main.extrair_nome(texto))

    def test_mes_de_referencia(self):
        for texto in ("MÊS DE MARÇO/2025", "mes de marco - 2025", "MÊS DE\nMARÇO DE 2025"):
            with self.subTest(texto=texto):
                self.assertEqual(main.extrair_mes(texto), "MARÇO")
        for texto in ("MÊS DE PAGAMENTO/2025", "MÊS DE MAIO", "DATA: JULHO/2025"):
            self.assertIsNone(main.extrair_mes(texto))
        self.assertEqual(main.extrair_mes("MÊS DE DEZEMBRG/2025"), "DEZEMBRO")


class ProcessamentoTest(unittest.TestCase):
    def test_revisao_informa_motivo_e_preserva_copia_existente(self):
        with tempfile.TemporaryDirectory() as pasta:
            origem = Path(pasta) / "recibo.pdf"
            revisar = Path(pasta) / "revisar"
            revisar.mkdir()
            origem.write_bytes(b"original")
            (revisar / origem.name).write_bytes(b"anterior")
            falhas = []
            with (
                patch.object(main, "PASTA_REVISAR", revisar),
                patch.object(main, "ocr_paginas", return_value=["MÊS DE MAIO/2025"]),
                redirect_stdout(io.StringIO()),
            ):
                main.processar_pdf(origem, [], falhas)
            self.assertEqual(falhas, [("recibo.pdf", "nome não identificado com segurança")])
            self.assertEqual((revisar / origem.name).read_bytes(), b"anterior")
            self.assertEqual((revisar / "recibo (2).pdf").read_bytes(), b"original")

    def test_pastas_divisao_anexos_e_revisao(self):
        with tempfile.TemporaryDirectory() as pasta:
            entrada = Path(pasta) / "entrada"
            saida = Path(pasta) / "saida"
            revisar = saida / "revisar_manualmente"
            with patch.multiple(
                main, PASTA_ENTRADA=entrada, PASTA_SAIDA=saida, PASTA_REVISAR=revisar
            ), redirect_stdout(io.StringIO()) as log:
                main.main()
                self.assertTrue(entrada.is_dir())
                self.assertTrue(revisar.is_dir())

                textos = [
                    "Capa",
                    "EU, ANA LIMA » AGENTE\nMÊS DE ABRIL/2025\nASSINATURA\nMARIA SOUZA",
                    "Comprovante",
                    "EU, LUIS ...\nMÊS DE MAIO/2025\nASSINATURA\nLUÍS SOUZA\nCPF: ...",
                ]
                origem = entrada / "lote.pdf"
                pdf = PdfWriter()
                for _ in textos:
                    pdf.add_blank_page(width=100, height=100)
                pdf.write(origem)
                original = origem.read_bytes()
                with patch.object(main, "ocr_paginas", return_value=textos):
                    main.main()
                self.assertIn("nomes diferentes", log.getvalue())
                self.assertEqual(origem.read_bytes(), original)
                self.assertEqual(len(PdfReader(saida / "RECIBO ABRIL ANA LIMA.pdf").pages), 2)
                self.assertEqual(len(PdfReader(saida / "RECIBO MAIO LUÍS SOUZA.pdf").pages), 1)
                capa, = revisar.glob("*.pdf")
                self.assertEqual(len(PdfReader(capa).pages), 1)
