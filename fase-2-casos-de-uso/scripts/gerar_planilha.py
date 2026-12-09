"""Gera a planilha de acompanhamento da Fase 2 a partir de dados/dados_agentes.json.

Saída: fase-2-casos-de-uso/dados/Fase2-entregas-e-dados-dos-agentes.xlsx
(arquivo gerado, não versionado).

Uso:  python fase-2-casos-de-uso/scripts/gerar_planilha.py
"""
import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

RAIZ = Path(__file__).resolve().parents[2]
DADOS = RAIZ / "fase-2-casos-de-uso" / "dados" / "dados_agentes.json"
SAIDA = RAIZ / "fase-2-casos-de-uso" / "dados" / "Fase2-entregas-e-dados-dos-agentes.xlsx"

BOLD = Font(bold=True)
LINHA = Border(bottom=Side(style="thin", color="E0E0E0"))
CAB = Border(bottom=Side(style="thin", color="9CA3AF"))
QUEBRA = Alignment(wrap_text=True, vertical="top")
COR = {"Pronto": "E3F4E6", "Rascunho": "FFF1D6", "Falta": "FDE4E4"}


def aba(wb, nome, cabecalho, linhas, larguras, nota=None):
    ws = wb.create_sheet(nome)
    r0 = 1
    if nota:
        ws.cell(1, 1, nota).font = Font(italic=True, color="666666")
        r0 = 3
    for j, h in enumerate(cabecalho, 1):
        c = ws.cell(r0, j, h)
        c.font = BOLD
        c.border = CAB
        c.alignment = QUEBRA
    for i, linha in enumerate(linhas, r0 + 1):
        for j, v in enumerate(linha, 1):
            c = ws.cell(i, j, v)
            c.alignment = QUEBRA
            c.border = LINHA
            if j == 1:
                c.font = BOLD
            if isinstance(v, str) and v in COR:
                c.fill = PatternFill("solid", fgColor=COR[v])
    for j, w in enumerate(larguras, 1):
        ws.column_dimensions[chr(64 + j)].width = w
    ws.freeze_panes = ws.cell(r0 + 1, 1)
    return ws


