"""Orquestrador do pipeline. Executa bronze -> silver -> gold -> qualidade.

Uso:
    python run.py              # pipeline completo
    python run.py --silver     # para na silver
    python run.py --gold       # silver + gold, sem relatorio
    python run.py --report     # so regera o relatorio (gold ja existente)
"""
import argparse
import time

import gold
import quality
import silver
from config import GOLD, RELATORIOS, SILVER


def _etapa(nome: str):
    print(f"\n{'='*62}\n{nome}\n{'='*62}")
    return time.perf_counter()


def _fim(t0: float, tabelas: dict | None = None):
    if tabelas:
        for n, df in tabelas.items():
            print(f"  {n:16s} {len(df):>9,} linhas  {len(df.columns):>3} colunas")
    print(f"  concluido em {time.perf_counter() - t0:.1f}s")


def main() -> None:
    ap = argparse.ArgumentParser(description="Pipeline Olist")
    ap.add_argument("--silver", action="store_true", help="para na camada silver")
    ap.add_argument("--gold", action="store_true", help="silver + gold, sem relatorio")
    ap.add_argument("--report", action="store_true", help="apenas regera o relatorio")
    a = ap.parse_args()

    inicio = time.perf_counter()

    if not a.report:
        t0 = _etapa("SILVER — limpeza, deduplicacao e flags de qualidade")
        s = silver.construir()
        silver.salvar(s)
        _fim(t0, s)
        print(f"  -> {SILVER}")

        if not a.silver:
            t0 = _etapa("GOLD — tabelas analiticas")
            g = gold.construir()
            gold.salvar(g)
            _fim(t0, g)
            print(f"  -> {GOLD}")

    if not (a.silver or a.gold):
        t0 = _etapa("QUALIDADE — relatorio e insights")
        p = quality.executar()
        _fim(t0)
        print(f"  -> {RELATORIOS / 'relatorio_qualidade.md'}")
        print(f"  -> {RELATORIOS / 'insights.json'}")

        k = p["kpis"]
        print(f"\n{'='*62}\nRESUMO\n{'='*62}")
        print(f"  periodo           {k['periodo_inicio']} a {k['periodo_fim']}")
        print(f"  pedidos           {k['pedidos']:,}")
        print(f"  clientes          {k['clientes']:,}  (recompra {k['taxa_recompra']}%)")
        print(f"  receita           R$ {k['receita_total']:,.2f}")
        print(f"  nota media        {k['nota_media']}  ({k['pct_detrator']}% detratores)")
        print(f"  taxa de atraso    {k['taxa_atraso']}%  ({k['pedidos_atrasados']:,} pedidos)")
        print(f"  furo SLA postagem {k['pct_furo_sla_postagem']}%")
        print(f"  receita perdida   R$ {k['receita_perdida']:,.2f}")

    print(f"\npipeline completo em {time.perf_counter() - inicio:.1f}s")


if __name__ == "__main__":
    main()