def main():
    d = json.loads(DADOS.read_text(encoding="utf-8"))
    L, R, C = d["logistica"], d["reviews"], d["recuperacao"]
    wb = Workbook()
    wb.remove(wb.active)

    aba(wb, "Logística",
        ["Indicador", "Valor", "Leitura para o agente"],
        [
            ["Pedidos com datas válidas", L["pedidos_validos"], "Universo para medir atraso"],
            ["Pedidos atrasados", L["atrasados"], ""],
            ["Taxa de atraso (%)", L["taxa_atraso"], ""],
            ["Atraso quando o vendedor posta depois do limite (%)", L["atraso_se_postou_depois_do_limite"], "Sinal mais forte antes da entrega"],
            ["Atraso quando o vendedor posta no limite (%)", L["atraso_se_postou_no_limite"], ""],
            ["Atrasos com postagem fora do prazo (%)", L["atrasos_com_postagem_atrasada_pct"], "O restante atrasa no transporte: precisa de rastreamento"],
            ["Atraso, mesmo estado (%)", L["atraso_mesmo_estado"], ""],
            ["Atraso, outro estado (%)", L["atraso_outro_estado"], ""],
            ["Vendedores que somam metade dos atrasos", L["vendedores_metade_dos_atrasos"], f"De {L['vendedores_total']} vendedores"],
            ["Menor e maior taxa entre categorias grandes (%)", f"{L['categoria_taxa_min']} a {L['categoria_taxa_max']}", "Categoria pesa pouco no risco"],
            ["Pedidos em andamento no fim da base", L["em_andamento_no_recorte"], "Tipo de pedido que o agente monitora"],
        ] + [[f"Mediana de dias: {k}", f"no prazo {v['no prazo']} | atrasado {v['atrasado']}", ""] for k, v in L["etapas_mediana_dias"].items()]
          + [[f"Taxa de atraso {e['uf']} (%)", e["taxa"], f"{e['pedidos']} pedidos"] for e in L["estados"]]
          + [[f"Taxa de atraso {m['mes']} (%)", m["taxa"], f"{m['pedidos']} pedidos"] for m in L["mensal"]],
        [52, 26, 52])

    aba(wb, "Reviews",
        ["Indicador", "Valor", "Leitura para o agente"],
        [
            ["Avaliações nota 1 ou 2 com comentário", R["negativas_com_comentario"], "Lote que o agente classifica"],
            ["Dessas, pedidos entregues no prazo (%)", R["negativas_no_prazo_pct"], "A maioria das queixas não é atraso"],
            ["Dessas, pedidos atrasados (%)", R["negativas_atrasado_pct"], ""],
        ] + [[f"Situação do pedido: {k}", v, ""] for k, v in R["situacao_do_pedido"].items()]
          + [[f"Tema por palavra-chave: {k}", v["total"], f"no prazo {v['no prazo']} | atrasado {v['atrasado']} (exploratório)"] for k, v in R["temas_palavra_chave"].items()]
          + [
            ["Comentários sem palavra-chave", R["sem_palavra_chave"], f"{R['sem_palavra_chave_pct']}%: limite de regras fixas"],
            ["'Não recebi' em pedido entregue", R["nao_recebi_em_pedido_entregue"], ""],
            ["Desses, escritos antes da entrega registrada", R["nao_recebi_escrito_antes_da_entrega"], "Não são contradição: comparar datas"],
            ["Desses, escritos no dia ou depois da entrega", R["nao_recebi_depois_da_entrega"], "Candidatos a verificação humana"],
        ] + [[f"% nota 1 ou 2: {c['categoria']}", c["pct_nota_1_2"], f"{c['avaliacoes']} avaliações"] for c in R["categorias_detrator"]],
        [52, 16, 56])

    aba(wb, "Recuperação",
        ["Indicador", "Valor", "Leitura para o agente"],
        [
            ["Clientes únicos", C["clientes"], ""],
            ["Recompra geral (%)", C["recompra_geral_pct"], "Base histórica, não é retenção atual"],
            ["Clientes da coorte (1ª compra antes de mar/2018)", C["coorte_clientes"], "Janela justa de observação"],
        ] + [[f"Recompra (%): {g['grupo']}", g["recompra_pct"], f"{g['clientes']} clientes"] for g in C["recompra_por_experiencia"]]
          + [
            ["Recompra menor quando o 1º pedido atrasa (%)", C["queda_recompra_atraso_pct"], "Associação, não causa"],
            ["Dias até a 2ª compra (mediana, sem mesmo dia)", C["dias_ate_2a_compra_mediana_sem_mesmo_dia"], "Janela para medir o efeito"],
            ["2ª compra em até 90 dias (%, sem mesmo dia)", C["segunda_compra_ate_90_dias_sem_mesmo_dia_pct"], ""],
            ["2ª compra no mesmo dia", C["segunda_compra_mesmo_dia"], "Provável pedido dividido"],
            ["Pedidos com experiência negativa", C["pedidos_experiencia_negativa"], "Atraso ou nota 1 ou 2"],
            ["Clientes com experiência negativa", C["clientes_experiencia_negativa"], ""],
            ["Valor pago nesses pedidos (R$)", C["valor_experiencia_negativa"], f"De R$ {C['valor_total']:,.2f} no total".replace(",", "X").replace(".", ",").replace("X", ".")],
        ] + [[f"Composição: {k}", v, ""] for k, v in C["composicao"].items()],
        [52, 18, 44])

    aba(wb, "Rastreabilidade",
        ["Número", "Valor", "Tabela", "Regra de cálculo"],
        [[n["rotulo"], json.dumps(n["valor"], ensure_ascii=False) if isinstance(n["valor"], dict) else n["valor"], n["tabela"], n["regra"]] for n in d["rastreabilidade"]],
        [58, 26, 30, 62],
        nota="Recalcular: python fase-2-casos-de-uso/scripts/dados_agentes.py (lê 00-dataset/data). Nenhum texto de comentário é gravado.")

    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    wb.save(SAIDA)
    print(f"Planilha gravada em {SAIDA}")


if __name__ == "__main__":
    main()
